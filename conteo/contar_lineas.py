"""Conteo IN/OUT de personas en un tramo de video, con una o varias líneas a la vez.

Pipeline: YOLO (best.pt custom) -> ByteTrack -> una sv.LineZone por línea.
La dirección se decide de forma explícita: un cruce es IN si la persona queda del
lado de la línea donde está el punto de referencia `lado_in`, y OUT si no.

Ejemplo (calibración en validation, minutos 12-17 de video12pm, líneas A y B):
    python conteo/contar_lineas.py VIDEO.mkv --inicio 12:00 --fin 17:00 \
        --salida conteo/calibracion_val --lineas A B

--difuminar desenfoca a las personas en el video de salida (obligatorio si se publica).
"""
from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import cv2
import numpy as np
import supervision as sv
from trackers import ByteTrackTracker
from ultralytics import YOLO

RAIZ = Path(__file__).resolve().parents[1]

# Coordenadas relativas (0-1): inicio, fin y un punto del lado "IN".
LINEAS = {
    "A": dict(p1=(0.50, 0.32), p2=(0.50, 1.00), lado_in=(0.90, 0.66), color=(0, 0, 255)),
    "B": dict(p1=(0.62, 0.32), p2=(0.38, 1.00), lado_in=(0.90, 0.90), color=(255, 0, 255)),
    # B prolongada hasta el fondo del paso de cebra (propuesta Felipe) y corrida ~0.035 a la izquierda
    # para que vaya por el borde del lomo de toro y no sobre las franjas (evita cruces repetidos).
    # Captura a quien sale rodeando el extremo superior de A hacia la salida de autos.
    "Bext": dict(p1=(0.652, 0.13), p2=(0.345, 1.00), lado_in=(0.90, 0.90), color=(255, 0, 255)),
    # Entrada izquierda (flechas azul/verde): bajar cruzando C es IN.
    "C": dict(p1=(0.00, 0.62), p2=(0.50, 0.62), lado_in=(0.25, 0.90), color=(0, 200, 0)),
}


def a_segundos(txt: str) -> float:
    partes = [float(p) for p in txt.split(":")]
    s = 0.0
    for p in partes:
        s = s * 60 + p
    return s


def mmss(seg: float) -> str:
    return f"{int(seg // 60):02d}:{seg % 60:05.2f}"


