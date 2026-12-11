# UCN — Entrenamiento y comparación YOLO11s custom v1

Este paquete entrena un primer detector personalizado de personas a partir del dataset ya dividido en `train`, `val` y `test`.

- Modelo inicial: `yolo11s.pt` (pesos preentrenados COCO).
- Clase única: `person`, ID 0.
- Resolución: 960.
- Dispositivo predeterminado: CPU (adecuado para el entorno reportado actualmente; PyTorch no detecta CUDA/ROCm).
- Entrenamiento: hasta 100 epochs, early stopping con patience 20.
- Validation se usa durante el entrenamiento; test no se utiliza para seleccionar epochs.

## 1. Ubicación de archivos

Descomprime este paquete en la raíz de tu proyecto, de modo que exista:

```text
proyecto/
  data/yolo_dataset/data.yaml
  data/yolo_dataset/images/train/
  data/yolo_dataset/images/val/
  data/yolo_dataset/images/test/
  data/yolo_dataset/labels/train/
  data/yolo_dataset/labels/val/
  data/yolo_dataset/labels/test/
  ucn_yolo_training_v1/
    train_model.py
    compare_models.py
    training_utils.py
```

Los scripts generan `data_resolved.yaml` con una ruta absoluta para evitar errores de rutas relativas en Windows.

## 2. Instalar dependencias

Activa tu entorno virtual y ejecuta:

```bash
pip install -r ucn_yolo_training_v1/requirements-training.txt
```

Si ya tienes Ultralytics instalado y funcional, puedes instalar únicamente `PyYAML` si hace falta.

## 3. Comprobación y entrenamiento

Primero ejecuta:

```bash
python ucn_yolo_training_v1/train_model.py --data data/yolo_dataset/data.yaml
```

Parámetros predeterminados:

- `epochs=100`
- `imgsz=960`
- `batch=4`
- `workers=0` (recomendado en Windows)
- `device=cpu`
- `patience=20`
- `seed=42`, `deterministic=True`
- `amp=False` en CPU
- `close_mosaic=10`

Si aparece un error de memoria, prueba `--batch 2`. Si el entrenamiento por CPU tarda demasiado, puedes detenerlo con Ctrl+C; Ultralytics guarda `last.pt` en el directorio de ejecución. Para reanudar:

```bash
python ucn_yolo_training_v1/train_model.py --data data/yolo_dataset/data.yaml --resume runs/ucn/yolo11s_custom_v1/weights/last.pt
```

La ruta exacta puede variar si cambias `--project` o `--name`.

El mejor peso se guarda en:

```text
runs/ucn/yolo11s_custom_v1/weights/best.pt
```

También se generan `last.pt`, `results.csv`, curvas, matriz de confusión y otros gráficos de entrenamiento.

## 4. Comparación justa: baseline vs custom

Primero compara en validation:

```bash
python ucn_yolo_training_v1/compare_models.py --data data/yolo_dataset/data.yaml --baseline yolo11s.pt --custom runs/ucn/yolo11s_custom_v1/weights/best.pt --split val
```

Se genera `runs/ucn_comparison/comparison_val.csv` y gráficos individuales para ambos modelos.

**No uses el conjunto test para escoger hiperparámetros o epochs.** Cuando hayas congelado el candidato custom, realiza una sola evaluación final comparativa:

```bash
python ucn_yolo_training_v1/compare_models.py --data data/yolo_dataset/data.yaml --baseline yolo11s.pt --custom runs/ucn/yolo11s_custom_v1/weights/best.pt --split test
```

Esto genera `comparison_test.csv`. Interpreta precision/recall junto con mAP50 y mAP50-95; mAP no equivale al error de conteo.

## 5. Interpretación importante

- El training/validation/test de este paquete evalúa detección en imágenes etiquetadas.
- No mide directamente entradas/salidas ni MAPE de conteo.
- Después de seleccionar el detector, se debe ejecutar el pipeline completo YOLO + ByteTrack + LineZone sobre un segmento continuo reservado y comparar cruces IN/OUT con un Ground Truth manual.
- El test actual procede de bloques reservados de la misma grabación de mediodía; es una separación temporal, no una validación en otra fecha/cámara.
- Mantén una copia inmutable del dataset y de los manifiestos usados para esta versión.

## 6. Nota sobre AMD

El script usa CPU por defecto porque en tu entorno actual `torch.cuda.is_available()` devolvió `False`. PyTorch ROCm/HIP suele exponer su backend mediante la API `torch.cuda`; no se debe asumir que cualquier GPU AMD en Windows está soportada. No fuerces `device=0` sin una instalación compatible.

## 7. Reproducibilidad y licencia

Guarda junto a `best.pt` la versión de Ultralytics, Python, PyTorch, el `data.yaml`, el manifiesto de división y los argumentos de entrenamiento. Revisa la licencia de Ultralytics/AGPL y los derechos de uso de los pesos antes de distribuir el modelo o integrarlo en un producto institucional.
