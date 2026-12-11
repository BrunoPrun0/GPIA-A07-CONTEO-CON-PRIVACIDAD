# Contexto de continuidad — Proyecto UCN de conteo peatonal

**Documento para transferir el contexto del proyecto a Claude u otro asistente técnico.**  
**Estado de referencia: 11 de diciembre de 2026.**  
**Equipo indicado en el Project Charter:** Diego Parga y Felipe Parga.  
**Proyecto:** Conteo de personas con privacidad: flujo peatonal UCN.

---

## 1. Instrucciones para quien continúe el proyecto

Actúa como ingeniero senior de Computer Vision y desarrollador Python/full-stack. Continúa desde el estado descrito aquí; no reinicies decisiones ni vuelvas a pedir trabajo ya realizado.

Reglas importantes:

1. **No inventes resultados, métricas, fechas, aprobaciones del cliente ni pruebas.** Diferencia siempre entre implementado, ejecutado, propuesto y pendiente.
2. No confundas métricas de detección (precision, recall, mAP), métricas de eventos (event precision/recall/F1) y métricas del conteo (MAE, WAPE, MAPE). Un F1 de eventos de 90,9 % no significa un MAPE de 9,1 %.
3. El conjunto de test debe permanecer reservado. No usarlo para escoger hiperparámetros, umbrales o épocas.
4. Las imágenes de vigilancia pueden contener personas identificables. No subir videos, fotogramas, etiquetas ni pesos derivados a GitHub u otros servicios externos sin autorización institucional explícita. El plan acordado es mantener el dataset en almacenamiento/servidor UCN y publicar en GitHub solo código y documentación no sensible.
5. La prioridad actual es **análisis de videos cargados por el usuario (offline / bajo demanda)**. No desarrollar el flujo de cámara en vivo como alcance vigente, salvo que el equipo cambie nuevamente la decisión.
6. Antes de modificar scripts o rutas existentes, inspecciona el repositorio/carpeta actual y los archivos de configuración. No asumas que el antiguo `pedestrian_counter_lab` sigue existiendo.

## 2. Problema original y evolución del alcance

El Project Charter, fechado el 29 de septiembre de 2026, definió el proyecto como un MVP para cuantificar entradas y salidas peatonales del campus Guayacán de la Universidad Católica del Norte (UCN), inicialmente enfocado en una cámara del acceso Portón Tegualda. El problema de negocio era la falta de un aforo peatonal confiable para apoyar la gestión de seguridad y eventuales evacuaciones. El Charter menciona un flujo diario de hasta aproximadamente 5.700 personas en períodos de alta demanda y una infraestructura institucional de alrededor de 120 cámaras.

El objetivo original era un dashboard de monitoreo en tiempo real alimentado por visión por computador, anonimizado y con un margen de error máximo del 5 %. La propuesta contemplaba conectarse al video en vivo de una cámara High B, con apoyo del Departamento de Informática y del Departamento de Servicio y Obras. El Charter también establecía que no se debían almacenar rostros ni identificadores personales.

**Cambio posterior de alcance:** el Departamento de Seguridad no respondió a las gestiones para avanzar con la integración institucional y el profesor solicitó reducir el alcance. Por ello, el producto vigente pasa a ser una **aplicación web que recibe un archivo de video local cargado por el usuario y lo procesa**. No hay stream en vivo ni integración activa con cámaras. La conexión futura al servidor UCN sigue siendo relevante para ejecutar el procesamiento, pero el input del sistema es un archivo de video, no un stream.

La plataforma web debe permitir:

- cargar un video desde el ordenador;
- inspeccionar un fotograma de referencia y configurar la línea virtual de cruce y el sentido IN/OUT;
- procesar el video con el detector, tracker y lógica de cruce;
- mostrar entradas, salidas, flujo neto/aforo estimado y evolución temporal;
- entregar un video anotado con cajas, IDs y trayectoria para videos cortos;
- para videos largos, priorizar progreso y métricas/gráficos incrementales, sin necesidad de generar un video completo anotado si el costo es alto.

