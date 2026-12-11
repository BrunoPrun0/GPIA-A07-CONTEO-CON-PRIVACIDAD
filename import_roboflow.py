#!/usr/bin/env python3
"""Import an already-labeled Roboflow YOLO Detection export into the curated dataset.

Matches image and label by complete stem, preserving `.rf.<hash>` suffixes.
Imported frames are marked as existing annotations. Their exact original timestamps
are unknown, so timestamp_seconds is 0 and the source should be a short clip assigned
to training, not validation/test.
"""
from __future__ import annotations
import argparse
import csv
import re
import shutil
from pathlib import Path
import cv2

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
FIELDS = ["image_filename", "source_video", "source_id", "frame_index", "timestamp_seconds", "capture_reason", "fps_source", "width", "height"]


def slug(s):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", Path(s).stem).strip("_") or "baseline"


def main():
    p = argparse.ArgumentParser(description="Importa imágenes y labels YOLO ya anotados desde Roboflow.")
    p.add_argument("--images", required=True, help="Carpeta de imágenes exportadas por Roboflow")
    p.add_argument("--labels", required=True, help="Carpeta de labels exportados por Roboflow")
    p.add_argument("--output-images", default="data/curated/images")
    p.add_argument("--output-labels", default="data/curated/labels")
    p.add_argument("--manifest", default="data/curated/frames_manifest.csv")
    p.add_argument("--source-video", required=True, help="Nombre lógico del video corto original, por ejemplo baseline_4m50.mp4")
    p.add_argument("--source-id", default="baseline_4m50")
    args = p.parse_args()

    images_root, labels_root = Path(args.images), Path(args.labels)
    image_files = sorted(x for x in images_root.rglob("*") if x.suffix.lower() in IMAGE_EXTENSIONS)
    label_map = {}
    duplicates = []
    for label in labels_root.rglob("*.txt"):
        if label.stem in label_map:
            duplicates.append(label.stem)
        label_map[label.stem] = label
    if not image_files:
        raise SystemExit(f"No se encontraron imágenes en {images_root}")
    if duplicates:
        raise SystemExit(f"Hay labels con nombres base duplicados: {duplicates[:10]}")

    out_images, out_labels = Path(args.output_images), Path(args.output_labels)
    out_images.mkdir(parents=True, exist_ok=True); out_labels.mkdir(parents=True, exist_ok=True)
    manifest = Path(args.manifest)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    if manifest.exists():
        with manifest.open("r", newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    existing = {r.get("image_filename") for r in rows}
    source_id = slug(args.source_id)
    imported = 0
    missing = []
    for index, img in enumerate(image_files):
        label = label_map.get(img.stem)
        if label is None:
            missing.append(img.name)
            continue
        if img.name in existing:
            print(f"[OMITIDO] Ya está en manifest: {img.name}")
            continue
        # Validate the label file is readable and YOLO Detection-like.
        for line_no, line in enumerate(label.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) != 5:
                raise SystemExit(f"Label inválido {label}, línea {line_no}: se esperan 5 columnas.")
            try:
                cls, xc, yc, bw, bh = map(float, parts)
            except ValueError:
                raise SystemExit(f"Valores no numéricos en {label}, línea {line_no}.")
            if cls != 0 or not all(0 <= v <= 1 for v in (xc, yc, bw, bh)) or bw <= 0 or bh <= 0:
                raise SystemExit(f"Etiqueta fuera de rango o clase distinta de 0 en {label}, línea {line_no}.")
        image = cv2.imread(str(img))
        if image is None:
            raise SystemExit(f"No se puede leer la imagen {img}")
        h, w = image.shape[:2]
        dest_img = out_images / img.name
        dest_label = out_labels / f"{img.stem}.txt"
        if dest_img.exists() or dest_label.exists():
            raise SystemExit(f"Conflicto de nombre en destino para {img.name}; no se sobrescribe.")
        shutil.copy2(img, dest_img)
        shutil.copy2(label, dest_label)
        rows.append({
            "image_filename": img.name,
            "source_video": args.source_video,
            "source_id": source_id,
            "frame_index": index,
            "timestamp_seconds": "0.000",
            "capture_reason": "existing_roboflow_annotation_timestamp_unknown",
            "fps_source": "unknown",
            "width": w,
            "height": h,
        })
        imported += 1
    with manifest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader(); writer.writerows(rows)
    print("\n===== IMPORTACIÓN ROBOFLOW =====")
    print(f"Imágenes encontradas: {len(image_files)}")
    print(f"Importadas con label: {imported}")
    print(f"Sin label coincidente: {len(missing)}")
    if missing:
        print("Primeras sin label:", ", ".join(missing[:10]))
    print("Nota: timestamp_seconds=0 porque no se conoce el timestamp original. Usa este clip solo como material de TRAIN.")
    print(f"Manifest: {manifest}")

if __name__ == "__main__":
    main()