def lado(p1, p2, pt) -> float:
    """Signo del producto cruz: indica a qué lado de la recta p1->p2 está pt."""
    return (p2[0] - p1[0]) * (pt[1] - p1[1]) - (p2[1] - p1[1]) * (pt[0] - p1[0])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--inicio", required=True, help="mm:ss dentro del video")
    p.add_argument("--fin", required=True, help="mm:ss dentro del video")
    p.add_argument("--lineas", nargs="+", default=["A"], choices=list(LINEAS))
    p.add_argument("--combinar", nargs="+", choices=list(LINEAS), default=None,
                   help="contador conjunto: cada persona (track) suma como máximo 1 IN y 1 OUT entre estas líneas")
    p.add_argument("--modelo", default=str(RAIZ / "models/custom_v1/weights/best.pt"))
    p.add_argument("--imgsz", type=int, default=960)
    p.add_argument("--conf", type=float, default=0.25)
    p.add_argument("--activacion", type=float, default=0.4)
    p.add_argument("--min-frames", type=int, default=5)
    p.add_argument("--salida", required=True, help="prefijo de salida (se crean .mp4 y _eventos.csv)")
    p.add_argument("--difuminar", action="store_true")
    p.add_argument("--trayectorias", action="store_true", help="guarda la posición de los pies de cada track por frame")
    p.add_argument("--ancho-video", type=int, default=1280, help="ancho del video de salida")
    p.add_argument("--ciego", action="store_true",
                   help="solo guarda trayectorias: sin líneas, sin video y sin conteos (para test antes de fijar la definición)")
    args = p.parse_args()
    if args.ciego:
        args.lineas, args.combinar, args.trayectorias = [], None, True

    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    W, H = int(cap.get(3)), int(cap.get(4))
    f_ini, f_fin = int(a_segundos(args.inicio) * fps), int(a_segundos(args.fin) * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, f_ini)
    total = f_fin - f_ini

    abs_pt = lambda xy: (xy[0] * W, xy[1] * H)
    zonas = {}
    for nombre in args.lineas:
        cfg = LINEAS[nombre]
        p1, p2, ref = abs_pt(cfg["p1"]), abs_pt(cfg["p2"]), abs_pt(cfg["lado_in"])
        zonas[nombre] = dict(
            zona=sv.LineZone(start=sv.Point(*p1), end=sv.Point(*p2),
                             triggering_anchors=[sv.Position.BOTTOM_CENTER],
                             minimum_crossing_threshold=args.min_frames),
            p1=p1, p2=p2, signo_in=np.sign(lado(p1, p2, ref)), color=cfg["color"],
            IN=0, OUT=0,
        )

    nombre_comb = "+".join(args.combinar) if args.combinar else None
    comb = dict(IN=0, OUT=0, vistos=set(), color=(0, 255, 255)) if args.combinar else None

    modelo = YOLO(args.modelo)
    tracker = ByteTrackTracker(frame_rate=fps, track_activation_threshold=args.activacion,
                               high_conf_det_threshold=args.activacion)
    blur = sv.BlurAnnotator(kernel_size=61)
    cajas = sv.BoxAnnotator(thickness=2)
    etiquetas = sv.LabelAnnotator(text_scale=0.6, text_thickness=1)

    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    escala = args.ancho_video / W
    tam = (args.ancho_video, int(H * escala))
    writer = None if args.ciego else cv2.VideoWriter(
        str(salida.with_suffix(".mp4")), cv2.VideoWriter_fourcc(*"mp4v"), fps, tam)

    eventos = []
    trayectorias = []
    t0 = time.perf_counter()
    for n in range(total):
        ok, frame = cap.read()
        if not ok:
            print(f"Fin de video antes de lo esperado en frame {n}")
            break
        r = modelo(frame, classes=[0], conf=args.conf, imgsz=args.imgsz, verbose=False)[0]
        todas = sv.Detections.from_ultralytics(r)
        det = tracker.update(todas)
        det = det[det.tracker_id != -1]
        seg_clip = n / fps
        seg_video = (f_ini + n) / fps

        anclas = det.get_anchors_coordinates(sv.Position.BOTTOM_CENTER) if len(det) else np.empty((0, 2))
        if args.trayectorias:
            trayectorias += [(n, int(t), round(x / W, 4), round(yy / H, 4)) for t, (x, yy) in zip(det.tracker_id, anclas)]
        for nombre, z in zonas.items():
            cruza_a, cruza_b = z["zona"].trigger(det)
            for i in np.flatnonzero(cruza_a | cruza_b):
                es_in = np.sign(lado(z["p1"], z["p2"], anclas[i])) == z["signo_in"]
                ev = "IN" if es_in else "OUT"
                z[ev] += 1
                tid = int(det.tracker_id[i])
                eventos.append((f"{seg_clip:.2f}", mmss(seg_video), nombre, ev, tid))
                if comb is not None and nombre in args.combinar and (tid, ev) not in comb["vistos"]:
                    comb["vistos"].add((tid, ev))
                    comb[ev] += 1
                    eventos.append((f"{seg_clip:.2f}", mmss(seg_video), nombre_comb, ev, tid))

        if writer is None:
            if n % 500 == 0 and n:
                vel = n / (time.perf_counter() - t0)
                print(f"{n}/{total} frames | {vel:.1f} FPS | faltan ~{(total - n) / vel / 60:.1f} min", flush=True)
            continue

        vis = blur.annotate(frame.copy(), todas) if args.difuminar else frame.copy()
        vis = cajas.annotate(vis, det)
        vis = etiquetas.annotate(vis, det, labels=[f"#{t}" for t in det.tracker_id])
        for nombre, z in zonas.items():
            cv2.line(vis, tuple(map(int, z["p1"])), tuple(map(int, z["p2"])), z["color"], 5)
        vis = cv2.resize(vis, tam)
        filas = [(f"Linea {n}", z) for n, z in zonas.items()] + ([(f"Total {nombre_comb}", comb)] if comb else [])
        y = 40
        cv2.rectangle(vis, (0, 0), (430, 30 + 38 * len(filas) + 10), (0, 0, 0), -1)
        cv2.putText(vis, f"video {mmss(seg_video)}", (10, 28), 0, 0.8, (255, 255, 255), 2)
        for texto, z in filas:
            y += 38
            cv2.putText(vis, f"{texto}: IN {z['IN']}  OUT {z['OUT']}", (10, y), 0, 0.9, z["color"], 2)
        writer.write(vis)

        if n % 500 == 0 and n:
            vel = n / (time.perf_counter() - t0)
            print(f"{n}/{total} frames | {vel:.1f} FPS | faltan ~{(total - n) / vel / 60:.1f} min", flush=True)

    if writer is not None:
        writer.release()
        with open(f"{salida}_eventos.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["segundo_clip", "tiempo_video", "linea", "evento", "track_id"])
            w.writerows(eventos)

    if args.trayectorias:
        with open(f"{salida}_trayectorias.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["frame_clip", "track_id", "x_rel", "y_rel"])  # pies (bottom-center), coords 0-1
            w.writerows(trayectorias)

    print(f"\nTramo {args.inicio}-{args.fin} | {total} frames | {total / (time.perf_counter() - t0):.1f} FPS")
    if writer is None:
        print(f"Modo ciego: solo trayectorias en {Path(f'{salida}_trayectorias.csv').resolve()}")
        return
    for nombre, z in zonas.items():
        print(f"Linea {nombre}: IN {z['IN']} | OUT {z['OUT']}")
    if comb:
        print(f"Total {nombre_comb}: IN {comb['IN']} | OUT {comb['OUT']}")
    print(f"Video: {salida.with_suffix('.mp4').resolve()}")
    print(f"Eventos: {Path(f'{salida}_eventos.csv').resolve()}")


if __name__ == "__main__":
    main()