La selección de modalidad debe basarse idealmente en tiempo estimado de procesamiento y tamaño/duración del archivo, no únicamente en una duración fija. El usuario no necesita reproducir video en vivo dentro del dashboard.

Una versión previa del diseño consideró múltiples cámaras configurables, RTSP/ONVIF, PostgreSQL histórico y operación de workers; esa arquitectura quedó superada por el cambio de alcance. Puede rescatarse código o ideas cuando sean útiles, pero no presentarla como funcionalidad comprometida.

## 3. Stakeholders y validación institucional

Según el Project Charter:

- **Cliente/patrocinador inicial:** Departamento de Servicio y Obras, UCN.
- **Profesor guía:** Juan Bekios.
- **Tutor/contraparte indicado en Charter:** Roberto Moreno.
- **Jefe de Seguridad mencionado como stakeholder:** Sergio Soto.
- **Equipo de proyecto:** Diego Parga y Felipe Parga.

No afirmar que el cliente aceptó formalmente el prototipo ni que validó resultados. La ausencia de respuesta del Departamento de Seguridad/contraparte fue parte del motivo para reducir el alcance. El profesor solicitó el downsizing. La validación externa y la autorización de despliegue institucional deben quedar como pendientes si no existe acta o evidencia posterior.

## 4. Videos disponibles

Los videos utilizados para el desarrollo/curación son:

| Archivo original | Identificador usado en manifiestos | Duración aproximada | Observaciones |
|---|---|---:|---|
| `video4min.mkv` | `video_4min` | 4 min 24 s | Se utilizó temprano para baseline/pruebas y material de entrenamiento. |
| `video11am.mkv` | `video_11am` | 1 hora | Material de curación; incluye momentos con oclusiones y flujo peatonal. |
| `video12pm.mkv` | `video_12pm` | 1 hora 30 min | Mayor contraste por iluminación de mediodía y mayor tránsito durante almuerzo. |

El equipo observó en el video de las 12:00 que el contraste de mediodía reduce algunos detalles de las siluetas y que hay mayor densidad peatonal. Se decidió incluir muestras de esas condiciones en train y reservar otros bloques temporales para validación/test.

No asumir que los videos pueden publicarse o transferirse fuera de la infraestructura UCN. El equipo indicó que no tenía autorización para subir las imágenes a GitHub y decidió transferir el dataset directamente al servidor UCN.

## 5. Detección: baseline experimental ya realizado

Antes del fine-tuning se construyó un laboratorio detector-only para comparar YOLO11n/YOLO11s y parámetros de inferencia. La primera evaluación utilizó 122 fotogramas y 583 instancias manualmente etiquetadas. Se ejecutaron 8 configuraciones de inferencia y se evaluaron 3 umbrales de confianza offline (24 filas de métricas).

Parámetros estudiados:

- modelos: YOLO11n y YOLO11s;
- `imgsz`: 640 y 960;
- NMS `iou`: 0.70 y 0.85;
- umbral `conf`: 0.10, 0.15 y 0.20.

Mejor configuración detector-only observada en ese benchmark:

| Modelo | imgsz | NMS IoU | conf | Precision | Recall | F1 | Mean IoU | FPS CPU aproximados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLO11s | 960 | 0.70 | 0.20 | 81,79 % | 86,28 % | 83,97 % | 0,878 | 9,29 |

Conteos de instancias para esa fila: TP=503, FP=112, FN=80. La alternativa de mayor recall, YOLO11s 960 / NMS 0.85 / conf 0.10, alcanzó recall≈90,57 %, pero precision≈52,17 % y F1≈66,21 %, con muchos más falsos positivos. Se eligió la configuración equilibrada como baseline inicial.

