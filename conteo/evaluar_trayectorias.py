"""Cuenta cruces a partir de un _trayectorias.csv ya guardado, sin volver a correr YOLO.

Reproduce la lógica de contar_lineas.py: los pies (bottom-center) de cada track se pasan
frame a frame a la misma sv.LineZone, con el mismo minimum_crossing_threshold y la misma
regla de dirección (lado_in).

    python conteo/evaluar_trayectorias.py conteo/trayectorias_val_trayectorias.csv \
        --lineas A --inicio 10:30 --salida conteo/eval_val_A
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
import supervision as sv

from contar_lineas import LINEAS, a_segundos, lado, mmss


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("trayectorias")
    p.add_argument("--lineas", nargs="+", required=True, choices=list(LINEAS))
    p.add_argument("--inicio", required=True, help="mm:ss del video donde empieza el clip")
    p.add_argument("--fps", type=float, default=25.0)
    p.add_argument("--ancho", type=int, default=1920)
    p.add_argument("--alto", type=int, default=1080)
    p.add_argument("--min-frames", type=int, default=5)
    p.add_argument("--salida", default=None, help="prefijo para _eventos.csv (opcional)")
    args = p.parse_args()
    W, H = args.ancho, args.alto

    por_frame = defaultdict(list)
    with open(args.trayectorias, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            por_frame[int(r["frame_clip"])].append((int(r["track_id"]), float(r["x_rel"]) * W, float(r["y_rel"]) * H))

    zonas = {}
    for nombre in args.lineas:
        cfg = LINEAS[nombre]
        p1, p2, ref = [(x * W, y * H) for x, y in (cfg["p1"], cfg["p2"], cfg["lado_in"])]
        zonas[nombre] = dict(zona=sv.LineZone(start=sv.Point(*p1), end=sv.Point(*p2),
                                              triggering_anchors=[sv.Position.BOTTOM_CENTER],
                                              minimum_crossing_threshold=args.min_frames),
                             p1=p1, p2=p2, signo_in=np.sign(lado(p1, p2, ref)), IN=0, OUT=0)

    t_ini = a_segundos(args.inicio)
    eventos = []
    for n in range(max(por_frame) + 1):
        filas = por_frame.get(n, [])
        if filas:
            ids = np.array([t for t, _, _ in filas])
            xy = np.array([(x, y) for _, x, y in filas])
            cajas = np.column_stack([xy[:, 0] - 1, xy[:, 1] - 2, xy[:, 0] + 1, xy[:, 1]])
            det = sv.Detections(xyxy=cajas.astype(float), tracker_id=ids, class_id=np.zeros(len(ids), int))
        else:
            det = sv.Detections.empty()
            det.tracker_id = np.empty(0, int)
        for nombre, z in zonas.items():
            a, b = z["zona"].trigger(det)
            for i in np.flatnonzero(a | b):
                ev = "IN" if np.sign(lado(z["p1"], z["p2"], xy[i])) == z["signo_in"] else "OUT"
                z[ev] += 1
                eventos.append((f"{n / args.fps:.2f}", mmss(t_ini + n / args.fps), nombre, ev, int(ids[i])))

    for e in eventos:
        print(",".join(map(str, e)))
    for nombre, z in zonas.items():
        print(f"Linea {nombre}: IN {z['IN']} | OUT {z['OUT']}")
    if args.salida:
        with open(f"{args.salida}_eventos.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["segundo_clip", "tiempo_video", "linea", "evento", "track_id"])
            w.writerows(eventos)
        print(f"Eventos: {Path(f'{args.salida}_eventos.csv').resolve()}")


if __name__ == "__main__":
    main()
