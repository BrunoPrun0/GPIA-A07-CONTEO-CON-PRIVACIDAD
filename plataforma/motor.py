"""Motor de conteo para videos cargados (SCRUM-56).

Misma cadena validada en conteo/contar_lineas.py: YOLO11s ajustado -> ByteTrack ->
sv.LineZone con la línea fija de config.json. Los frames solo se leen en memoria:
no se escribe ninguna imagen y el resultado son solo instantes de cruce y sentido.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import supervision as sv
from trackers import ByteTrackTracker
from ultralytics import YOLO

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "conteo"))
from contar_lineas import LINEAS, lado  # noqa: E402  (una sola definición de las líneas)


class VideoInvalido(Exception):
    """El archivo no se puede leer como video; el conteo acumulado no se toca."""


_modelos: dict[str, YOLO] = {}


def cargar_modelo(ruta: str) -> YOLO:
    if ruta not in _modelos:
        _modelos[ruta] = YOLO(str(RAIZ / ruta))
    return _modelos[ruta]


def inspeccionar(ruta: Path) -> dict:
    """Valida que el archivo sea un video legible antes de procesarlo."""
    cap = cv2.VideoCapture(str(ruta))
    try:
        if not cap.isOpened():
            raise VideoInvalido("El archivo no se pudo abrir como video.")
        fps = cap.get(cv2.CAP_PROP_FPS)
        W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        ok, _ = cap.read()
        if not ok or fps <= 0 or W <= 0 or H <= 0:
            raise VideoInvalido("El archivo no contiene fotogramas de video legibles.")
        return dict(fps=fps, ancho=W, alto=H, frames=max(n, 0))
    finally:
        cap.release()


def contar(ruta: Path, cfg: dict, progreso=None, inicio_s: float = 0.0, fin_s: float | None = None) -> dict:
    """Procesa el video y devuelve los cruces (segundo dentro del video, 'IN'/'OUT')."""
    info = inspeccionar(ruta)
    fps, W, H = info["fps"], info["ancho"], info["alto"]
    cap = cv2.VideoCapture(str(ruta))
    f_ini = int(inicio_s * fps)
    f_fin = int(fin_s * fps) if fin_s else (info["frames"] or None)
    if f_ini:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_ini)
    total = (f_fin - f_ini) if f_fin else None

    linea = LINEAS[cfg["linea"]]
    p1, p2, ref = [(x * W, y * H) for x, y in (linea["p1"], linea["p2"], linea["lado_in"])]
    zona = sv.LineZone(start=sv.Point(*p1), end=sv.Point(*p2),
                       triggering_anchors=[sv.Position.BOTTOM_CENTER],
                       minimum_crossing_threshold=cfg["min_frames"])
    signo_in = np.sign(lado(p1, p2, ref))
    modelo = cargar_modelo(cfg["modelo"])
    tracker = ByteTrackTracker(frame_rate=fps, track_activation_threshold=cfg["activacion"],
                               high_conf_det_threshold=cfg["activacion"])

    eventos, n = [], 0
    try:
        while total is None or n < total:
            ok, frame = cap.read()
            if not ok:
                break
            r = modelo(frame, classes=[0], conf=cfg["conf"], imgsz=cfg["imgsz"], verbose=False)[0]
            det = tracker.update(sv.Detections.from_ultralytics(r))
            det = det[det.tracker_id != -1]
            a, b = zona.trigger(det)
            if (a | b).any():
                anclas = det.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
                for i in np.flatnonzero(a | b):
                    ev = "IN" if np.sign(lado(p1, p2, anclas[i])) == signo_in else "OUT"
                    eventos.append((round((f_ini + n) / fps, 2), ev))
            n += 1
            if progreso and n % 25 == 0:
                progreso(n, total)
    finally:
        cap.release()
    if n == 0:
        raise VideoInvalido("El video no tiene fotogramas que procesar.")
    return dict(fps=fps, frames=n, duracion_s=round(n / fps, 2), inicio_s=inicio_s, eventos=eventos)