Estos FPS correspondían al PC de desarrollo con CPU; no deben extrapolarse al servidor UCN.

## 6. Tracking y conteo: experimento previo de un minuto

Se integró YOLO11s + Supervision ByteTrack + LineZone sobre un video de aproximadamente 60,7 segundos (1821 fotogramas a 30 FPS). La línea y sus coordenadas se configuraron para esa cámara. El tracker se evaluó con dos perfiles:

| Parámetro | Balanced | Sensitive |
|---|---:|---:|
| YOLO | `yolo11s.pt` | `yolo11s.pt` |
| `imgsz` | 960 | 960 |
| NMS IoU | 0.70 | 0.70 |
| Confianza mínima pasada al tracker | 0.10 | 0.10 |
| `track_activation_threshold` | 0.20 | 0.15 |
| `lost_track_buffer` | 45 | 45 |
| `minimum_matching_threshold` | 0.80 | 0.80 |

Resultados del perfil **balanced**:

- Ground truth: 16 eventos.
- TP=15, FP=2, FN=1.
- Event precision=88,24 %.
- Event recall=93,75 %.
- Event F1=90,91 %.
- Eventos de oclusión marcados manualmente: 5; recuperados: 4; recall de oclusiones=80 %.
- Ground truth: 1 IN y 15 OUT; predicción: 3 IN y 14 OUT.
- Error absoluto direccional: 2 entradas excesivas + 1 salida omitida = 3 cruces, 18,75 % de 16.
- Procesamiento: 8,35 FPS en CPU; factor de tiempo real≈0,278.

Resultados de **sensitive**: 15 TP, 4 FP, 1 FN; event precision=78,95 %, recall=93,75 %, F1=85,71 %. El perfil balanced fue preferible por producir menos falsos cruces con el mismo recall.

**Advertencia:** 90,91 % es F1 de eventos, NO significa MAPE=9,09 %. El error direccional de esta muestra pequeña fue 18,75 %. Tampoco constituye evidencia de cumplimiento del objetivo <5 %. El video es corto y contiene solo 16 eventos; se requiere prueba continua más representativa.

La hipótesis sobre las oclusiones es que una detección fusionada o una interrupción de la trayectoria puede causar un cruce omitido, incluso si las personas vuelven a separarse más tarde. ByteTrack no puede recuperar dos objetos cuando el detector produce una sola caja fusionada; ReID u otras estrategias podrían ser investigadas si los resultados lo justifican.

## 7. Captura, curación y anotación: herramientas propias

Se preparó un toolkit denominado **UCN Dataset Toolkit**, cuya versión incremental es `ucn_dataset_toolkit_v2_incremental_review`. El flujo y los scripts desarrollados incluyen:

### 7.1 Extracción/curación (`curate_frames.py`)

- Extracción automática de fotogramas a intervalos regulares (`sample`).
- Revisión acelerada de video (`review`) con velocidad configurable.
- Capturas manuales adicionales mediante tecla cuando el operador detecta oclusiones, grupos o escenas difíciles.
- Manifiesto `frames_manifest.csv` con fuente, frame, timestamp y motivo de captura.

### 7.2 Preanotación (`preannotate_yolo.py`)

Se utilizó YOLO11x como preanotador (modelo grande para proponer cajas, no el modelo final de producción), típicamente con `imgsz=960`, `conf=0.10`, NMS IoU=0.70. La preanotación omite imágenes que ya tienen un `.txt`, salvo que se active explícitamente sobrescritura. El propósito es acelerar la tarea humana.

### 7.3 Corrección humana (`annotate_yolo.py`)

El operador revisó todas las imágenes y pudo agregar cajas omitidas, eliminar falsos positivos, mover/redimensionar cajas y confirmar imágenes vacías. El estado queda registrado en `annotation_status.csv` (`preannotated`, `reviewed`, `reviewed_empty`, etc.). El modo `--only-unreviewed` permite seguir de forma incremental sin volver a revisar las imágenes ya confirmadas.

