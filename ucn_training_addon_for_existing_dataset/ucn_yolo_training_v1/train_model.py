from __future__ import annotations

import argparse
from pathlib import Path
import sys

from training_utils import audit_dataset, resolve_dataset_yaml


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description='Fine-tuning reproducible de YOLO11s para detección de personas UCN.')
    p.add_argument('--data', default='data/yolo_dataset/data.yaml', help='Ruta al data.yaml del dataset dividido.')
    p.add_argument('--model', default='yolo11s.pt', help='Pesos iniciales; por defecto YOLO11s COCO.')
    p.add_argument('--epochs', type=int, default=100)
    p.add_argument('--imgsz', type=int, default=960)
    p.add_argument('--batch', type=int, default=4, help='CPU: comenzar con 4; reducir a 2 si falta RAM.')
    p.add_argument('--workers', type=int, default=0, help='En Windows se recomienda 0 para evitar problemas de multiprocessing.')
    p.add_argument('--device', default='cpu', help='Por defecto CPU, ya que el entorno actual no detectó CUDA/ROCm.')
    p.add_argument('--patience', type=int, default=20)
    p.add_argument('--name', default='yolo11s_custom_v1')
    p.add_argument('--project', default='runs/ucn')
    p.add_argument('--resume', default=None, help='Ruta a last.pt para reanudar una ejecución interrumpida.')
    p.add_argument('--threads', type=int, default=0, help='0 deja que PyTorch seleccione los hilos.')
    return p.parse_args()


def main() -> int:
    args = parse_args()
    try:
        import torch
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit('Faltan dependencias. Ejecuta: pip install -r requirements-training.txt') from exc

    data_yaml, _ = resolve_dataset_yaml(args.data)
    audit_dataset(data_yaml, require_test=True)

    print('\n=== ENTORNO ===')
    print(f'PyTorch: {torch.__version__}')
    print(f'CUDA disponible: {torch.cuda.is_available()}')
    print(f'HIP/ROCm: {getattr(torch.version, "hip", None)}')
    print(f'Dispositivo solicitado: {args.device}')
    if args.device != 'cpu' and not torch.cuda.is_available():
        raise SystemExit('El dispositivo solicitado requiere CUDA/ROCm, pero PyTorch no lo detecta. Usa --device cpu.')
    if args.threads > 0:
        torch.set_num_threads(args.threads)
        print(f'Hilos PyTorch: {args.threads}')

    weights = args.resume if args.resume else args.model
    if args.resume and not Path(args.resume).is_file():
        raise SystemExit(f'No existe checkpoint para reanudar: {args.resume}')
    if not args.resume and not Path(args.model).exists():
        print(f'Ultralytics descargará los pesos {args.model} si no están disponibles localmente.')

    model = YOLO(weights)
    train_args = dict(
        data=str(data_yaml),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        device=args.device,
        patience=args.patience,
        pretrained=True,
        optimizer='auto',
        seed=42,
        deterministic=True,
        amp=False if args.device == 'cpu' else True,
        cache=False,
        val=True,
        plots=True,
        save=True,
        save_period=10,
        close_mosaic=10,
        project=args.project,
        name=args.name,
        exist_ok=False,
        verbose=True,
    )
    if args.resume:
        train_args['resume'] = True
    else:
        # Conservative, reproducible augmentation for a fixed oblique camera.
        train_args.update(
            degrees=2.0,
            translate=0.05,
            scale=0.30,
            shear=0.0,
            perspective=0.0001,
            fliplr=0.5,
            flipud=0.0,
            hsv_h=0.015,
            hsv_s=0.40,
            hsv_v=0.25,
            mosaic=0.5,
            mixup=0.0,
        )

    print('\n=== INICIO DEL ENTRENAMIENTO ===')
    print(f'Pesos iniciales: {weights}')
    print(f'Dataset: {data_yaml}')
    print(f'Configuración: epochs={args.epochs}, imgsz={args.imgsz}, batch={args.batch}, patience={args.patience}')
    results = model.train(**train_args)

    trainer = getattr(model, 'trainer', None)
    save_dir = Path(getattr(trainer, 'save_dir', args.project))
    best = save_dir / 'weights' / 'best.pt'
    last = save_dir / 'weights' / 'last.pt'
    print('\n=== ENTRENAMIENTO FINALIZADO ===')
    print(f'Resultados: {save_dir.resolve()}')
    print(f'Mejor modelo: {best.resolve()} | existe={best.exists()}')
    print(f'Último checkpoint: {last.resolve()} | existe={last.exists()}')
    print('Conserva best.pt y los plots/results.csv para la comparación posterior.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
