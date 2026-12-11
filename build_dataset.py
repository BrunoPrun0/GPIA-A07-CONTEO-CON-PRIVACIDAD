#!/usr/bin/env python3
"""Create an Ultralytics dataset split using source-video/time blocks.

Recommended for three source recordings:
  - short 4:50 clip -> train
  - one 1h recording -> train/validation by 5-minute contiguous blocks
  - other 1h recording -> untouched test set (pass its filename to --test-video)

Frames near validation block boundaries can be purged to reduce near-duplicate leakage.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def read_manifest(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"No existe manifest: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    required = {"image_filename", "source_video", "timestamp_seconds"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"El manifest debe incluir columnas: {sorted(required)}")
    return rows


def stable_int(text: str) -> int:
    return int(hashlib.sha1(text.encode("utf-8")).hexdigest()[:8], 16)


def main():
    p = argparse.ArgumentParser(description="Construye train/val/test separados por video y bloques temporales.")
    p.add_argument("--images", default="data/curated/images")
    p.add_argument("--labels", default="data/curated/labels")
    p.add_argument("--manifest", default="data/curated/frames_manifest.csv")
    p.add_argument("--output", default="data/yolo_dataset")
    p.add_argument("--test-video", required=True, help="Nombre del video que se reserva COMPLETO para test (por ejemplo hora_12.mp4)")
    p.add_argument("--val-ratio", type=float, default=0.20)
    p.add_argument("--block-seconds", type=float, default=300.0)
    p.add_argument("--purge-seconds", type=float, default=20.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--overwrite", action="store_true", help="Permite borrar y reconstruir el directorio de salida existente.")
    p.add_argument("--status", default="data/curated/annotation_status.csv", help="Manifest de revisión humana.")
    p.add_argument("--allow-unreviewed", action="store_true", help="Permite explícitamente incluir preanotaciones sin revisar (no recomendado).")
    args = p.parse_args()
    if not 0.05 <= args.val_ratio <= 0.4:
        raise SystemExit("--val-ratio debe estar entre 0.05 y 0.40")
    if args.block_seconds <= 0 or args.purge_seconds < 0:
        raise SystemExit("block-seconds debe ser >0 y purge-seconds >=0")

    images_dir, labels_dir = Path(args.images), Path(args.labels)
    out = Path(args.output)
    rows = read_manifest(Path(args.manifest))
    by_source = defaultdict(list)
    for row in rows:
        by_source[row["source_video"]].append(row)

    test_matches = [src for src in by_source if src == args.test_video or Path(src).name == Path(args.test_video).name or Path(src).stem == Path(args.test_video).stem]
    if len(test_matches) != 1:
        raise SystemExit(f"--test-video debe identificar exactamente un video del manifest. Coincidencias: {test_matches}. Fuentes: {list(by_source)}")
    test_source = test_matches[0]

    # Prevent model-generated pseudo-labels from silently entering training.
    status_path = Path(args.status)
    if status_path.exists() and not args.allow_unreviewed:
        with status_path.open("r", newline="", encoding="utf-8-sig") as f:
            status_rows = {r.get("image_filename", ""): r.get("status", "") for r in csv.DictReader(f)}
        pending = [r["image_filename"] for group in by_source.values() for r in group
                   if status_rows.get(Path(r["image_filename"]).name) not in ("reviewed", "reviewed_empty")]
        if pending:
            raise SystemExit(
                f"Hay {len(pending)} imágenes sin revisión humana. No se construirá el dataset. "
                f"Ejecuta annotate_yolo.py y confirma cada imagen. Primeras pendientes: {pending[:8]}"
            )
    elif not status_path.exists():
        print(f"ADVERTENCIA: no existe {status_path}; no se puede verificar revisión humana.")

    # Assign entire test recording to test. For other recordings, short clips go to train;
    # longer recordings are split by contiguous 5-minute blocks, never by random frames.
    assignments = {}
    discarded = []
    for source, source_rows in by_source.items():
        source_rows = sorted(source_rows, key=lambda r: float(r["timestamp_seconds"]))
        if source == test_source:
            for row in source_rows:
                # Keep systematic samples as the representative test set.
                # Extra manual captures remain in a separate challenge set, never mixed into the headline test metrics.
                reason = str(row.get("capture_reason", "periodic")).lower()
                assignments[row["image_filename"]] = "challenge" if "manual" in reason else "test"
            continue
        max_time = max(float(r["timestamp_seconds"]) for r in source_rows)
        if max_time < args.block_seconds * 2:
            for row in source_rows:
                assignments[row["image_filename"]] = "train"
            continue
        blocks = sorted({int(float(r["timestamp_seconds"]) // args.block_seconds) for r in source_rows})
        # Deterministic selection of contiguous validation blocks, respecting approximately val_ratio.
        val_blocks = set()
        for block in blocks:
            score = stable_int(f"{source}|{block}|{args.seed}") / 0xFFFFFFFF
            if score < args.val_ratio:
                val_blocks.add(block)
        if not val_blocks and len(blocks) >= 4:
            val_blocks.add(blocks[len(blocks) // 2])
        if len(val_blocks) == len(blocks) and len(blocks) > 1:
            val_blocks.remove(blocks[0])
        for row in source_rows:
            ts = float(row["timestamp_seconds"])
            block = int(ts // args.block_seconds)
            if block in val_blocks:
                # Drop frames near validation segment boundaries to reduce near-duplicate leakage.
                offset = ts - block * args.block_seconds
                if args.purge_seconds and (offset < args.purge_seconds or args.block_seconds - offset < args.purge_seconds):
                    discarded.append(row["image_filename"])
                    continue
                split = "val"
            else:
                split = "train"
            assignments[row["image_filename"]] = split

    missing = []
    output_counts = Counter()
    instance_counts = Counter()
    split_sources = defaultdict(Counter)
    manifest_index = {row["image_filename"]: row for row in rows}

    # Never destroy a prior dataset without explicit confirmation.
    if out.exists() and any(out.iterdir()):
        if not args.overwrite:
            raise SystemExit(f"El directorio de salida ya contiene archivos: {out}. Usa --overwrite para reconstruirlo.")
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "val", "test", "challenge"):
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)

    for image_name, split in assignments.items():
        image_path = images_dir / image_name
        label_path = labels_dir / Path(image_name).with_suffix(".txt")
        if not image_path.exists() or not label_path.exists():
            missing.append((image_name, str(image_path.exists()), str(label_path.exists())))
            continue
        shutil.copy2(image_path, out / "images" / split / image_path.name)
        shutil.copy2(label_path, out / "labels" / split / label_path.name)
        output_counts[split] += 1
        src = manifest_index[image_name]["source_video"]
        split_sources[split][Path(src).name] += 1
        lines = [line for line in label_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        instance_counts[split] += len(lines)

    if missing:
        raise SystemExit(f"Faltan imágenes/labels en {len(missing)} casos. Primeros: {missing[:5]}")

    yaml_text = (
        f"path: {out.resolve().as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: person\n"
    )
    (out / "data.yaml").write_text(yaml_text, encoding="utf-8")
    with (out / "split_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["image_filename", "source_video", "timestamp_seconds", "split"])
        writer.writeheader()
        for image_name, split in sorted(assignments.items()):
            if image_name in manifest_index and (out / "images" / split / image_name).exists():
                r = manifest_index[image_name]
                writer.writerow({"image_filename": image_name, "source_video": r["source_video"], "timestamp_seconds": r["timestamp_seconds"], "split": split})
    with (out / "split_summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["split", "images", "person_instances", "source_videos"])
        for split in ("train", "val", "test", "challenge"):
            writer.writerow([split, output_counts[split], instance_counts[split], "; ".join(f"{k}: {v}" for k, v in split_sources[split].items())])
    print("\n===== DATASET SPLIT =====")
    print(f"Video reservado para TEST: {Path(test_source).name}")
    print(f"Bloques temporales: {args.block_seconds:g}s | validation target: {args.val_ratio:.0%} | purge: {args.purge_seconds:g}s")
    for split in ("train", "val", "test", "challenge"):
        print(f"{split:9s}: {output_counts[split]:4d} imágenes | {instance_counts[split]:5d} personas | fuentes: {dict(split_sources[split])}")
    print(f"Capturas manuales del video de test separadas en challenge: {output_counts['challenge']}")
    print(f"Descartadas en bordes de bloques: {len(discarded)}")
    print(f"Dataset creado: {out.resolve()}\ndata.yaml: {out / 'data.yaml'}")
    if output_counts["val"] == 0:
        print("ADVERTENCIA: validation quedó vacío. Aumenta datos o revisa val-ratio/block-seconds.")
    if output_counts["test"] == 0:
        raise SystemExit("ERROR: test quedó vacío; revisa --test-video.")

if __name__ == "__main__":
    main()