Principio metodológico: las etiquetas finales no deben ser pseudoetiquetas sin revisar. Las cajas generadas por YOLO11x fueron corregidas/verificadas por una persona. Los casos de oclusión se enriquecieron con capturas manuales y cajas añadidas cuando el preanotador omitía personas.

### 7.4 Auditoría (`audit_dataset.py`)

Comprueba correspondencia imagen/label, formato YOLO Detection, coordenadas normalizadas, clase `0` (`person`), etiquetas huérfanas y estado de revisión. Antes de entrenar se exige que todas las imágenes de la partición estén revisadas.

## 8. Dataset final y particiones

Tras sumar fotogramas periódicos y capturas adicionales, el equipo informó **506 imágenes revisadas**. Los videos de 11:00 y 12:00 incluyeron capturas manuales centradas en períodos difíciles:

- `video_11am`: 43 capturas manuales, aproximadamente entre 16,6–24,8 min y 45,1–58,5 min.
- `video_12pm`: 67 capturas manuales, aproximadamente entre 51,4–64,0 min, donde había mayor flujo y oclusiones.

Se creó una división temporal documentada para evitar que fotogramas cercanos se distribuyeran entre conjuntos. Se excluyeron 21 imágenes cercanas a fronteras de partición (purga temporal). La división final quedó:

| Origen | Train | Validation | Test |
|---|---:|---:|---:|
| `video4min` | 36 | 0 | 0 |
| `video11am` | 158 | 56 | 0 |
| `video12pm` | 123 | 17 | 95 |
| **Total usado** | **317** | **73** | **95** |

Total revisado original: 506. Total usado: 485. Excluidas por purga temporal: 21.

La asignación de bloques del manifiesto fue:

- `video_11am`: validation en bloques aproximados 0–10 y 30–40 min; train en 10–30 y 40–60 min. Las capturas manuales de oclusión se asignaron a train junto con las muestras regulares de sus bloques.
- `video_12pm`: train aproximadamente 0–10 y 50–70 min; validation 10–20 min; test 20–50 y 70–90 min. Las 67 capturas manuales del período 51,4–64 min quedaron en train.
- `video_4min`: todas las 36 imágenes en train, porque este video ya había influido en la exploración/configuración inicial y no era un test independiente.

Los scripts/manifiestos relacionados son `split_manifest.csv`, `split_summary.csv`, `split_reason_summary.csv`, `purged_manifest.csv` y `apply_split.py`. El dataset físico resultante se encuentra/espera en `data/yolo_dataset/` con `images/{train,val,test}`, `labels/{train,val,test}` y `data.yaml` con una clase `person` ID 0.

**Limitaciones del split:** train/validation/test comparten la misma grabación de mediodía, aunque son bloques temporales distintos. El test evalúa generalización temporal dentro de esa grabación, no generalización a otro día/cámara. El intervalo de máxima dificultad de oclusión 50–65 min se utilizó deliberadamente para entrenamiento; no es parte del test. Una nueva grabación de otro día sería una evaluación externa mejor.

## 9. Entrenamiento personalizado YOLO11s

Se diseñó un módulo `ucn_yolo_training_v1` con:

- `train_model.py`;
- `compare_models.py`;
- `training_utils.py`;
- `requirements-training.txt`;
- instrucciones de ejecución.

Configuración planificada/inicial:

- pesos iniciales `yolo11s.pt` (transfer learning; no entrenar desde cero);
- `imgsz=960`;
- hasta 100 epochs;
- early stopping `patience=20`;
- batch inicial 4;
- seed 42;
- `close_mosaic=10`;
- optimizer `auto`;
- entrenamiento de una sola clase `person`.

Estas opciones deben verificarse contra `args.yaml`/logs del entrenamiento ejecutado en el servidor antes de citarlas como configuración realmente utilizada.

