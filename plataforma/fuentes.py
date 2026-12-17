"""Fuentes de video para el motor de conteo (SCRUM-57).

El motor solo necesita fotogramas en memoria y sus datos básicos. Para contar desde otro origen
se crea una clase que herede de FuenteVideo y se pasa a motor.contar_fuente(), sin modificar
la detección, el seguimiento ni el conteo.

Hoy la única fuente implementada es FuenteArchivo. La conexión a una cámara en vivo está fuera
de alcance (CR-01): además de una fuente nueva, requiere acceso a la cámara, procesar a la
velocidad del video y guardar los conteos sin esperar a que termine.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np


class VideoInvalido(Exception):
    """La fuente no se puede leer como video; el conteo acumulado no se toca."""


class FuenteVideo(ABC):
    """Contrato: estos datos, más fotogramas BGR en orden y todos de ancho x alto."""

    fps: float
    ancho: int
    alto: int
    total: int | None = None  # fotogramas a entregar; None si no se conoce el final
    inicio_s: float = 0.0     # segundo del video que corresponde al primer fotograma

    @abstractmethod
    def fotogramas(self) -> Iterator[np.ndarray]:
        """Entrega los fotogramas en memoria, sin escribirlos a disco."""

    def cerrar(self) -> None:
        """Libera los recursos. El motor la llama siempre, aunque el conteo falle."""


class FuenteArchivo(FuenteVideo):
    """Un archivo de video, completo o entre inicio_s y fin_s."""

    def __init__(self, ruta: Path, inicio_s: float = 0.0, fin_s: float | None = None):
        info = inspeccionar(ruta)
        self.fps, self.ancho, self.alto = info["fps"], info["ancho"], info["alto"]
        f_ini = int(inicio_s * self.fps)
        f_fin = int(fin_s * self.fps) if fin_s else (info["frames"] or None)
        self.total = (f_fin - f_ini) if f_fin else None
        self.inicio_s = inicio_s
        self._cap = cv2.VideoCapture(str(ruta))
        if f_ini:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, f_ini)

    def fotogramas(self) -> Iterator[np.ndarray]:
        n = 0
        while self.total is None or n < self.total:
            ok, frame = self._cap.read()
            if not ok:
                return
            yield frame
            n += 1

    def cerrar(self) -> None:
        self._cap.release()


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
