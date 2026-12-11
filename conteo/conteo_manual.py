"""Conteo manual asistido: reproduce un tramo de video y registra cada cruce con una tecla.

Sirve para el conteo de referencia de los tramos de test (SCRUM-58/45). NO usa el modelo:
solo muestra el video y la línea de conteo, así que el conteo sigue siendo ciego.
Protocolo: contar primero con esta herramienta y solo después correr contar_lineas.py.

    python conteo/conteo_manual.py VIDEO.mkv --inicio 35:00 --fin 40:00 \
        --salida conteo/conteo_manual_test_3500-4000.csv

Teclas (ventana del video):
    I            entrada (IN: cruza la línea hacia el campus)
    O            salida  (OUT: cruza la línea hacia el portón)
    Espacio      pausa / continuar
    A  D  o  ←  →   retroceder / avanzar 2 s
    ,  .         fotograma anterior / siguiente (en pausa)
    -  +         más lento / más rápido (0.25x a 2x)
    Z o Retroceso   deshacer la última marca
    Q o Esc      guardar y salir (también al cerrar la ventana)

Cada marca se guarda al instante en el CSV. Si el CSV ya existe, se cargan sus marcas y se
puede seguir donde se quedó. Privacidad: no se escribe ningún fotograma en disco.
"""
from __future__ import annotations

import argparse
import ast
import csv
import time
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
VELOCIDADES = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
ANCHO = 1280
IZQ, DER = {2424832, ord("a"), ord("A")}, {2555904, ord("d"), ord("D")}


def leer_lineas() -> dict:
    """Lee LINEAS de contar_lineas.py sin importarlo (así no se carga YOLO ni el modelo)."""
    arbol = ast.parse((AQUI / "contar_lineas.py").read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", "") == "LINEAS" for t in nodo.targets):
            # cada línea está escrita como dict(p1=(…), p2=(…), …): se leen sus argumentos literales
            return {ast.literal_eval(k): {kw.arg: ast.literal_eval(kw.value) for kw in v.keywords}
                    for k, v in zip(nodo.value.keys, nodo.value.values)}
    raise RuntimeError("No encontré LINEAS en contar_lineas.py")


def a_segundos(txt: str) -> float:
    s = 0.0
    for p in txt.split(":"):
        s = s * 60 + float(p)
    return s


def mmss(seg: float) -> str:
    return f"{int(seg // 60):02d}:{seg % 60:05.2f}"


def guardar(ruta: Path, marcas: list[dict], inicio_s: float) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["segundo_clip", "tiempo_video", "evento", "nota"])
        for m in sorted(marcas, key=lambda m: m["t"]):
            w.writerow([f"{m['t'] - inicio_s:.2f}", mmss(m["t"]), m["evento"], m.get("nota", "")])
    tmp.replace(ruta)  # escritura atómica: nunca queda un CSV a medias


