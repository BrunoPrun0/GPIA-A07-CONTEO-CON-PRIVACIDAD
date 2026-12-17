"""Motor de conteo para videos cargados (SCRUM-56).

Misma cadena validada en conteo/contar_lineas.py: YOLO11s ajustado -> ByteTrack ->
sv.LineZone con la línea fija de config.json. Los frames solo se leen en memoria:
no se escribe ninguna imagen y el resultado son solo instantes de cruce y sentido.
De dónde vienen los frames lo decide la fuente (ver fuentes.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import supervision as sv
from trackers import ByteTrackTracker
from ultralytics import YOLO

from fuentes import FuenteArchivo, FuenteVideo, VideoInvalido, inspeccionar  # noqa: F401  (servidor.py los usa desde aquí)

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "conteo"))
from contar_lineas import LINEAS, lado  # noqa: E402  (una sola definición de las líneas)


_modelos: dict[str, YOLO] = {}


def cargar_modelo(ruta: str) -> YOLO:
    if ruta not in _modelos:
        _modelos[ruta] = YOLO(str(RAIZ / ruta))
    return _modelos[ruta]


def contar(ruta: Path, cfg: dict, progreso=None, inicio_s: float = 0.0, fin_s: float | None = None) -> dict:
    """Cuenta los cruces de un archivo de video."""
    return contar_fuente(FuenteArchivo(ruta, inicio_s, fin_s), cfg, progreso)


def contar_fuente(fuente: FuenteVideo, cfg: dict, progreso=None) -> dict:
    """Procesa una fuente y devuelve los cruces (segundo dentro del video, 'IN'/'OUT')."""
    try:
        return _contar(fuente, cfg, progreso)
    finally:
        fuente.cerrar()


def _contar(fuente: FuenteVideo, cfg: dict, progreso) -> dict:
    fps, W, H = fuente.fps, fuente.ancho, fuente.alto
    f_ini = int(fuente.inicio_s * fps)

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
    for frame in fuente.fotogramas():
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
            progreso(n, fuente.total)
    if n == 0:
        raise VideoInvalido("El video no tiene fotogramas que procesar.")
    return dict(fps=fps, frames=n, duracion_s=round(n / fps, 2), inicio_s=fuente.inicio_s, eventos=eventos)