### 9.1 Smoke test local

Antes de mover el trabajo al servidor se ejecutó un smoke test de 3 epochs en un AMD Ryzen 5 5600, CPU, Windows, Python 3.11.7, PyTorch 2.15.0+cpu y Ultralytics 8.4.230. No se utilizó GPU (PyTorch no reconocía CUDA/ROCm en ese entorno). Tardó aproximadamente 0,290 horas en total (~17,4 min, ~5,3–5,6 min/epoch).

En la validación del smoke test, al epoch 3:

- 73 imágenes, 87 instancias;
- Precision 0,963;
- Recall 0,632;
- mAP50 0,754;
- mAP50-95 0,508.

No interpretar esas métricas como resultado final: solo se ejecutaron 3 epochs para comprobar que dataset, dependencias, entrenamiento y guardado de `best.pt`/`last.pt` funcionaban. La variación entre epochs fue alta.

### 9.2 Estado actual del entrenamiento en servidor

Posteriormente el usuario trasladó el entrenamiento al servidor UCN porque el entrenamiento en CPU local era demasiado lento. El usuario informó: **“logramos entrenar el modelo en el servidor, pronto te entregaré algunos resultados”**. A la fecha de este documento no se han compartido todavía los resultados/logs finales del servidor en esta conversación.

Por tanto, no afirmar que el custom model mejoró o alcanzó el MAPE objetivo. La siguiente tarea inmediata es revisar los artefactos del entrenamiento en servidor.

Solicitar/analizar cuando estén disponibles:

- `results.csv` y `results.png`;
- `args.yaml` (para configuración real);
- `weights/best.pt` (no es indispensable para una primera revisión de métricas, pero necesario para correr inferencia);
- `weights/last.pt` si se requiere reanudar;
- `confusion_matrix.png`, `PR_curve.png`, `F1_curve.png`, curvas P/R;
- log de entrenamiento con duración, versión de Ultralytics, PyTorch, hardware y dispositivo;
- `data.yaml` y confirmación de conteos 317/73/95.

## 10. Qué hacer con los resultados del entrenamiento

Orden de trabajo recomendado:

### Paso A — Auditar entrenamiento

Comprobar que entrenamiento haya usado `data/yolo_dataset/data.yaml`, train=317, val=73, clase `person`, resolución y parámetros declarados. Revisar convergencia, early stopping, overfitting (training loss sigue bajando y validation deja de mejorar), precision/recall y curvas.

### Paso B — Selección usando validation

Comparar baseline `yolo11s.pt` contra `best.pt` personalizado en las mismas 73 imágenes de validation, mismo `imgsz`, NMS IoU, `conf`, clase y protocolo de matching. Ajustar confianza/umbral solo con validation, y dejar documentado el criterio de selección.

### Paso C — Prueba final detector-only

Congelar el modelo y los umbrales, y ejecutar ambos modelos sobre las mismas 95 imágenes de test. No cambiar nada después de ver los resultados del test. Comparar precision, recall, F1, mAP50, mAP50-95, matriz de confusión, FP/FN y errores por condición cuando pueda identificarse.

### Paso D — Revisión visual de errores

Generar imágenes comparativas de TP, FP y FN, inspeccionando especialmente escenas de mediodía, personas pequeñas/lejos y oclusiones. Determinar si los errores proceden del detector (una caja fusionada/omisión) o del tracker (IDs/discontinuidad).

### Paso E — Evaluación de conteo end-to-end

El objetivo de negocio original era error menor al 5 %, pero todavía no hay evidencia para afirmar que se logró. Para evaluar conteo, seleccionar segmentos continuos reservados de video (idealmente del bloque test no usado en train/val). Crear manualmente Ground Truth de **todos** los cruces IN/OUT con timestamp, sin necesitar dibujar todas las cajas. Ejecutar ambos modelos congelados junto con el mismo ByteTrack y LineZone, coordenadas y parámetros de tracking.

