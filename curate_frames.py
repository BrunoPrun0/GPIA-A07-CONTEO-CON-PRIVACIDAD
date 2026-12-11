#!/usr/bin/env python3
"""Curate frames from pedestrian videos.

Modes:
  sample: fast, automatic extraction at a fixed interval.
  review: accelerated playback with automatic interval captures and manual `s` captures.

A CSV manifest is appended so every frame can be traced to its source video,
frame index, timestamp, and capture reason.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Optional

import cv2

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MANIFEST_FIELDS = [
    "image_filename", "source_video", "source_id", "frame_index",
    "timestamp_seconds", "capture_reason", "fps_source", "width", "height"
]


def safe_slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(value).stem).strip("_")
    return slug or "video"


def read_manifest(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_manifest(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Rewrite atomically so an interrupted session does not truncate the manifest.
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def get_timestamp(cap: cv2.VideoCapture, frame_index: int, fps: float) -> float:
    ms = cap.get(cv2.CAP_PROP_POS_MSEC)
    if ms and ms >= 0:
        value = ms / 1000.0
        # Some codecs report zero or stale timestamps. Fall back to frame index.
        if frame_index == 0 or value > 0:
            return value
    return frame_index / fps if fps > 0 else 0.0


def make_filename(source_id: str, frame_index: int, timestamp: float) -> str:
    ms = max(0, int(round(timestamp * 1000)))
    return f"{source_id}__f{frame_index:09d}__t{ms:012d}ms.jpg"


class FrameWriter:
    def __init__(self, output_dir: Path, manifest_path: Path, source_video: Path,
                 source_id: str, fps: float, width: int, height: int,
                 jpeg_quality: int = 95):
        self.output_dir = output_dir
        self.manifest_path = manifest_path
        self.source_video = source_video
        self.source_id = source_id
        self.fps = fps
        self.width = width
        self.height = height
        self.jpeg_quality = jpeg_quality
        self.rows = read_manifest(manifest_path)
        self.saved_indices = {
            int(r["frame_index"]) for r in self.rows
            if r.get("source_id") == source_id and str(r.get("frame_index", "")).isdigit()
        }
        self.saved_count = 0

    def save(self, frame, frame_index: int, timestamp: float, reason: str) -> Optional[Path]:
        if frame_index in self.saved_indices:
            return None
        filename = make_filename(self.source_id, frame_index, timestamp)
        path = self.output_dir / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        ok = cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
        if not ok:
            raise RuntimeError(f"No se pudo escribir la imagen: {path}")
        self.rows.append({
            "image_filename": filename,
            "source_video": str(self.source_video),
            "source_id": self.source_id,
            "frame_index": frame_index,
            "timestamp_seconds": f"{timestamp:.3f}",
            "capture_reason": reason,
            "fps_source": f"{self.fps:.6f}",
            "width": self.width,
            "height": self.height,
        })
        self.saved_indices.add(frame_index)
        self.saved_count += 1
        write_manifest(self.manifest_path, self.rows)
        print(f"[GUARDADO] {filename} ({timestamp:.2f}s; {reason})")
        return path


def validate_video(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"No existe el video: {path}")
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"OpenCV no pudo abrir el video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if fps <= 0:
        cap.release()
        raise RuntimeError("El video no reporta un FPS válido.")
    return cap, fps, frame_count, width, height


def run_sample(args) -> None:
    video = Path(args.video).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()
    manifest_path = Path(args.manifest).expanduser().resolve() if args.manifest else output_dir.parent / "frames_manifest.csv"
    cap, fps, total_frames, width, height = validate_video(video)
    source_id = safe_slug(args.source_id or video.stem)
    writer = FrameWriter(output_dir, manifest_path, video, source_id, fps, width, height, args.jpeg_quality)

    start_frame = max(0, int(args.start_seconds * fps))
    end_frame = int(args.end_seconds * fps) if args.end_seconds is not None else total_frames
    end_frame = min(end_frame, total_frames) if total_frames > 0 else end_frame
    every_n = args.every_frames if args.every_frames else max(1, int(round(args.every_seconds * fps)))

    print(f"Video: {video.name} | {width}x{height} | {fps:.2f} FPS | {total_frames} frames")
    print(f"Extracción cada {every_n} frames (~{every_n / fps:.1f}s). Salida: {output_dir}")
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    frame_index = start_frame
    next_capture = start_frame
    while frame_index < end_frame:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_index >= next_capture:
            timestamp = frame_index / fps
            writer.save(frame, frame_index, timestamp, "periodic")
            next_capture += every_n
        frame_index += 1
        if args.progress_every > 0 and frame_index % args.progress_every == 0:
            print(f"  Procesados {frame_index}/{end_frame} frames", end="\r", flush=True)
    cap.release()
    print(f"\nTerminado. Nuevas capturas: {writer.saved_count}. Manifest: {manifest_path}")


def resize_for_preview(frame, max_width: int, max_height: int):
    h, w = frame.shape[:2]
    scale = min(max_width / w, max_height / h, 1.0)
    if scale < 1.0:
        preview = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    else:
        preview = frame.copy()
    return preview


def run_review(args) -> None:
    video = Path(args.video).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()
    manifest_path = Path(args.manifest).expanduser().resolve() if args.manifest else output_dir.parent / "frames_manifest.csv"
    cap, fps, total_frames, width, height = validate_video(video)
    source_id = safe_slug(args.source_id or video.stem)
    writer = FrameWriter(output_dir, manifest_path, video, source_id, fps, width, height, args.jpeg_quality)

    start_frame = max(0, int(args.start_seconds * fps))
    end_frame = int(args.end_seconds * fps) if args.end_seconds is not None else total_frames
    end_frame = min(end_frame, total_frames) if total_frames > 0 else end_frame
    every_n = args.every_frames if args.every_frames else max(1, int(round(args.every_seconds * fps)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    frame_index = start_frame - 1
    next_capture = start_frame
    paused = False
    current_frame = None
    current_timestamp = 0.0
    delay_ms = max(1, int(round(1000.0 / (fps * args.playback))))
    window = "UCN Frame Curator | SPACE pausa | S captura | Q salir"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)

    print("Controles: SPACE pausa/reanuda | S captura extra | N siguiente frame si pausado | Q salir")
    print(f"Reproducción: {args.playback}x | Captura automática cada ~{every_n / fps:.1f}s")
    try:
        while True:
            if not paused or current_frame is None:
                ok, frame = cap.read()
                if not ok:
                    break
                frame_index += 1
                if frame_index < start_frame:
                    continue
                if frame_index >= end_frame:
                    break
                current_frame = frame
                current_timestamp = frame_index / fps
                if frame_index >= next_capture:
                    writer.save(current_frame, frame_index, current_timestamp, "periodic_review")
                    next_capture += every_n

            preview = resize_for_preview(current_frame, args.max_width, args.max_height)
            status = f"{video.name} | frame {frame_index}/{total_frames} | {current_timestamp:.1f}s | {args.playback:g}x | {'PAUSA' if paused else 'PLAY'}"
            cv2.putText(preview, status, (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (20, 230, 255), 2, cv2.LINE_AA)
            cv2.putText(preview, "S: guardar momento extra | SPACE: pausa | Q: salir", (14, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.imshow(window, preview)
            key = cv2.waitKeyEx(delay_ms if not paused else 50)
            key &= 0xFF
            if key in (ord('q'), 27):
                break
            elif key == ord(' '):
                paused = not paused
            elif key == ord('s'):
                result = writer.save(current_frame, frame_index, current_timestamp, "manual_key")
                if result is None:
                    print("[INFO] Este fotograma ya está guardado.")
            elif key == ord('n') and paused:
                ok, frame = cap.read()
                if ok:
                    frame_index += 1
                    current_frame = frame
                    current_timestamp = frame_index / fps
            elif key == ord('b') and paused:
                target = max(start_frame, frame_index - 1)
                cap.set(cv2.CAP_PROP_POS_FRAMES, target)
                frame_index = target - 1
                ok, frame = cap.read()
                if ok:
                    frame_index = target
                    current_frame = frame
                    current_timestamp = frame_index / fps
    finally:
        cap.release()
        cv2.destroyAllWindows()
    print(f"Revisión terminada. Nuevas capturas: {writer.saved_count}. Manifest: {manifest_path}")


def build_parser():
    p = argparse.ArgumentParser(description="Muestreo automático y revisión de videos para dataset YOLO.")
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("sample", "review"):
        sp = sub.add_parser(command)
        sp.add_argument("--video", required=True, help="Ruta del video fuente")
        sp.add_argument("--output", default="data/curated/images", help="Carpeta donde guardar JPG")
        sp.add_argument("--manifest", default=None, help="CSV de trazabilidad; por defecto data/curated/frames_manifest.csv")
        sp.add_argument("--source-id", default=None, help="Identificador corto opcional para distinguir videos")
        sp.add_argument("--every-seconds", type=float, default=20.0, help="Intervalo automático en segundos (default: 20)")
        sp.add_argument("--every-frames", type=int, default=None, help="Alternativa: intervalo exacto en fotogramas")
        sp.add_argument("--start-seconds", type=float, default=0.0, help="Segundo inicial")
        sp.add_argument("--end-seconds", type=float, default=None, help="Segundo final; omitir para llegar al final")
        sp.add_argument("--jpeg-quality", type=int, default=95)
        if command == "sample":
            sp.add_argument("--progress-every", type=int, default=3000)
        else:
            sp.add_argument("--playback", type=float, default=4.0, help="Velocidad de revisión, por ejemplo 4x")
            sp.add_argument("--max-width", type=int, default=1400)
            sp.add_argument("--max-height", type=int, default=850)
    return p


def main():
    args = build_parser().parse_args()
    if args.every_seconds <= 0 or (args.every_frames is not None and args.every_frames <= 0):
        raise SystemExit("El intervalo de captura debe ser positivo.")
    if args.command == "review" and args.playback <= 0:
        raise SystemExit("--playback debe ser mayor que cero.")
    if args.command == "sample":
        run_sample(args)
    else:
        run_review(args)


if __name__ == "__main__":
    main()
