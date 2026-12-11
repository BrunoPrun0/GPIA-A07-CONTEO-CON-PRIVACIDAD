#!/usr/bin/env python3
"""Validate image/YOLO-label pairs, geometry, and optional human review status."""
from __future__ import annotations
import argparse
import csv
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def inspect_label(path: Path):
    counts = {}
    issues = []
    if not path.exists():
        return counts, ["missing_label"]
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 5:
            issues.append(f"line_{line_no}:expected_5_columns")
            continue
        try:
            cls_float = float(parts[0])
            cls = int(cls_float)
            xc, yc, bw, bh = map(float, parts[1:])
        except ValueError:
            issues.append(f"line_{line_no}:non_numeric")
            continue
        if cls_float != cls:
            issues.append(f"line_{line_no}:class_not_integer")
        if cls < 0:
            issues.append(f"line_{line_no}:negative_class")
        if not all(0.0 <= v <= 1.0 for v in (xc, yc, bw, bh)):
            issues.append(f"line_{line_no}:coordinates_outside_0_1")
        if bw <= 0 or bh <= 0:
            issues.append(f"line_{line_no}:non_positive_size")
        if xc - bw / 2 < -1e-6 or yc - bh / 2 < -1e-6 or xc + bw / 2 > 1.000001 or yc + bh / 2 > 1.000001:
            issues.append(f"line_{line_no}:box_exceeds_image")
        counts[cls] = counts.get(cls, 0) + 1
    return counts, issues


def main():
    p = argparse.ArgumentParser(description="Audita pares de imágenes y etiquetas YOLO.")
    p.add_argument("--images", default="data/curated/images")
    p.add_argument("--labels", default="data/curated/labels")
    p.add_argument("--class-id", type=int, default=0)
    p.add_argument("--status", default=None, help="CSV de annotation_status; default <labels parent>/annotation_status.csv")
    p.add_argument("--require-reviewed", action="store_true", help="Falla si alguna imagen no está marcada reviewed/reviewed_empty.")
    args = p.parse_args()
    images_dir, labels_dir = Path(args.images), Path(args.labels)
    images = sorted(x for x in images_dir.rglob("*") if x.suffix.lower() in IMAGE_EXTENSIONS)
    if not images:
        raise SystemExit(f"No se encontraron imágenes en {images_dir}")
    total_instances = empty = missing = malformed = other_class = 0
    for image in images:
        rel = image.relative_to(images_dir).with_suffix(".txt")
        label = labels_dir / rel
        counts, issues = inspect_label(label)
        if "missing_label" in issues:
            missing += 1
        if issues:
            malformed += len([x for x in issues if x != "missing_label"])
            print(f"[ERROR] {image.name}: {', '.join(issues)}")
        if label.exists() and not label.read_text(encoding="utf-8-sig").strip():
            empty += 1
        total_instances += counts.get(args.class_id, 0)
        other_class += sum(v for k, v in counts.items() if k != args.class_id)
    label_files = list(labels_dir.rglob("*.txt")) if labels_dir.exists() else []
    paired_stems = {p.relative_to(labels_dir).with_suffix("").as_posix() for p in label_files}
    image_stems = {p.relative_to(images_dir).with_suffix("").as_posix() for p in images}
    orphan_labels = sorted(paired_stems - image_stems)

    status_path = Path(args.status) if args.status else labels_dir.parent / "annotation_status.csv"
    review_counts = {"preannotated": 0, "reviewed": 0, "reviewed_empty": 0, "missing_status": 0, "other": 0}
    unreviewed = []
    if status_path.exists():
        with status_path.open("r", newline="", encoding="utf-8-sig") as f:
            statuses = {row.get("image_filename", ""): row.get("status", "") for row in csv.DictReader(f)}
        for image in images:
            value = statuses.get(image.name, "")
            if value in review_counts:
                review_counts[value] += 1
            else:
                review_counts["other"] += 1
            if value not in ("reviewed", "reviewed_empty"):
                unreviewed.append((image.name, value or "missing"))
    else:
        review_counts["missing_status"] = len(images)
        if args.require_reviewed:
            unreviewed = [(image.name, "no_status_manifest") for image in images]

    print("\n===== DATASET AUDIT =====")
    print(f"Imágenes: {len(images)}")
    print(f"Labels existentes: {len(label_files)}")
    print(f"Imágenes sin label: {missing}")
    print(f"Labels vacíos (sin personas): {empty}")
    print(f"Instancias clase {args.class_id}: {total_instances}")
    print(f"Instancias de otras clases: {other_class}")
    print(f"Problemas de formato/coordenadas: {malformed}")
    print(f"Labels sin imagen correspondiente: {len(orphan_labels)}")
    if status_path.exists():
        print(f"Estados de anotación: {review_counts}")
        print(f"Imágenes sin revisión humana: {len(unreviewed)}")
        if unreviewed[:10]:
            print("Primeras pendientes:", unreviewed[:10])
    elif args.require_reviewed:
        print("No existe manifest de revisión:", status_path)
    ok = missing == 0 and malformed == 0 and not orphan_labels and other_class == 0
    if args.require_reviewed:
        ok = ok and not unreviewed
    print("RESULTADO:", "OK" if ok else "REVISAR DATASET")
    raise SystemExit(0 if ok else 2)

if __name__ == "__main__":
    main()
