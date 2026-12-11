"""Plataforma local de conteo: carga de video (SCRUM-56) y servicio de métricas (SCRUM-37).

    python plataforma/servidor.py      ->  http://localhost:8000

- POST   /api/videos          carga un video y lo procesa en segundo plano (uno a la vez)
- GET    /api/estado          progreso del video en proceso
- GET    /api/metricas        totales acumulados y cruces por minuto de cada video
- GET    /api/exportar.csv    cruces por minuto de todos los videos en CSV (para Excel)
- DELETE /api/videos/<id>     quita los conteos de un video

Privacidad: el video cargado se guarda en una carpeta temporal solo mientras se procesa
y se borra al terminar (aunque falle). Se guardan solo conteos agregados por minuto,
sin imágenes ni identificadores de personas.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import tempfile
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_from_directory

import motor

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
CFG = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
DATOS = AQUI / "datos" / "conteos.json"
TMP = AQUI / "tmp"

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = CFG["tamano_max_mb"] * 1024 * 1024
candado = threading.Lock()
estado = dict(estado="inactivo", nombre=None, progreso=0.0, mensaje="", inicio=None)


def leer_datos() -> list[dict]:
    return json.loads(DATOS.read_text(encoding="utf-8")) if DATOS.exists() else []


def guardar_datos(videos: list[dict]) -> None:
    DATOS.parent.mkdir(exist_ok=True)
    tmp = DATOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(videos, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DATOS)  # escritura atómica: nunca queda un archivo a medias


def reloj_inicio(nombre: str) -> str | None:
    """Hora de inicio si el nombre sigue el formato de la cámara (…AAAAMMDD-HHMM…)."""
    m = re.search(r"(\d{8})-(\d{2})(\d{2})", nombre)
    return f"{m.group(2)}:{m.group(3)}" if m else None


def agregar(resultado: dict, nombre: str) -> dict:
    minutos = int(resultado["duracion_s"] // 60) + 1
    bins = [dict(m=i, IN=0, OUT=0) for i in range(minutos)]
    for seg, ev in resultado["eventos"]:
        bins[min(int(seg // 60), minutos - 1)][ev] += 1
    IN = sum(b["IN"] for b in bins)
    OUT = sum(b["OUT"] for b in bins)
    return dict(id=uuid.uuid4().hex[:8], nombre=nombre, procesado=datetime.now().isoformat(timespec="seconds"),
                duracion_s=resultado["duracion_s"], reloj_inicio=reloj_inicio(nombre),
                IN=IN, OUT=OUT, minutos=bins, linea=CFG["linea"], modelo=CFG["modelo"])


def procesar(ruta: Path, nombre: str) -> None:
    def progreso(n, total):
        estado["progreso"] = (n / total) if total else 0.0
    try:
        resultado = motor.contar(ruta, CFG, progreso=progreso)
        registro = agregar(resultado, nombre)
        with candado:
            guardar_datos(leer_datos() + [registro])
        estado.update(estado="listo", progreso=1.0,
                      mensaje=f"{nombre}: {registro['IN']} entradas y {registro['OUT']} salidas.")
    except motor.VideoInvalido as e:
        estado.update(estado="error", mensaje=f"{nombre}: {e} El conteo acumulado no cambió.")
    except Exception as e:  # cualquier otro fallo tampoco toca el conteo
        estado.update(estado="error", mensaje=f"{nombre}: error al procesar ({type(e).__name__}). El conteo acumulado no cambió.")
    finally:
        ruta.unlink(missing_ok=True)


@app.post("/api/videos")
def cargar_video():
    if estado["estado"] == "procesando":
        return jsonify(error="Ya hay un video en proceso. Espera a que termine."), 409
    archivo = request.files.get("video")
    if not archivo or not archivo.filename:
        return jsonify(error="No se recibió ningún archivo."), 400
    nombre = Path(archivo.filename).name
    if Path(nombre).suffix.lower() not in CFG["extensiones_permitidas"]:
        return jsonify(error=f"Formato no admitido. Usa {', '.join(CFG['extensiones_permitidas'])}. El conteo acumulado no cambió."), 400
    TMP.mkdir(exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=Path(nombre).suffix, dir=TMP)
    os.close(fd)
    ruta = Path(tmp)
    archivo.save(ruta)
    try:
        info = motor.inspeccionar(ruta)
    except motor.VideoInvalido as e:
        ruta.unlink(missing_ok=True)
        return jsonify(error=f"{e} El conteo acumulado no cambió."), 400
    estado.update(estado="procesando", nombre=nombre, progreso=0.0, mensaje="", inicio=time.time())
    threading.Thread(target=procesar, args=(ruta, nombre), daemon=True).start()
    return jsonify(ok=True, nombre=nombre, duracion_s=round(info["frames"] / info["fps"], 1) if info["frames"] else None), 202


@app.get("/api/estado")
def ver_estado():
    e = dict(estado)
    if e["estado"] == "procesando" and e["progreso"] > 0.01:
        transcurrido = time.time() - e["inicio"]
        e["restante_s"] = round(transcurrido * (1 - e["progreso"]) / e["progreso"])
    e.pop("inicio", None)
    return jsonify(e)


@app.get("/api/metricas")
def metricas():
    videos = leer_datos()
    IN = sum(v["IN"] for v in videos)
    OUT = sum(v["OUT"] for v in videos)
    horas = sum(v["duracion_s"] for v in videos) / 3600
    return jsonify(
        total=dict(IN=IN, OUT=OUT, aforo_neto=IN - OUT, videos=len(videos), horas=round(horas, 3),
                   ritmo_IN_h=round(IN / horas, 1) if horas else None,
                   ritmo_OUT_h=round(OUT / horas, 1) if horas else None),
        videos=videos, linea=CFG["linea"], modelo=CFG["modelo"])


def celda_segura(valor) -> str:
    """Evita que Excel interprete un nombre de archivo como fórmula (=, +, -, @)."""
    texto = str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@") else texto


def reloj_minuto(v: dict, m: int) -> str:
    if not v.get("reloj_inicio"):
        return ""
    h, mi = map(int, v["reloj_inicio"].split(":"))
    t = h * 60 + mi + m
    return f"{t // 60 % 24:02d}:{t % 60:02d}"


@app.get("/api/exportar.csv")
def exportar_csv():
    """Cruces por minuto de todos los videos, para abrir en Excel (separador ';', UTF-8 con BOM).
    Solo conteos agregados: sin imágenes ni identificadores de personas."""
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(["video", "procesado", "linea", "minuto", "hora", "entradas", "salidas", "neto"])
    for v in leer_datos():
        for b in v["minutos"]:
            w.writerow([celda_segura(v["nombre"]), v["procesado"], v["linea"], b["m"],
                        reloj_minuto(v, b["m"]), b["IN"], b["OUT"], b["IN"] - b["OUT"]])
    nombre = f"conteos_{datetime.now():%Y%m%d-%H%M}.csv"
    return Response("﻿" + salida.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


@app.delete("/api/videos/<vid>")
def borrar_video(vid):
    with candado:
        videos = leer_datos()
        quedan = [v for v in videos if v["id"] != vid]
        if len(quedan) == len(videos):
            return jsonify(error="No existe ese video."), 404
        guardar_datos(quedan)
    return jsonify(ok=True)


@app.errorhandler(413)
def demasiado_grande(_):
    return jsonify(error=f"El archivo supera {CFG['tamano_max_mb']} MB. El conteo acumulado no cambió."), 413


@app.get("/")
def inicio():
    return send_from_directory(AQUI / "static", "index.html")


@app.get("/presentacion/")
@app.get("/presentacion/<path:archivo>")
def presentacion(archivo="index.html"):
    return send_from_directory(RAIZ / "pagina", archivo)


if __name__ == "__main__":
    print(f"Cargando modelo {CFG['modelo']} …")
    motor.cargar_modelo(CFG["modelo"])
    print(f"Plataforma lista en http://localhost:{CFG['puerto']}")
    app.run(host="127.0.0.1", port=CFG["puerto"], threaded=True)
