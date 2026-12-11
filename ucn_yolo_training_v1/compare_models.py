from __future__ import annotations

import argparse
import csv
from pathlib import Path

from training_utils import audit_dataset, resolve_dataset_yaml


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description='Compara YOLO11s original vs custom sobre el mismo split.')
    p.add_argument('--data', default='data/yolo_dataset/data.yaml')
    p.add_argument('--baseline', default='yolo11s.pt')
    p.add_argument('--custom', default='runs/ucn/yolo11s_custom_v1/weights/best.pt')
    p.add_argument('--split', choices=['val', 'test'], default='val', help='Usa val para comparar primero. Reserva test para una evaluación final.')
    p.add_argument('--imgsz', type=int, default=960)
    p.add_argument('--batch', type=int, default=4)
    p.add_argument('--workers', type=int, default=0)
    p.add_argument('--device', default='cpu')
    p.add_argument('--project', default='runs/ucn_comparison')
    p.add_argument('--name', default=None)
    return p.parse_args()


def extract_metrics(model_name: str, weights: str, split: str, metrics) -> dict:
    box = metrics.box
    speed = getattr(metrics, 'speed', {}) or {}
    total_ms = sum(float(speed.get(k, 0.0)) for k in ('preprocess', 'inference', 'postprocess'))
    return {
        'model': model_name,
        'weights': str(Path(weights)),
        'split': split,
        'precision': float(getattr(box, 'mp', 0.0)),
        'recall': float(getattr(box, 'mr', 0.0)),
        'map50': float(getattr(box, 'map50', 0.0)),
        'map50_95': float(getattr(box, 'map', 0.0)),
        'preprocess_ms_per_image': float(speed.get('preprocess', 0.0)),
        'inference_ms_per_image': float(speed.get('inference', 0.0)),
        'postprocess_ms_per_image': float(speed.get('postprocess', 0.0)),
        'estimated_pipeline_fps': (1000.0 / total_ms) if total_ms > 0 else None,
    }


def main() -> int:
    args = parse_args()
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit('Falta Ultralytics. Ejecuta: pip install -r requirements-training.txt') from exc

    # Ultralytics can download standard model names (e.g. yolo11s.pt) on first use.
    # A custom checkpoint, however, must exist at the supplied path.
    standard_baseline = Path(args.baseline).name in {'yolo11s.pt', 'yolo11n.pt', 'yolo11m.pt', 'yolo11l.pt', 'yolo11x.pt'}
    if not Path(args.baseline).is_file() and not standard_baseline:
        raise SystemExit(f'No se encuentra el modelo base: {args.baseline}')
    if not Path(args.custom).is_file():
        raise SystemExit(f'No se encuentra el checkpoint personalizado: {args.custom}')

    data_yaml, _ = resolve_dataset_yaml(args.data)
    audit_dataset(data_yaml, require_test=True)
    split_dir = Path(data_yaml).parent / 'images' / args.split
    image_count = len([p for p in split_dir.rglob('*') if p.is_file() and p.suffix.lower() in {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}])
    print(f'\nEvaluando {image_count} imágenes del conjunto {args.split}.')
    if args.split == 'test':
        print('ADVERTENCIA: test debe usarse para evaluación final. No ajustes hiperparámetros a partir de estos resultados.')

    rows = []
    for model_name, weights in [('baseline_yolo11s', args.baseline), ('custom_yolo11s', args.custom)]:
        print(f'\n=== VALIDACIÓN: {model_name} ===')
        model = YOLO(weights)
        metrics = model.val(
            data=str(data_yaml),
            split=args.split,
            imgsz=args.imgsz,
            batch=args.batch,
            workers=args.workers,
            device=args.device,
            plots=True,
            verbose=True,
            project=args.project,
            name=f'{args.split}_{model_name}',
            exist_ok=True,
        )
        row = extract_metrics(model_name, weights, args.split, metrics)
        row['images'] = image_count
        rows.append(row)
        print(
            f"Precision={row['precision']:.4f} | Recall={row['recall']:.4f} | "
            f"mAP50={row['map50']:.4f} | mAP50-95={row['map50_95']:.4f}"
        )

    output_dir = Path(args.project)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_csv = output_dir / f'comparison_{args.split}.csv'
    with output_csv.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f'\nComparación guardada en: {output_csv.resolve()}')
    print('Revisa también las carpetas de cada modelo para consultar PR curves, confusion matrix y ejemplos.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