Comparar:

- entradas y salidas por separado;
- eventos emparejados por dirección y tolerancia temporal;
- event precision/recall/F1;
- FP/FN de cruces;
- MAE por intervalo;
- WAPE y MAPE por intervalo (tratar intervalos con cero personas explícitamente; MAPE no se define ahí);
- error neto y sesgo direccional.

No usar el F1 de eventos como equivalente de MAPE. Evaluar varios intervalos (por ejemplo 15 minutos) y no solo el total del video, pues los errores de IN/OUT pueden compensarse en el flujo neto.

## 11. Aplicación web vigente: procesamiento de videos, no live stream

La decisión de producto tras el downsizing es una plataforma donde la persona usuaria carga un video desde su computador. Debe poder configurar una línea virtual sobre un fotograma representativo y definir la dirección de entrada/salida. Después inicia el procesamiento y consulta resultados.

Dos modos propuestos:

1. **Video corto / modo visual:** proceso offline; mostrar indicador de carga; producir video MP4 anotado con bounding boxes, IDs y trayectoria; presentar entradas, salidas, aforo/flujo neto y gráfico temporal interactivo.
2. **Video largo / modo estadístico:** procesar por frames/bloques; progreso y métricas/gráficos incrementales; no obligar a renderizar un video completo anotado para reducir tiempo y almacenamiento.

La modalidad debería basarse en estimación real de tiempo usando una muestra inicial de frames y FPS del backend. El sistema debe procesar secuencialmente y no acumular una cola ilimitada de frames. El dashboard no debe reproducir un feed en vivo. El procesamiento se puede ejecutar en servidor institucional; el frontend espera el job y consulta su progreso/resultados. En fase local se puede correr todo en una máquina de desarrollo.

Una maqueta Streamlit previa con varias cámaras/RTSP/PostgreSQL y datos sintéticos fue creada antes del downsizing, pero no es el alcance vigente. Se debe simplificar y reutilizar lo útil, no afirmar que la integración multipantalla/cámaras está implementada.

## 12. GitHub, datos y transferencia al servidor

Repositorio privado indicado por el usuario: `https://github.com/BrunoPrun0/pruebasYOLO.git`.

El usuario decidió no subir dataset de aproximadamente 902 MB a GitHub porque no tiene autorización institucional para hacerlo. Plan: GitHub solo con código/documentación; dataset y videos transferidos directamente al servidor UCN mediante mecanismo aprobado. Los pesos entrenados (`.pt`) deben mantenerse en almacenamiento institucional, salvo autorización diferente.

Se intentó `git clone --mirror` y GitHub respondió `Repository not found`, probablemente por credenciales de otra cuenta o acceso no autenticado. El usuario sí puede abrir el repo con Chrome y copiar la URL HTTPS. La sincronización/reemplazo del repositorio quedó sin terminar. No hacer `push --force` hasta respaldar el repo existente y resolver el login de Git. El usuario solicitó reemplazar por completo el contenido remoto con el avance actual, pero el paso no se completó.

La carpeta local de trabajo que el usuario indicó conservar es:

`C:\Users\Yumr0\Desktop\ucn_dataset_toolkit_v2_incremental_review`

Contiene al menos `data/yolo_dataset` y las herramientas incrementales; el usuario dijo que esa carpeta contiene el trabajo de captura, anotación y entrenamiento. El antiguo `pedestrian_counter_lab` se perdió/no está disponible localmente. No exigirlo.

## 13. Informe técnico GPIA

El usuario adjuntó `Plantilla_GPIA_Instructivo_con_Anexos.pdf` y un Project Charter `A07_GPIA_PCharter_2026_02 (2).pdf`. Se preparó un borrador LaTeX/PDF del informe usando esos insumos. El instructivo pide:

