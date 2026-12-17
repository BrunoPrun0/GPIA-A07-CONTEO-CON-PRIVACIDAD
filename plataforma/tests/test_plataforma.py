"""Pruebas de la plataforma de carga de video (SCRUM-56) y del servicio de métricas (SCRUM-37).

    python -m pytest plataforma/tests -q

Criterios de aceptación de SCRUM-56 que se verifican:
- un video válido actualiza entradas, salidas y aforo;
- un archivo inválido avisa y NO altera el conteo acumulado;
- el video cargado no queda en disco después de procesarse (RNF-01).
El modelo se reemplaza por un doble de prueba, salvo en las pruebas del motor que
solo leen el archivo (no corren YOLO).
"""
from __future__ import annotations

import io
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))

import motor  # noqa: E402
import servidor  # noqa: E402


# ---------- utilidades ----------

def video_sintetico(ruta: Path, frames: int = 30, fps: int = 25) -> Path:
    w = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for i in range(frames):
        w.write(np.full((48, 64, 3), i % 255, np.uint8))
    w.release()
    return ruta


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Servidor aislado: datos y temporales en tmp_path, estado reiniciado."""
    monkeypatch.setattr(servidor, "DATOS", tmp_path / "datos" / "conteos.json")
    monkeypatch.setattr(servidor, "TMP", tmp_path / "tmp")
    servidor.estado.update(estado="inactivo", nombre=None, progreso=0.0, mensaje="", inicio=None)
    servidor.app.config["TESTING"] = True
    return servidor.app.test_client()


def doble_motor(monkeypatch, eventos, duracion_s=125.0):
    """Reemplaza el conteo con YOLO por un resultado fijo; la validación del archivo es la real."""
    def contar(ruta, cfg, progreso=None, **_):
        if progreso:
            progreso(1, 1)
        return dict(fps=25, frames=int(duracion_s * 25), duracion_s=duracion_s, inicio_s=0, eventos=eventos)
    monkeypatch.setattr(servidor.motor, "contar", contar)


def subir(cliente, contenido: bytes, nombre: str):
    return cliente.post("/api/videos", data={"video": (io.BytesIO(contenido), nombre)},
                        content_type="multipart/form-data")


def esperar_fin(timeout=10):
    t = time.time()
    while servidor.estado["estado"] == "procesando":
        assert time.time() - t < timeout, "el procesamiento no terminó"
        time.sleep(0.05)


# ---------- motor ----------

def test_inspeccionar_rechaza_archivo_que_no_es_video(tmp_path):
    falso = tmp_path / "falso.mp4"
    falso.write_text("esto no es un video")
    with pytest.raises(motor.VideoInvalido):
        motor.inspeccionar(falso)


def test_inspeccionar_acepta_video_y_lee_sus_datos(tmp_path):
    info = motor.inspeccionar(video_sintetico(tmp_path / "ok.mp4", frames=30, fps=25))
    assert info["fps"] == pytest.approx(25, abs=0.5)
    assert (info["ancho"], info["alto"]) == (64, 48)


def test_linea_bext_define_in_hacia_el_campus():
    """El lado IN de la línea Bext es el lado derecho (campus); el portón queda en OUT."""
    cfg = motor.LINEAS["Bext"]
    p1, p2 = cfg["p1"], cfg["p2"]
    signo_in = np.sign(motor.lado(p1, p2, cfg["lado_in"]))
    assert np.sign(motor.lado(p1, p2, (0.95, 0.60))) == signo_in       # derecha: campus
    assert np.sign(motor.lado(p1, p2, (0.20, 0.60))) == -signo_in      # izquierda: portón


@pytest.mark.skipif(not Path(__import__("os").environ.get("UCN_VIDEO_12PM", "_")).exists(),
                    reason="define UCN_VIDEO_12PM con la ruta del video de las 12:00 (tarda ~3 min en CPU)")
def test_regresion_modelo_real_en_validacion():
    """Con el modelo real, val 12:00–13:00 debe dar 1 IN y 6 OUT (coincide con el conteo manual)."""
    import json, os
    cfg = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
    r = motor.contar(Path(os.environ["UCN_VIDEO_12PM"]), cfg, inicio_s=720, fin_s=780)
    evs = [e for _, e in r["eventos"]]
    assert (evs.count("IN"), evs.count("OUT")) == (1, 6)


# ---------- fuentes de video (SCRUM-57) ----------

class FuenteEnMemoria(motor.FuenteVideo):
    """Fuente distinta de un archivo y sin final conocido, como lo sería una cámara."""
    fps, ancho, alto = 25.0, 640, 360

    def __init__(self, posiciones):
        self.posiciones, self.cerrada = posiciones, False

    def fotogramas(self):
        for x in self.posiciones:
            frame = np.zeros((self.alto, self.ancho, 3), np.uint8)
            frame[0, 0, 0], frame[0, 0, 1] = x // 256, x % 256  # el detector falso lee aquí la posición
            yield frame

    def cerrar(self):
        self.cerrada = True


def detector_falso(frame, **_):
    """Una persona de 40x100 px con los pies en y=220."""
    import torch
    from ultralytics.engine.results import Results
    x = int(frame[0, 0, 0]) * 256 + int(frame[0, 0, 1])
    return [Results(frame, path="", names={0: "persona"}, boxes=torch.tensor([[x - 20., 120., x + 20., 220., 0.9, 0.]]))]


@pytest.mark.parametrize("posiciones, esperado", [(range(200, 500, 4), ["IN"]), (range(500, 200, -4), ["OUT"])])
def test_una_fuente_nueva_se_cuenta_sin_cambiar_el_motor(monkeypatch, posiciones, esperado):
    monkeypatch.setattr(motor, "cargar_modelo", lambda _: detector_falso)
    fuente = FuenteEnMemoria(posiciones)
    r = motor.contar_fuente(fuente, servidor.CFG)
    assert [ev for _, ev in r["eventos"]] == esperado
    assert r["frames"] == len(posiciones)
    assert fuente.cerrada


def test_la_fuente_se_cierra_aunque_el_conteo_falle(monkeypatch):
    def falla(*_, **__):
        raise RuntimeError("falla del detector")
    monkeypatch.setattr(motor, "cargar_modelo", lambda _: falla)
    fuente = FuenteEnMemoria(range(200, 220))
    with pytest.raises(RuntimeError):
        motor.contar_fuente(fuente, servidor.CFG)
    assert fuente.cerrada


def test_fuente_archivo_entrega_solo_el_tramo_pedido(tmp_path):
    ruta = video_sintetico(tmp_path / "ok.mp4", frames=50, fps=25)
    fuente = motor.FuenteArchivo(ruta, inicio_s=0.4, fin_s=1.2)
    assert fuente.total == 20
    assert len(list(fuente.fotogramas())) == 20
    fuente.cerrar()


# ---------- agregación ----------

def test_agregar_por_minuto_y_reloj_de_la_camara():
    r = dict(duracion_s=125.0, eventos=[(5.0, "IN"), (61.0, "OUT"), (62.0, "OUT"), (124.9, "IN")])
    v = servidor.agregar(r, "ESC01_20261130-1212_clip.mkv")
    assert (v["IN"], v["OUT"]) == (2, 2)
    assert [(b["IN"], b["OUT"]) for b in v["minutos"]] == [(1, 0), (0, 2), (1, 0)]
    assert v["reloj_inicio"] == "12:12"
    assert servidor.agregar(r, "otro_video.mp4")["reloj_inicio"] is None


def test_agregar_no_guarda_identificadores_de_personas():
    v = servidor.agregar(dict(duracion_s=60.0, eventos=[(1.0, "IN")]), "a.mp4")
    assert "eventos" not in v and "track_id" not in str(v)


# ---------- API: criterios de aceptación de SCRUM-56 ----------

def test_formato_no_admitido_no_altera_el_conteo(app):
    r = subir(app, b"hola", "notas.txt")
    assert r.status_code == 400 and "no cambió" in r.get_json()["error"]
    assert app.get("/api/metricas").get_json()["total"]["videos"] == 0


def test_archivo_danado_no_altera_el_conteo_ni_queda_en_disco(app):
    r = subir(app, b"esto no es un video", "falso.mp4")
    assert r.status_code == 400 and "no cambió" in r.get_json()["error"]
    assert app.get("/api/metricas").get_json()["total"]["videos"] == 0
    assert not any(servidor.TMP.iterdir())


def test_video_valido_actualiza_entradas_salidas_y_aforo(app, tmp_path, monkeypatch):
    doble_motor(monkeypatch, [(5.0, "IN"), (10.0, "IN"), (70.0, "OUT")], duracion_s=125.0)
    contenido = video_sintetico(tmp_path / "v.mp4").read_bytes()
    r = subir(app, contenido, "ESC01_20261130-1200.mp4")
    assert r.status_code == 202
    esperar_fin()
    assert servidor.estado["estado"] == "listo"
    t = app.get("/api/metricas").get_json()["total"]
    assert (t["IN"], t["OUT"], t["aforo_neto"], t["videos"]) == (2, 1, 1, 1)
    assert t["ritmo_IN_h"] == pytest.approx(2 / (125 / 3600), abs=0.1)
    assert not any(servidor.TMP.iterdir()), "el video cargado debe borrarse tras procesarse"


def test_el_conteo_se_acumula_entre_videos(app, tmp_path, monkeypatch):
    contenido = video_sintetico(tmp_path / "v.mp4").read_bytes()
    doble_motor(monkeypatch, [(1.0, "IN")])
    subir(app, contenido, "a.mp4"); esperar_fin()
    doble_motor(monkeypatch, [(1.0, "OUT"), (2.0, "OUT")])
    subir(app, contenido, "b.mp4"); esperar_fin()
    t = app.get("/api/metricas").get_json()["total"]
    assert (t["IN"], t["OUT"], t["aforo_neto"], t["videos"]) == (1, 2, -1, 2)


def test_fallo_durante_el_proceso_no_altera_el_conteo(app, tmp_path, monkeypatch):
    def falla(*_, **__):
        raise RuntimeError("se cayó a mitad del video")
    monkeypatch.setattr(servidor.motor, "contar", falla)
    r = subir(app, video_sintetico(tmp_path / "v.mp4").read_bytes(), "v.mp4")
    assert r.status_code == 202
    esperar_fin()
    assert servidor.estado["estado"] == "error" and "no cambió" in servidor.estado["mensaje"]
    assert app.get("/api/metricas").get_json()["total"]["videos"] == 0
    assert not any(servidor.TMP.iterdir())


def test_rechaza_un_segundo_video_mientras_procesa(app, tmp_path):
    servidor.estado["estado"] = "procesando"
    r = subir(app, video_sintetico(tmp_path / "v.mp4").read_bytes(), "v.mp4")
    assert r.status_code == 409


def test_quitar_un_video_descuenta_sus_cruces(app, tmp_path, monkeypatch):
    doble_motor(monkeypatch, [(1.0, "IN")])
    subir(app, video_sintetico(tmp_path / "v.mp4").read_bytes(), "a.mp4"); esperar_fin()
    vid = app.get("/api/metricas").get_json()["videos"][0]["id"]
    assert app.delete(f"/api/videos/{vid}").status_code == 200
    assert app.get("/api/metricas").get_json()["total"]["IN"] == 0
    assert app.delete(f"/api/videos/{vid}").status_code == 404


# ---------- exportación CSV (Should del charter) ----------

def test_exportar_csv_entrega_cruces_por_minuto(app, tmp_path, monkeypatch):
    doble_motor(monkeypatch, [(5.0, "IN"), (61.0, "OUT"), (62.0, "OUT")], duracion_s=125.0)
    subir(app, video_sintetico(tmp_path / "v.mp4").read_bytes(), "ESC01_20261130-1212_clip.mp4"); esperar_fin()
    r = app.get("/api/exportar.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    assert "attachment" in r.headers["Content-Disposition"]
    texto = r.get_data(as_text=True)
    assert texto.startswith("﻿"), "con BOM para que Excel lea bien los acentos"
    filas = [f.split(";") for f in texto.lstrip("﻿").strip().split("\r\n")]
    assert filas[0] == ["video", "procesado", "linea", "minuto", "hora", "entradas", "salidas", "neto"]
    assert [(f[3], f[4], f[5], f[6], f[7]) for f in filas[1:]] == [
        ("0", "12:12", "1", "0", "1"), ("1", "12:13", "0", "2", "-2"), ("2", "12:14", "0", "0", "0")]


def test_exportar_csv_sin_videos_y_sin_formulas(app, tmp_path, monkeypatch):
    texto = app.get("/api/exportar.csv").get_data(as_text=True)
    assert texto.lstrip("﻿").strip().count("\r\n") == 0, "sin videos: solo el encabezado"
    doble_motor(monkeypatch, [(1.0, "IN")], duracion_s=30.0)
    subir(app, video_sintetico(tmp_path / "v.mp4").read_bytes(), "=HYPERLINK(1).mp4"); esperar_fin()
    texto = app.get("/api/exportar.csv").get_data(as_text=True)
    assert "'=HYPERLINK(1).mp4" in texto, "un nombre que empieza con = no debe ejecutarse como fórmula en Excel"
    assert "track" not in texto.lower()
