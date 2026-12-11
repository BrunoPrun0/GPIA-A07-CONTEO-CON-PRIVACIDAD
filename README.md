# UCN Pedestrian Dataset Toolkit — preanotación + revisión humana

Herramientas locales para seleccionar fotogramas, generar preanotaciones con YOLO, corregirlas manualmente y construir un dataset reproducible.

## Flujo recomendado

1. Extraer fotogramas con `curate_frames.py`.
2. Generar cajas iniciales con un modelo grande (`yolo11x.pt` o `yolo11l.pt`) usando `preannotate_yolo.py`.
3. Revisar **todas** las imágenes con `annotate_yolo.py`: agregar personas omitidas, borrar falsos positivos y mover/redimensionar cajas incorrectas.
4. Auditar con `audit_dataset.py --require-reviewed`.
5. Construir train/val/test por fuente y bloques temporales con `build_dataset.py`.
6. Entrenar el modelo final (por ejemplo YOLO11s) en el proyecto de entrenamiento.

Las predicciones YOLO son propuestas, no Ground Truth. El constructor del dataset bloquea por defecto cualquier imagen que siga marcada como `preannotated` o pendiente de revisión.

## 1. Instalar

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

`preannotate_yolo.py` y el entrenamiento requieren Ultralytics. El resto usa OpenCV y NumPy.

## 2. Extraer fotogramas automáticamente y manualmente

Muestreo periódico, por ejemplo cada 20 segundos:

```bash
python curate_frames.py sample --video "C:\\videos\\video_11am.mp4" --every-seconds 20 --source-id video_11am
```

Revisión acelerada con capturas manuales adicionales usando `S`:

```bash
python curate_frames.py review --video "C:\\videos\\video_11am.mp4" --every-seconds 20 --playback 4 --source-id video_11am
```

Controles: `SPACE` pausa/reanuda, `S` guarda el frame actual, `N` siguiente y `B` anterior cuando está pausado, `Q` salir. El manifest registra video, índice de frame y timestamp.

Puedes limitar la revisión a un tramo:

```bash
python curate_frames.py review --video "C:\\videos\\video_11am.mp4" --start-seconds 900 --end-seconds 1500 --playback 6 --every-seconds 20 --source-id video_11am
```

El script lee la duración y FPS reales de cada archivo; no necesita que los nombres indiquen si una duración está expresada en minutos o en horas.

## 3. Generar preanotaciones YOLO

Recomendación inicial: usar YOLO11x como preanotador (modelo "teacher") y el futuro YOLO11s personalizado como modelo final de producción. `yolo11l.pt` es una alternativa intermedia si el tiempo de inferencia o la memoria son limitantes.

```bash
python preannotate_yolo.py --images data/curated/images --labels data/curated/labels --model yolo11x.pt --imgsz 960 --conf 0.10 --iou 0.70
```

Parámetros:

- `--model`: `yolo11x.pt`, `yolo11l.pt` u otros pesos compatibles.
- `--imgsz`: resolución de inferencia del preanotador.
- `--conf`: umbral para proponer cajas. 0.10 favorece recall; habrá más falsos positivos que eliminar.
- `--iou`: umbral NMS.
- `--device`: opcional; por ejemplo `cpu` o `0`. Por defecto Ultralytics selecciona automáticamente.
- `--overwrite`: vuelve a generar labels existentes. No usar después de revisión humana salvo que quieras reemplazarlos deliberadamente.

El programa genera archivos YOLO Detection de clase `0=person` y `annotation_status.csv`. Cada imagen queda marcada `preannotated`. Si una imagen no genera ninguna caja, también se crea un label vacío, pero sigue marcada como pendiente: debes comprobar visualmente que realmente no haya personas.

Las preanotaciones guardan el modelo, `imgsz`, `conf`, IoU y cantidad de cajas en `annotation_status.csv`.

## 4. Corregir las cajas (revisión humana obligatoria)

Si ya tienes imágenes revisadas y agregaste imágenes nuevas a las mismas carpetas, **no necesitas revisar otra vez las imágenes terminadas**. Primero ejecuta el preanotador sin `--overwrite`: omitirá los `.txt` existentes y conservará su estado. Después utiliza `--only-unreviewed` para abrir únicamente imágenes que no tengan estado `reviewed` o `reviewed_empty` con su label correspondiente.

```bash
python annotate_yolo.py --images data/curated/images --labels data/curated/labels --only-unreviewed
```

