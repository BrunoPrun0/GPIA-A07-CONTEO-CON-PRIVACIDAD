#!/usr/bin/env python3
"""Pre-annotate curated pedestrian frames with a YOLO detector.

Predictions are saved as standard YOLO Detection labels (class 0 = person).
Every generated label is marked PREANNOTATED in annotation_status.csv and must
be reviewed with annotate_yolo.py before it is used for training.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
STATUS_FIELDS = ["image_filename", "status", "model", "imgsz", "conf", "iou", "detections"]


def read_status(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return {row["image_filename"]: row for row in csv.DictReader(f) if row.get("image_filename")}


def write_status(path: Path, records: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=STATUS_FIELDS)
        writer.writeheader()
        for key in sorted(records):
            writer.writerow({field: records[key].get(field, "") for field in STATUS_FIELDS})
    tmp.replace(path)


def xyxy_to_yolo(box, width: int, height: int) -> str:
    x1, y1, x2, y2 = map(float, box)
    x1 = max(0.0, min(float(width), x1))
    x2 = max(0.0, min(float(width), x2))
    y1 = max(0.0, min(float(height), y1))
    y2 = max(0.0, min(float(height), y2))
    if x2 <= x1 or y2 <= y1:
        raise ValueError("El detector produjo una caja degenerada.")
    xc, yc = ((x1 + x2) / 2) / width, ((y1 + y2) / 2) / height
    bw, bh = (x2 - x1) / width, (y2 - y1) / height
    return f"0 {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}"


def main() -> None:
    p = argparse.ArgumentParser(description="Genera preanotaciones YOLO para personas; requiere revisión humana.")
    p.add_argument("--images", default="data/curated/images")
    p.add_argument("--labels", default="data/curated/labels")
    p.add_argument("--model", default="yolo11x.pt", help="Pesos del preanotador; default yolo11x.pt (alternativa: yolo11l.pt)")
    p.add_argument("--imgsz", type=int, default=960)
    p.add_argument("--conf", type=float, default=0.10)
    p.add_argument("--iou", type=float, default=0.70, help="IoU de NMS")
    p.add_argument("--max-det", type=int, default=500)
    p.add_argument("--device", default=None, help="Ej. cpu, 0. Por defecto, Ultralytics elige automáticamente.")
    p.add_argument("--overwrite", action="store_true", help="Sobrescribe labels existentes; usar con cuidado.")
    p.add_argument("--status", default=None, help="CSV de estado; default <labels parent>/annotation_status.csv")
    args = p.parse_args()

    images_dir, labels_dir = Path(args.images).resolve(), Path(args.labels).resolve()
    if not images_dir.is_dir():
        raise SystemExit(f"No existe la carpeta de imágenes: {images_dir}")
    images = sorted(x for x in images_dir.rglob("*") if x.suffix.lower() in IMAGE_EXTENSIONS)
    if not images:
        raise SystemExit(f"No se encontraron imágenes en {images_dir}")
    if args.imgsz <= 0 or args.max_det <= 0 or not 0 <= args.conf <= 1 or not 0 < args.iou < 1:
        raise SystemExit("Comprueba imgsz, max-det, conf (0..1) e iou (0..1).")

    status_path = Path(args.status).resolve() if args.status else labels_dir.parent / "annotation_status.csv"
    status = read_status(status_path)
    print(f"Cargando preanotador: {args.model}")
    print(f"Imágenes: {len(images)} | imgsz={args.imgsz} | conf={args.conf} | NMS IoU={args.iou}")
    print("IMPORTANTE: las cajas generadas son PREANOTACIONES y deben revisarse todas.")
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit("Falta Ultralytics. Instala con: pip install ultralytics") from exc
    model = YOLO(args.model)

    created = skipped = 0
    for index, image_path in enumerate(images, start=1):
        relative = image_path.relative_to(images_dir)
        label_path = (labels_dir / relative).with_suffix(".txt")
        if label_path.exists() and not args.overwrite:
            # Preserve reviewed/manual status. If a previous interrupted run wrote
            # the label but not its status row, explicitly mark it as unverified.
            if image_path.name not in status:
                status[image_path.name] = {
                    "image_filename": image_path.name,
                    "status": "unverified_existing_label",
                    "model": "",
                    "imgsz": "",
                    "conf": "",
                    "iou": "",
                    "detections": "",
                }
            skipped += 1
            continue
        frame = cv2.imread(str(image_path))
        if frame is None:
            print(f"[ERROR] No se pudo leer {image_path}")
            continue
        height, width = frame.shape[:2]
        kwargs = {
            "source": frame,
            "classes": [0],
            "conf": args.conf,
            "iou": args.iou,
            "imgsz": args.imgsz,
            "max_det": args.max_det,
            "verbose": False,
        }
        if args.device:
            kwargs["device"] = args.device
        result = model.predict(**kwargs)[0]
        lines = []
        detections = 0
        if result.boxes is not None and len(result.boxes) > 0:
            boxes = result.boxes.xyxy.cpu().numpy()
            detections = len(boxes)
            lines = [xyxy_to_yolo(box, width, height) for box in boxes]
        label_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = label_path.with_suffix(".txt.tmp")
        tmp.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        tmp.replace(label_path)

        status[image_path.name] = {
            "image_filename": image_path.name,
            "status": "preannotated",
            "model": args.model,
            "imgsz": args.imgsz,
            "conf": args.conf,
            "iou": args.iou,
            "detections": detections,
        }
        created += 1
        if created % 20 == 0 or index == len(images):
            write_status(status_path, status)
            print(f"[{index}/{len(images)}] procesadas; nuevas preanotaciones={created}; omitidas={skipped}")

    write_status(status_path, status)
    print("\n===== PREANOTACIÓN COMPLETADA =====")
    print(f"Imágenes encontradas: {len(images)}")
    print(f"Labels generados: {created}")
    print(f"Labels existentes omitidos: {skipped}")
    print(f"Estado: {status_path}")
    print("Siguiente paso: python annotate_yolo.py --images ... --labels ...")


if __name__ == "__main__":
    main()