- resumen ejecutivo;
- definición y alcance;
- gestión/planificación con evidencias (Scrumban, WBS, backlog, priorización, roadmap, seguimiento, riesgos, cambios, uso de IA);
- desarrollo técnico siguiendo CRISP-DM;
- resultados y discusión;
- despliegue/continuidad;
- conclusiones;
- referencias;
- anexos G01–G12 de gestión y T01–T10 técnicos.

No inventar evidencia de Jira, sprints, actas, aprobación del cliente ni resultados finales. El informe debe distinguir alcance original (live stream/cámara) y alcance reducido vigente (video cargado). El borrador debe actualizarse con resultados reales del servidor y cambios de producto.

## 14. Entregables/software históricos relevantes

A lo largo del trabajo se crearon varios paquetes ZIP y scripts. Los nombres conocidos incluyen:

- `pedestrian_counter_demo_updated.zip` — primer detector/tracker/CSV/Streamlit;
- `pedestrian_counter_lab_v1_3.zip` — benchmark detector-only;
- `ucn_tracking_eval_v1.zip` — YOLO + ByteTrack + LineZone + evaluación de eventos;
- `ucn_aforo_platform_v0_2.zip` — aplicación multipantalla previa con datos sintéticos (alcance superado);
- `ucn_dataset_toolkit_v2_preannotation.zip` y `ucn_dataset_toolkit_v2_incremental_review.zip` — captura, preanotación y corrección;
- `ucn_dataset_split_v1.zip` — manifiestos/división temporal;
- `ucn_yolo_training_v1.zip` y `ucn_training_addon_for_existing_dataset.zip` — módulo de entrenamiento y comparación.

No asumir que cada paquete sigue siendo la versión más reciente. La carpeta local `ucn_dataset_toolkit_v2_incremental_review` es la base de trabajo que el usuario indicó tener.

## 15. Principales decisiones técnicas que deben mantenerse

- Una clase: `person` (COCO class ID 0).
- Baseline inicial: YOLO11s a 960, NMS IoU 0.70, confidence 0.20 para el benchmark detector-only.
- Para ByteTrack se pasó un confidence floor de 0.10 para permitir la asociación de detecciones débiles; ByteTrack distinguía activación de tracks y asociación de baja confianza.
- Tracker inicial: `sv.ByteTrack`; conteo: `sv.LineZone`; ancla aproximada: `BOTTOM_CENTER`.
- ROI poligonal no se consideró necesaria para esa vista porque el campo visual era mayoritariamente el camino peatonal.
- Oclusión no se resuelve únicamente subiendo `lost_track_buffer`: si YOLO entrega una sola caja para dos personas, ByteTrack no dispone de dos observaciones para separarlas.
- El fine-tuning personalizado se justifica por vista de cámara fija, perspectiva oblicua, contraste del mediodía y densidad de peatones. Las imágenes de YOLO11x preanotadas se corrigieron manualmente antes de usarse.
- El objetivo <5 % del Charter sigue siendo una meta, no un resultado demostrado.

## 16. Próxima acción inmediata para Claude

**No empieces por reescribir el proyecto. Primero pide y analiza los artefactos del entrenamiento ejecutado en el servidor UCN.** En particular `results.csv`, `args.yaml`, `results.png`, matriz/curvas, configuración real, versión de Ultralytics/PyTorch, GPU/CPU y duración.

Luego:

1. comprueba que el entrenamiento usó las particiones correctas (317/73/95; test no utilizado durante fit);
2. analiza convergencia y overfitting;
3. compara baseline y custom en validation, fija umbrales;
4. compara ambos en test sin reajuste;
5. solicita segmentos continuos y Ground Truth de cruces para evaluar conteo end-to-end;
6. después integra el mejor modelo en la aplicación de carga de videos.

La entrega final debe explicar resultados y limitaciones con honestidad, especialmente respecto a la meta de error <5 % y a la ausencia de validación/operación institucional en vivo.
