# UCN — División reproducible del dataset v1

Esta división fue construida a partir de los `frames_manifest.csv` y `annotation_status.csv` entregados el 8 de diciembre de 2026.

## Control de calidad de entrada

- 506 imágenes en ambos manifiestos, emparejadas 1:1.
- 360 estados `reviewed`.
- 146 estados `reviewed_empty`.
- No hay estados pendientes ni nombres duplicados.
- Todas las capturas `manual_key` se asignan a `train`.

## Criterio de asignación

### `video4min.mkv` (`video_4min`)

Todo a `train` (36 imágenes). Esta grabación ya se utilizó durante la selección previa de configuraciones del detector, por lo que no se considera test independiente.

### `video11am.mkv` (`video_11am`)

- Train: minutos 10–30 y 40–60.
- Validation: minutos 0–10 y 30–40.
- Las capturas manuales de oclusiones (43 imágenes, en 16.6–24.8 y 45.1–58.5 minutos) quedan en train junto con los fotogramas periódicos de sus mismos bloques de 10 minutos.

### `video12pm.mkv` (`video_12pm`)

- Train: minutos 0–10 y 50–70.
- Validation: minutos 10–20.
- Test: minutos 20–50 y 70–90.
- Las 67 capturas manuales adicionales están entre 51.4 y 64.0 minutos. Todas quedan en train; también queda en train el muestreo periódico de los bloques 50–70 minutos para evitar contaminación temporal.

### Purga temporal

Se excluyen de todos los conjuntos las imágenes dentro de ±30 segundos de cada frontera entre conjuntos. Son 21 imágenes: 9 de `video_11am` y 12 de `video_12pm`.

## Resultado exacto

- Train: 317
- Validation: 73
- Test: 95
- Excluidas por purga temporal: 21
- Total: 506

Distribución por fuente:

| Fuente | Train | Validation | Test | Purge |
|---|---:|---:|---:|---:|
| video_4min | 36 | 0 | 0 | 0 |
| video_11am | 158 | 56 | 0 | 9 |
| video_12pm | 123 | 17 | 95 | 12 |
| Total | 317 | 73 | 95 | 21 |

## Interpretación y limitaciones

1. El test se reserva exclusivamente del video del mediodía (12pm), en dos ventanas temporales no usadas para entrenamiento ni validación. Es una prueba temporalmente separada dentro de una misma grabación, no una validación en un día distinto.
2. `video4min` se usa solo para train porque participó en la selección previa de configuración.
3. Las capturas manuales (`manual_key`) son ejemplos difíciles seleccionados deliberadamente y se mantienen en train.
4. La división tiene 95 imágenes de test y 73 de validation. Es suficiente para una primera iteración, pero las métricas tendrán incertidumbre por el tamaño de muestra. Se recomienda reportar resultados desglosados por fuente/condición y no interpretar una diferencia pequeña como concluyente.
5. Esta división mide detección de personas. La evaluación final del conteo requiere además un video continuo reservado y Ground Truth manual de eventos IN/OUT.
6. Los archivos `frames_manifest.csv` mostraban dos rutas locales anteriores para `video_12pm`, pero ambos grupos tenían el mismo `source_id`, nombres coherentes, timestamps no duplicados y una secuencia continua de fotogramas. En el manifiesto final se normaliza la fuente a `video12pm.mkv`.

## Aplicar la división en tu PC

Descomprime este ZIP en la raíz del proyecto del toolkit y copia `split_manifest.csv` junto a `apply_split.py`. Mantén los originales en las carpetas habituales.

Instala pandas si aún no está disponible:

```bash
pip install pandas
```

Ejecuta (ajusta rutas a las carpetas reales):

```bash
python apply_split.py --images data/curated/images --labels data/curated/labels --output data/yolo_dataset
```

El script hace una comprobación previa de todas las parejas imagen/label antes de copiar. No mueve ni borra los originales. Si no encuentra una imagen, una etiqueta, o encuentra nombres ambiguos, se detiene antes de copiar.

Para forzar una reconstrucción de una salida que ya existe:

```bash
python apply_split.py --images data/curated/images --labels data/curated/labels --output data/yolo_dataset --force
```

Luego verifica `data/yolo_dataset/data.yaml`. Las carpetas `images/train`, `images/val`, `images/test` y las equivalentes de `labels` contendrán el dataset final.