Para recorrer deliberadamente todas las imágenes, omite `--only-unreviewed`.

El anotador carga las cajas de YOLO existentes. La revisión humana consiste en inspeccionar cada imagen completa y corregirlas:

- Click izquierdo fuera de una caja + arrastrar: agregar una persona omitida.
- Click izquierdo dentro de una caja + arrastrar: mover esa caja.
- Click derecho sobre una caja: seleccionarla.
- Arrastrar una esquina de la caja seleccionada: redimensionarla.
- `D` o Delete: eliminar la caja seleccionada (por ejemplo, falso positivo).
- `U`: deshacer/eliminar la última caja.
- `C`: eliminar todas las cajas de la imagen.
- `S`: guardar cajas revisadas y avanzar.
- `E`: confirmar que no hay personas y avanzar (crea un label vacío revisado).
- `P`: imagen anterior.
- `Q`: salir.

La interfaz muestra `PREANOTADO - REVISAR` hasta que confirmes manualmente la imagen. Con `--only-unreviewed`, las imágenes ya marcadas `reviewed` o `reviewed_empty` se excluyen de la sesión. Al guardar con `S` o `E`, cambia a `REVISADO`. No basta con mirar solamente las cajas propuestas: comprueba también que no haya personas omitidas, especialmente personas parcialmente ocluidas, pequeñas o en los bordes.

## 5. Auditar antes de entrenar

```bash
python audit_dataset.py --images data/curated/images --labels data/curated/labels --require-reviewed
```

Comprueba pares imagen/label, clase 0, formato y coordenadas normalizadas. También falla si quedan imágenes sin confirmar como `reviewed` o `reviewed_empty`.

## 6. Importar exportaciones de Roboflow (opcional)

Si conservas una exportación YOLO de Roboflow puedes importarla con `import_roboflow.py`. Si perdiste esos labels, no necesitas recuperarlos: deja las imágenes en `data/curated/images`, vuelve a generar preanotaciones y revísalas manualmente. No hace falta renombrar los archivos ni importar Roboflow.

## 7. Construir train / validation / test

```bash
python build_dataset.py --images data/curated/images --labels data/curated/labels --manifest data/curated/frames_manifest.csv --output data/yolo_dataset --test-video "NOMBRE_VIDEO_TEST.mp4" --val-ratio 0.20 --block-seconds 300 --purge-seconds 20
```

Si existe `annotation_status.csv`, `build_dataset.py` exige que todas las imágenes estén `reviewed` o `reviewed_empty`. Solo se puede omitir explícitamente con `--allow-unreviewed`, lo cual no se recomienda para entrenamiento.

Separa por video y bloques temporales completos, no por imágenes aleatorias. Revisa `split_summary.csv` antes de entrenar.

## 8. Notas metodológicas importantes

- Un modelo más grande puede proponer cajas más útiles, pero no garantiza reconocer todas las personas en el ángulo específico de la cámara.
- Nunca uses preanotaciones sin revisar como Ground Truth final. Si una persona omitida por el preanotador no se agrega manualmente, enseñarás al modelo final a omitirla también.
- Revisa cada imagen incluso cuando YOLO no proponga ninguna caja.
- Mantén una muestra de escenas normales, escenas con muchas personas y escenas sin personas.
- No concentres todo el dataset en oclusiones: el modelo debe representar el flujo habitual y las condiciones variadas.
- Para los tres videos, elige una grabación completa y no inspeccionada para test. Usa otro video para train/validation por bloques. Si el video de test ya se usó para elegir parámetros o inspeccionar errores, no es un test final independiente.
- Usa solamente videos cuyo tratamiento esté autorizado. El toolkit es local y no envía archivos a servicios externos.


### Flujo incremental para nuevas imágenes

1. Copia las imágenes nuevas a `data/curated/images` y conserva las anteriores.
2. Ejecuta `preannotate_yolo.py` sobre la carpeta completa, **sin** `--overwrite`. Los labels existentes se omiten.
3. Ejecuta `annotate_yolo.py --only-unreviewed`. Solo aparecerán las nuevas imágenes preanotadas, las imágenes sin label y cualquier label existente que no esté marcado como revisado.
4. Ejecuta `audit_dataset.py --require-reviewed` para comprobar que todas estén revisadas.

No borres `annotation_status.csv`: es el registro que permite distinguir las imágenes revisadas de las pendientes. Si cambias los nombres de archivos, actualiza también los nombres del manifiesto y del CSV de estado.