def cargar(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8-sig") as f:
        return [dict(t=a_segundos(r["tiempo_video"]), evento=r["evento"], nota=r.get("nota", ""))
                for r in csv.DictReader(f) if r.get("evento") in ("IN", "OUT")]


def texto(img, txt, org, escala=0.6, color=(255, 255, 255), grosor=1):
    cv2.putText(img, txt, org, cv2.FONT_HERSHEY_SIMPLEX, escala, (0, 0, 0), grosor + 3, cv2.LINE_AA)
    cv2.putText(img, txt, org, cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor, cv2.LINE_AA)


def main() -> None:
    lineas = leer_lineas()
    p = argparse.ArgumentParser(description="Conteo manual de cruces con teclas I (entrada) y O (salida).")
    p.add_argument("video")
    p.add_argument("--inicio", required=True, help="mm:ss dentro del video")
    p.add_argument("--fin", required=True, help="mm:ss dentro del video")
    p.add_argument("--salida", required=True, help="CSV donde se guardan las marcas")
    p.add_argument("--linea", default="Bext", choices=[*lineas, "ninguna"],
                   help="línea de referencia que se dibuja (por defecto Bext, la definitiva)")
    a = p.parse_args()

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"No se pudo abrir el video: {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    ini_s, fin_s = a_segundos(a.inicio), a_segundos(a.fin)
    if fin_s <= ini_s:
        raise SystemExit("--fin debe ser posterior a --inicio")
    ini_f, fin_f = round(ini_s * fps), round(fin_s * fps)
    salida = Path(a.salida)
    marcas = cargar(salida)
    if marcas:
        print(f"Se cargaron {len(marcas)} marcas de {salida}. Se sigue desde ahí.")

    def ir_a(f: int):
        f = max(ini_f, min(fin_f, f))
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        return f, (img if ok else None)

    pos, frame = ir_a(ini_f)
    if frame is None:
        raise SystemExit("No se pudo leer el video en --inicio.")
    reproduciendo, vel_i = False, VELOCIDADES.index(1.0)
    t_ref, pos_ref = time.perf_counter(), pos
    destello = (0.0, "")  # (hasta cuándo, texto) para confirmar visualmente cada marca

    ventana = "Conteo manual - I entrada, O salida, Espacio pausa, Q guardar y salir"
    cv2.namedWindow(ventana, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(ventana, ANCHO, int(ANCHO * frame.shape[0] / frame.shape[1]))

    while True:
        if reproduciendo:
            objetivo = min(fin_f, pos_ref + int((time.perf_counter() - t_ref) * fps * VELOCIDADES[vel_i]))
            if objetivo > pos:
                for _ in range(objetivo - pos - 1):
                    cap.grab()
                ok, img = cap.read()
                if ok:
                    frame = img
                pos = objetivo
            if pos >= fin_f:
                reproduciendo = False

        alto = int(ANCHO * frame.shape[0] / frame.shape[1])
        vista = cv2.resize(frame, (ANCHO, alto))
        if a.linea != "ninguna":
            L = lineas[a.linea]
            p1 = (int(L["p1"][0] * ANCHO), int(L["p1"][1] * alto))
            p2 = (int(L["p2"][0] * ANCHO), int(L["p2"][1] * alto))
            cv2.line(vista, p1, p2, (255, 0, 255), 2, cv2.LINE_AA)
            li = (int(L["lado_in"][0] * ANCHO), int(L["lado_in"][1] * alto))
            texto(vista, "lado IN (campus)", (li[0] - 150, li[1]), 0.55, (255, 0, 255))

        t = pos / fps
        n_in = sum(m["evento"] == "IN" for m in marcas)
        n_out = len(marcas) - n_in
        estado = "REPRODUCIENDO" if reproduciendo else ("FIN DEL TRAMO" if pos >= fin_f else "PAUSA")
        cv2.rectangle(vista, (0, 0), (ANCHO, 64), (0, 0, 0), -1)
        texto(vista, f"{mmss(t)}  ({mmss(t - ini_s)} / {mmss(fin_s - ini_s)} del tramo)   {VELOCIDADES[vel_i]}x   {estado}",
              (12, 26), 0.65)
        texto(vista, f"IN {n_in}    OUT {n_out}", (12, 54), 0.7, (120, 255, 120), 2)
        texto(vista, "I entrada | O salida | Espacio pausa | A/D -/+2s | ,/. fotograma | -/+ velocidad | Z deshacer | Q salir",
              (12, alto - 12), 0.5, (230, 230, 230))
        prog = (pos - ini_f) / max(1, fin_f - ini_f)
        cv2.rectangle(vista, (0, 64), (int(ANCHO * prog), 68), (255, 140, 40), -1)
        for i, m in enumerate(sorted(marcas, key=lambda m: m["t"])[-5:][::-1]):
            texto(vista, f"{mmss(m['t'])}  {m['evento']}", (ANCHO - 170, 96 + 24 * i), 0.55,
                  (120, 255, 120) if m["evento"] == "IN" else (80, 170, 255))
        if time.perf_counter() < destello[0]:
            texto(vista, destello[1], (ANCHO // 2 - 120, alto // 2), 1.4, (0, 255, 255), 3)
        cv2.imshow(ventana, vista)

        k = cv2.waitKeyEx(10)
        if cv2.getWindowProperty(ventana, cv2.WND_PROP_VISIBLE) < 1:
            break
        if k == -1:
            continue
        c = k & 0xFF if k < 256 else None
        if c in (ord("q"), ord("Q"), 27):
            break
        elif c in (ord("i"), ord("I"), ord("o"), ord("O")):
            ev = "IN" if c in (ord("i"), ord("I")) else "OUT"
            marcas.append(dict(t=t, evento=ev, nota=""))
            guardar(salida, marcas, ini_s)
            destello = (time.perf_counter() + 0.6, f"{ev}  {mmss(t)}")
        elif c in (ord("z"), ord("Z"), 8) and marcas:
            quitada = marcas.pop()
            guardar(salida, marcas, ini_s)
            destello = (time.perf_counter() + 0.8, f"deshecho {quitada['evento']} {mmss(quitada['t'])}")
        elif c == ord(" "):
            if pos >= fin_f:
                pos, frame = ir_a(ini_f)
            reproduciendo = not reproduciendo
            t_ref, pos_ref = time.perf_counter(), pos
        elif k in IZQ or k in DER:
            pos, img = ir_a(pos + (-1 if k in IZQ else 1) * round(2 * fps))
            frame = img if img is not None else frame
            t_ref, pos_ref = time.perf_counter(), pos
        elif c in (ord(","), ord(".")) and not reproduciendo:
            pos, img = ir_a(pos + (-1 if c == ord(",") else 1))
            frame = img if img is not None else frame
        elif c in (ord("-"), ord("+"), ord("=")):
            vel_i = max(0, vel_i - 1) if c == ord("-") else min(len(VELOCIDADES) - 1, vel_i + 1)
            t_ref, pos_ref = time.perf_counter(), pos

    cap.release()
    cv2.destroyAllWindows()
    guardar(salida, marcas, ini_s)
    n_in = sum(m["evento"] == "IN" for m in marcas)
    print(f"Guardado {salida}: IN {n_in}, OUT {len(marcas) - n_in} ({len(marcas)} marcas).")


if __name__ == "__main__":
    main()
