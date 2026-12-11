# Correcciones al control de avance y al informe A07 (revisión del 10/12/2026)

**Para:** el agente que mantiene la planificación, la presentación (`Control_de_avance_A07.pptx`) y el informe (`report/`).
**De:** el agente que trabajó en el repositorio técnico (`ucn_dataset_toolkit_v2_incremental_review`): entrenamiento, conteo y validación. También revisé el prototipo de octubre (`pruebasYOLO`).
**Base:** `datos_reales.json` (en esta misma carpeta, con la evidencia de cada dato), el informe y la presentación en PDF, y Jira leído el 10/12.

## 0. Qué cambió desde el corte del 08/12

1. **El modelo ya está entrenado (SCRUM-55).** El 10/12 se entrenó YOLO11s ajustado en el servidor GPU de la UCN. En validación: mAP50 0,865 contra 0,808 del YOLO11s preentrenado; recall 0,805 contra 0,724.
2. **El error de conteo ya tiene una primera medición.** Es sobre un tramo de prueba reservado (video de las 12:00, minutos 29:30–34:30): IN 3/3 y OUT 7/7, con EAP de 0 % en entradas y en salidas. Los 10 cruces coinciden uno a uno. El protocolo fue a ciegas: la línea se fijó en validación, el conteo manual se hizo antes de ver el resultado y el sistema se evaluó una sola vez. **La muestra es chica**: 1 tramo, 5 minutos y 10 cruces.
3. **La partición NO es por video, sino por bloques de tiempo** dentro de cada video, con una purga de ±30 s en cada frontera. Test sale solo del video de las 12:00 (minutos 20–50 y 70–90). Hay que corregirlo en el informe, en la presentación y en el título de SCRUM-55.
4. **El detector nunca fue YOLOv8.** El prototipo de octubre usó YOLO26n/s y el modelo actual es YOLO11s ajustado. El tracking es ByteTrack.
5. **Jira no se modificó.** Los cambios de la sección 1.1 los aplica el agente que tiene permiso de escritura.

**Decisión del usuario pendiente:** si se mueve el corte al 10/12. No cambié `backlog.py` ni las cifras del informe; la sección 1.2 trae los valores para ambos cortes.

## 1. Jira

### 1.1 Cambios por aplicar en Jira (los hace el agente con permiso de escritura)

En cada tarea, agregar un comentario con la evidencia de la columna "Motivo".

| Tarea | Antes | Ahora | Motivo |
|---|---|---|---|
| SCRUM-55 | Por hacer · "Entrenar modelo con videos de entrenamiento (partición por video)" | **Terminado** · "… (partición por bloques de tiempo)" | Modelo entrenado; `models/custom_v1/` |
| SCRUM-58 | Por hacer | **En curso** | Conteo manual hecho en val (12:00–17:00) y en un tramo de test (29:30–34:30); faltan más tramos |
| SCRUM-43 | Por hacer | **En curso** | El protocolo existe (sección 3.3), pero falta fijar cuántos tramos se usan y cómo se resuelve un doble conteo |
| SCRUM-45 | Por hacer | **En curso** | Primer EAP medido; la línea se ajustó en val |
| SCRUM-39 | En curso | En curso (con comentario) | Ángulo y línea calibrados; oclusiones pendientes |

Las tareas SCRUM-37, 56 y 57 **siguen Por hacer o En curso**: no existe código del servicio de métricas, del módulo de carga ni de la interfaz genérica. La página `pagina/index.html` es una página estática de presentación, no la plataforma.

### 1.2 Métricas (reglas de `datos/metricas.md`)

| Métrica | Corte 08/12 (actual en los documentos) | Corte 10/12 (si el usuario lo aprueba) |
|---|---|---|
| Terminado vigente | 47/88 SP (53,4 %) | **51/88 SP (58,0 %)** |
| Real sobre línea base | 42/78 SP (53,8 %) | 42/78 SP (53,8 %) (SCRUM-55 es nueva, no es de la línea base) |
| Estimado al corte | 70 SP (89,7 %; S3–S7) | 78 SP (100 %; S3–S8, porque el S8 terminó el 09/12) |
| Brecha | −35,9 pp | **−46,2 pp** |
| Pendiente | 41 SP (35 Must, 6 Could) | **37 SP (31 Must, 6 Could)** |
| WIP | 3 (SCRUM-37, 39, 59) | **6** (SCRUM-37, 39, 43, 45, 58, 59) |
| Throughput | S6 3 · S7 0 · S8 2 | S6 3 · S7 0 · S8 2 · **S9 1** |
| Terminados | 20 de 37 | **21 de 37** |
| Tabla 7, épica SCRUM-24 Algoritmo | Terminado 13 | Terminado **17** (total 51) |

Para recalcular, en `backlog.py` hay que poner N3 = `'done'`, N6/SCRUM-43/SCRUM-45 = `'wip'` y correr `backlog.py`, `gen_tex.py` y `figures.py`. Verifica que los valores coincidan con esta tabla.

## 2. Afirmaciones A1–A13

| # | Afirmación | Resultado | Realidad y evidencia | Corrección propuesta |
|---|---|---|---|---|
| A1 | Los frames se leen en memoria y no se escriben en disco | **Confirmada, con matiz** | `contar_lineas.py` y `pruebasYOLO/contar.py` leen con OpenCV en memoria y guardan solo eventos y trayectorias (coordenadas, sin imágenes). El video de demostración es opcional y siempre difuminado. La extracción de frames para entrenar sí escribe a disco, pero es preparación de datos, no operación | Agregar: "En modo operación no se escriben imágenes; el video de demostración es opcional y difumina a las personas" |
| A2 | La detección usa YOLOv8 preentrenado | **Falsa** | Prototipo del 27/10: YOLO26n y YOLO26s (`pruebasYOLO/contar.py`). Modelo actual: YOLO11s ajustado | Cambiar a "YOLO26 preentrenado en el prototipo; YOLO11s ajustado con datos propios desde el 10/12". Revisar la cita Jocher et al. (YOLOv8) y la justificación de la sección 2 ("YOLOv8 más tracking obtuvo 14/15"): fue la evaluación del charter y puede quedar como antecedente |
| A3 | Tracking integrado; algoritmo pendiente | **Confirmada; se resuelve la marca** | ByteTrack (paquete `trackers`); también se probó OC-SORT el 27/10 | Tabla 15: "ByteTrack (trackers)" |
| A4 | Conteo bidireccional con línea virtual | **Confirmada** | `sv.LineZone`, punto de los pies, mínimo 5 frames, dirección por el lado de la línea | Describir la línea Bext (sección 3.2) |
| A5 | Un pipeline comparó variantes y eligió por confianza; hiperparámetros fuera del modelo | **Parcial** | El 27/10 se compararon YOLO26n/s y ByteTrack/OC-SORT por los conteos que producían; no hay evidencia de una selección "por confianza". Los hiperparámetros sí están fuera del modelo (argumentos de línea de comandos y diccionario `LINEAS`) | Cambiar "eligió la de mayor confianza" por "comparó variantes por los cruces que contaba sobre un mismo video". El modelo actual se seleccionó por la mejor época en validación |
| A6 | Con los datos de noviembre se llegó a un tope de entrenamiento | **Sin evidencia** | No hay registros de un entrenamiento anterior en estos repositorios | Dejar la marca o confirmarlo con el equipo |
| A7 | El dashboard muestra métricas sin datos reales | **No verificable** | No hay código del dashboard en estos repositorios | Mantener según Jira |
| A8 | Servicio de métricas en curso | **No verificable** | No hay código | Mantener según Jira |
| A9 | Frames extraídos y etiquetados | **Confirmada; se resuelven marcas** | 506 frames revisados (360 con personas y 146 vacíos); 485 usados tras la purga; 873 cajas; pre-anotación con YOLO y revisión manual | Tabla 14, F02 (sección 3.1) |
| A10 | Carga de video y fuente genérica aún no existen | **Confirmada** | Solo existe procesamiento por línea de comandos | Sin cambio |
| A11 | El error de conteo no se ha medido | **Falsa desde el 10/12** | EAP 0 % (IN 3/3, OUT 7/7) en el tramo de test 29:30–34:30, y 12/12 en val | Sección 5.1 y diapositiva 9 |
| A12 | El sistema corre en CPU, sin GPU (RNF-02) | **Parcial** | La inferencia corre en CPU (Ryzen 5 5600, 16 GB) a 8,3 FPS con imgsz 960, contando difuminado y escritura de video; sirve para lotes, no para tiempo real (el video es de 25 fps). **El entrenamiento usó GPU** (servidor UCN, RTX A5000, 367 s) | RNF-02 queda en **Cumplido para operación**; declarar en la Tabla 5 que el entrenamiento se hizo en una GPU de la UCN |
| A13 | Calibración por oclusiones en curso | **Confirmada, con avance** | La línea se calibró en val (opciones A, B y C; se eligió Bext). En oclusiones solo hay diagnóstico: el test de detección tiene 35 personas solapadas en 12 imágenes | Sin cambio de estado |

## 3. Informe (`report/`)

### 3.1 Datos para resolver marcas `\pendiente`

- **04:13, F01:** 3 videos de la misma cámara de la Portería UCN, grabados el 30/11/2026. `video_12pm` dura 90 min, 1920×1080 a 25 fps. `video_11am` dura unos 60 min (resolución y fps sin verificar). `video_4min` dura 4 min.
- **04:14, F02:** 506 frames revisados a mano (360 con personas y 146 vacíos). 485 entran a la partición, con 873 cajas de la clase persona. Las cajas se pre-anotaron con YOLO11x o YOLO11l (conf 0,10) y luego se revisaron a mano todas las imágenes con el anotador propio del toolkit (`annotate_yolo.py`, OpenCV). Criterio: se etiqueta toda persona visible, también las parcialmente ocluidas, pequeñas o cortadas en el borde; se borran falsos positivos y cada imagen se confirma como revisada o vacía. Antes de entrenar se auditó con `audit_dataset.py --require-reviewed` (506 de 506 revisadas). Formato YOLO, clase 0 = persona. Se agregaron 110 capturas manuales de casos difíciles (oclusiones), todas en train.
- **04:15, F03:** conteo manual de un tramo de val (12:00–17:00) y uno de test (29:30–34:30) del `video_12pm`. Lo hizo Diego Parga, una persona sin doble conteo, antes de ver el resultado. Estado: **En curso**.
- **04:21, partición:** por bloques de tiempo, con purga de ±30 s. Train 317, val 73 y test 95 imágenes (detalle en `datos_reales.json`). Semilla 42. **Corregir el párrafo "Por eso la partición se hace por video" y el riesgo R06.** El test es del mismo día y la misma cámara, así que no mide generalización a otro día.
- **04:23, calidad:** oclusiones en grupos (110 capturas difíciles en train) y personas que entran o salen de cuadro hacia Vicerrectoría. Reglas de exclusión de frames: solo la purga temporal. **Desenfoque e iluminación: sin evidencia, confirmar.**
- **04:38–45, Tabla 15:**
  - Lectura de frames: OpenCV.
  - Tracking: ByteTrack (`trackers`).
  - Modelo entrenado: "YOLO11s ajustado con F02 · Terminado".
  - Detección: "YOLO26 (prototipo) → YOLO11s ajustado".
  - Dashboard, servicio y carga: sin evidencia.
- **04:50, variantes:** YOLO26n/s y ByteTrack/OC-SORT (27/10). Umbral de confianza 0,25 y de activación de track 0,4.
- **04:56–57, Tabla 16:**
  - E00 = YOLO11s preentrenado (COCO), umbral 0,25.
  - E01 = YOLO11s ajustado: 100 épocas (la mejor fue la 84), imgsz 960, batch 16, semilla 42, patience 20.
  - **Cambiar "YOLOv8" por "YOLO11s" en ambas filas.**
- **04:61, entorno:** entrenamiento en el servidor UCN (RTX A5000 24 GB, Python 3.11, Ultralytics 8.4.231, PyTorch 2.15 + CUDA). Duró 367 s; criterio de parada: 100 épocas con patience 20, sin parada temprana. Inferencia en CPU Ryzen 5 5600 con 16 GB y Python 3.13, Ultralytics 8.4.191 y supervision 0.31.2.
- **04:76, métrica de detección:** precisión, recall, mAP@0,5 y mAP@0,5:0,95 en validación. Valores: 0,986 / 0,805 / 0,865 / 0,652 contra 0,897 / 0,724 / 0,808 / 0,624 del modelo base.
- **04:83, protocolo:** ver la sección 3.3.
- **05:21, resultados:** ver la sección 3.2. **Sobre SCRUM-35:** no hay registro de su resultado en estos repositorios. Los únicos conteos anteriores son del prototipo, sobre videos de muestra (`people-walking.mp4` y "pets") y sin conteo manual. Según las reglas, hay que declararlo y reportar solo la medición nueva sobre F01. **Decide el usuario.**
- **05:36, RNF-02:** registro de ejecución de 8,3 FPS en CPU, medido el 10/12.

### 3.2 Texto de resultados (sección 5.1)

Tabla de conteo propuesta:

| Conjunto | Tramo | IN sistema / manual | OUT sistema / manual | EAP IN | EAP OUT |
|---|---|---|---|---|---|
| Validación (calibración) | 12:00–17:00 | 4 / 4 | 8 / 8 | 0 % | 0 % |
| Prueba (una sola evaluación) | 29:30–34:30 | 3 / 3 | 7 / 7 | 0 % | 0 % |

- **Falta la comparación E00 contra E01 en conteo.** Solo se evaluó E01, porque el usuario decidió mostrar solo su modelo. Si el informe exige comparar ambos, hay que correr E00 sobre el mismo tramo.
- **Análisis de errores:**
  - En val, una persona que cargaba una caja cerca de la cámara no fue detectada; quedó fuera de la definición de cruce porque no cruzaba la línea.
  - Dos personas paradas sobre la línea al inicio del tramo de test se contaron bien.
  - Las personas que ya habían cruzado antes del tramo no se cuentan, como corresponde.
- **Limitaciones:**
  - 10 cruces no bastan para afirmar un EAP < 5 % en general.
  - El sistema cuenta cruces de la línea, no el aforo: parte de la gente entra o sale de cuadro hacia Vicerrectoría.
- **Velocidad:** 8,3 FPS en CPU.

### 3.3 Protocolo de validación aplicado (para SCRUM-43 y la sección 4.3)

1. La definición de cruce y la línea se eligen **solo en validación**: se compararon A, B y C contra un conteo manual de 12:00 a 17:00.
2. El tramo de test se procesa **a ciegas**: solo se guardan trayectorias y nadie ve conteos.
3. El conteo manual de test se hace **antes** de ver el resultado, con una fila por persona (aparece, desaparece, origen, destino, si cruza y en qué sentido).
4. Con la línea congelada, el resultado de test se calcula **una sola vez** y se compara cruce por cruce, con IN y OUT por separado.
5. **Pendiente de definir:** cuántos tramos de test, y si hay un segundo conteo independiente y cómo se resuelven las diferencias.

### 3.4 Otras correcciones al informe

- **Resumen ejecutivo y sección 7:**
  - "Faltan el entrenamiento del modelo […] y la medición del error, que aún no se informa" → "Faltan el módulo de carga de video, el servicio que alimenta el dashboard y ampliar la medición del error a más tramos de prueba".
  - Cifras según el corte que elija el usuario (sección 1.2).
- **Sección 5, primer párrafo:** "no se informa todavía el error de conteo: el modelo ajustado no está entrenado…" → reescribirlo con el resultado preliminar.
- **Tabla 18:**
  - "Con el detector preentrenado elegido por confianza" → "YOLO11s ajustado + ByteTrack".
  - "Datos de entrenamiento · Listos" → "Modelo entrenado · Cumple".
  - "Error de conteo < 5 % · No evaluado" → "Preliminar: 0 % en 1 tramo".
- **Tabla 19:**
  - OE2/RF-01 → "Parcial: error medido en 1 tramo".
  - OE4 → "Parcial".
  - RNF-02 → "Cumplido en inferencia" (evidencia: 8,3 FPS en CPU).
- **Riesgos (Tabla 11):**
  - R06: "Partición por video" → "Partición por bloques de tiempo con purga de ±30 s; test congelado antes de evaluar".
  - R02: agregar "35 personas solapadas en test; falta evaluar escenas con grupos".
  - R04: 31 SP Must si se mueve el corte.
- **Figura 4 (arquitectura):** "Detección YOLOv8 → modelo entrenado (SCRUM-32; N3)" → "Detección YOLO11s ajustado (SCRUM-32; SCRUM-55)", y pasar la caja a verde.
- **Uso de IA (3.3 y Tabla 13):** agregar una fila "Entrenamiento y validación (10/12)":
  - Propuesta de la IA: línea A, y después Bext para test.
  - Revisión humana: conteo manual del usuario y elección de la línea B extendida por Felipe.
  - Decisión: línea congelada antes de test.
  - "Conector de solo lectura" sigue siendo correcto: la IA no modificó Jira.

## 4. Presentación (no editar el .pptx; aplicar a mano)

Supuesto: el corte se mueve al 10/12. Si el usuario mantiene el 08/12, aplica solo las filas marcadas con (\*), que corrigen hechos y no cifras.

| Diapositiva | Elemento | Texto actual | Texto nuevo |
|---|---|---|---|
| 1 | Subtítulo | CORTE: 08/12/2026 | CORTE: 10/12/2026 |
| 4 | Fila SCRUM-55 (\*) | Modelo entrenado con partición por video | Modelo entrenado (partición por tiempo) |
| 6 | Subtítulo | Corte: 08/12/2026 · Sprint 8 · Estado de los ítems y métricas de flujo | Corte: 10/12/2026 · Sprint 9 · Estado de los ítems y métricas de flujo |
| 6 | Tarjeta Por hacer 1 | SCRUM-55 · Entrenar | SCRUM-56 · Carga |
| 6 | Tarjeta Por hacer 2 | SCRUM-56 · Carga | SCRUM-48 · Demo |
| 6 | Tarjeta En curso 2 | SCRUM-39 · Calibrar | SCRUM-45 · Error |
| 6 | Tarjeta Terminado 2 | SCRUM-53 · Videos | SCRUM-55 · Entrenar |
| 6 | Línea de métricas | WIP: 3 (incl. CR-01) · Throughput: S6 3 · S7 0 · S8 2 ítems · Terminados: 20 de 37 vigentes. | WIP: 6 · Throughput: S6 3 · S7 0 · S8 2 · S9 1 · Terminados: 21 de 37 vigentes. |
| 6 | Acción | Acción: enviar CR-01 al cliente (respuesta hasta 14/12) e iniciar SCRUM-55. | Acción: enviar CR-01 al cliente (respuesta hasta 14/12) e iniciar SCRUM-56. |
| 7 | Barra estimado | 70 SP · 90 % | 78 SP · 100 % |
| 7 | Diagnóstico | Brecha: −35,9 pp | Brecha: −46,2 pp |
| 7 | Diagnóstico | Vigente: 47 de 88 SP (53 %) | Vigente: 51 de 88 SP (58 %) |
| 7 | Diagnóstico | Faltan 41 SP (35 Must). | Faltan 37 SP (31 Must). |
| 8 | Título (\*) | Evidencia del prototipo · SCRUM-54 / SCRUM-38 | Evidencia del prototipo · SCRUM-38 / SCRUM-56 / SCRUM-45 |
| 8 | Recuadro de captura (\*) | Insertar captura: frames etiquetados y dashboard | Captura del dashboard real de la plataforma (`plataforma/static/index.html`, http://localhost:8000) después de procesar un video: resumen acumulado y gráfico de cruces por minuto. Reemplaza al mockup (decisión del 11/12, sección 4c). **Solo cifras y gráficos; ningún fotograma con personas** |
| 8 | Qué muestra (\*) | Frames etiquetados. / Entradas y salidas. / Aforo estimado. | Video cargado y procesado. / Entradas, salidas y aforo neto. / Conteo vs. manual (10/10 en test). |
| 8 | Pie (\*) | Datos de entrenamiento listos; el dashboard aún no recibe conteos de videos cargados. | Modelo entrenado y conteo validado; el dashboard ya muestra conteos reales de videos cargados. |
| 9 | Subtítulo (\*) | Comprobaciones del motor de conteo · Resultados preliminares; el error aún no se mide | Comprobaciones del motor de conteo · Resultados preliminares; error medido en 1 tramo |
| 9 | Fila 1 (\*) | Detección y tracking · Cumple · Modelo preentrenado elegido por confianza | Detección y tracking · Cumple · YOLO11s ajustado + ByteTrack |
| 9 | Fila 4 (\*) | Datos de entrenamiento · Listos · Frames etiquetados de videos del prof. Bekios | Modelo entrenado · Cumple · mAP50 0,865 vs. 0,808 base (val) |
| 9 | Fila 5 (\*) | Error < 5 % · Pendiente · Se medirá en videos de prueba reservados | Error < 5 % · 0 % prelim. · 10/10 cruces en 1 tramo de 5 min |
| 10 | Fila SCRUM-55 | SCRUM-55 · Entrenar modelo · Felipe Parga · 14/12 · Métricas por video de validación | SCRUM-58 · Más tramos test · [responsable] · 14/12 · Conteo manual de 3+ tramos |
| 10 | Riesgo | Riesgo: 35 SP Must en 10 días; el 14/12 decidimos si se recorta la calibración. | Riesgo: 31 SP Must en 8 días; el 14/12 decidimos si se recorta la calibración. |

**Notas del orador:**
- **Diapositiva 6:** decir que el modelo se entrenó el 10/12 en la GPU de la UCN y que el conteo ya se midió en un tramo de prueba reservado.
- **Diapositiva 9:** aclarar que el 0 % viene de 10 cruces en 5 minutos. Es una señal temprana, no la meta cumplida; falta medir más tramos, sobre todo con grupos.
- **Diapositiva 9, notas:** quitar toda mención a "elegido por confianza" y a YOLOv8.

## 4b. Actualización del 10/12 (tarde): plataforma de carga de video

Después de escribir este archivo se construyó `plataforma/` (se inicia con `iniciar_plataforma.bat` y queda en http://localhost:8000). Esto cambia lo que dicen las secciones 1 y 2 sobre SCRUM-56 y SCRUM-37:

- **SCRUM-56 (carga de video):** funciona. Se carga un video, el sistema lo procesa con el mismo modelo y la línea Bext, y se actualizan entradas, salidas, aforo neto, ritmo por hora y cruces por minuto. Pruebas del 10/12:
  - Un `.txt` se rechaza por formato y el conteo no cambia.
  - Un `.mp4` falso se rechaza porque no se puede abrir como video, y el conteo no cambia.
  - Un clip válido de 1 min (val 12:12) da 1 IN y 6 OUT, igual que `contar_lineas.py`.
  - Un segundo video mientras otro se procesa se rechaza.
  - El archivo temporal se borra al terminar.
  - **Pruebas automatizadas (10/12):** 12 pruebas en `plataforma/tests/test_plataforma.py`, todas pasan. Cubren los criterios de aceptación: video válido, formato no admitido, archivo dañado, falla a mitad del proceso, video simultáneo, acumulación, quitar un video y borrado del temporal. Hay además una prueba de regresión con el modelo real (val 12:00–13:00 → 1 IN y 6 OUT). Las 8 pruebas del toolkit de etiquetado (`tests/`) también pasan.
  - **Git (10/12):** repositorio inicializado con el commit `1196643` en la rama `main`. **Todavía no se subió a ningún remoto**: falta la URL del repositorio del equipo (SCRUM-9). Los datos con personas quedan fuera por `.gitignore`.
  - **Manual:** `plataforma/README.md` (instalación, uso, configuración, errores, privacidad, API y pruebas). Sirve como base para T08.
  - Propuesta: **Terminado** cuando el código esté en el repositorio remoto del equipo; mientras tanto, **En revisión**.
- **SCRUM-37 (servicio de métricas):** es una API REST local en Flask (`/api/metricas`, `/api/estado`, `/api/videos`). Guarda solo conteos agregados por minuto en `plataforma/datos/conteos.json`, sin imágenes ni identificadores. Propuesta: **En revisión**.
- **SCRUM-36/38 (dashboard):** el dashboard de la plataforma ya recibe datos reales. Hay que confirmar con el equipo si reemplaza al mockup anterior.
- **RNF-01:** el video cargado se escribe en una carpeta temporal mientras se procesa y se borra al terminar, aunque falle. No se escriben fotogramas.
- **Rendimiento:** 8,5 FPS en CPU; un video de 5 min tarda unos 15 min en procesarse.

## 4c. Actualización del 11/12: estructura del producto y correcciones al charter (para el informe)

### Repositorio

El código ya está en GitHub: https://github.com/BrunoPrun0/GPIA-A07-CONTEO-CON-PRIVACIDAD (rama `main`). Lo dicho en 4b ("todavía no se subió a ningún remoto") ya no aplica. Se cumple la condición para proponer SCRUM-56 como **Terminado**. Los datos con personas, los videos y los pesos base no están en el repositorio.

### Qué es producto y qué no

El repositorio tiene cuatro piezas. En el informe conviene separarlas para que no parezcan cuatro productos:

| Pieza | Archivos | Rol | Objetivo del charter |
|---|---|---|---|
| Plataforma (dashboard, motor y API) | `plataforma/`, `models/custom_v1/weights/best.pt` | **Producto (MVP)**: lo que usaría la Jefatura de Seguridad | OE1 (dashboard), OE2 (motor), OE3 adaptado por el CR-01 (carga de video en vez de transmisión en vivo) |
| Toolkit de dataset y entrenamiento | `curate_frames.py`, `preannotate_yolo.py`, `annotate_yolo.py`, `audit_dataset.py`, `build_dataset.py`, `ucn_dataset_split_v1/`, `ucn_yolo_training_v1/` | Herramienta interna para producir `best.pt`. No es parte del producto | Apoya a OE2 |
| Conteo y validación | `conteo/contar_lineas.py`, `conteo/evaluar_trayectorias.py`, CSV de eventos y conteo manual | Evidencia: calibración en val y medición ciega en test | OE4 |
| Página de presentación | `pagina/` | Comunicación de resultados (video difuminado) | Entregable académico, sin OE directo |

El producto y la validación comparten la definición de las líneas: `plataforma/motor.py` importa `LINEAS` desde `conteo/contar_lineas.py`. Así, la plataforma usa exactamente la línea Bext validada en test.

### Cumplimiento del MoSCoW del charter (Tabla 2)

- **Must, conteo bidireccional:** cumplido.
- **Must, dashboard con aforo, tasa de entradas y tasa de salidas:** cumplido. Muestra entradas, salidas, aforo neto y ritmo por hora.
- **Should, exportación CSV o API:** cumplido. Hay API REST (`/api/metricas`) y, desde el 11/12, un botón **Exportar CSV** en el dashboard (`/api/exportar.csv`): cruces por minuto de todos los videos, separador `;` para Excel, sin imágenes ni identificadores. Tiene 2 pruebas automatizadas (14 en total).
- **Could, reportes históricos:** parcial. Hay un gráfico de cruces por minuto por video. No hay un reporte de horas de mayor afluencia.
- **OE3, transmisión en vivo:** fuera de alcance por el CR-01 (SCRUM-57, postergada).
- **OE4, error < 5 %:** IN 3 / OUT 7, que coincide 10/10 con el conteo manual en un clip de test de 5 min. La muestra es pequeña y tiene pocas oclusiones de grupo; declararlo como limitación (ver SCRUM-58/45).

### Dashboard y mockup de SCRUM-36/38

Según el charter, el producto es "un dashboard interactivo" (OE1, Must). El dashboard de la plataforma es la implementación de ese objetivo con datos reales.

**Decisión del 11/12: el dashboard de la plataforma (`plataforma/static/index.html`) reemplaza al mockup de SCRUM-36/38.**

- **Informe:** describir solo el dashboard real, sin el mockup. Donde se hable del dashboard, mostrar lo que entrega con datos medidos: entradas, salidas, aforo neto, ritmo por hora, cruces por minuto y videos procesados.
- **Presentación, diapositiva 8:** usar una captura del dashboard real en vez del mockup. Las filas de la diapositiva 8 en la tabla de la sección 4 ya están actualizadas con esta decisión. La captura debe mostrar solo cifras y gráficos, sin fotogramas de personas.
- **Jira:** lo actualiza el usuario.

### Inconsistencias en el Project Charter (A07_GPIA_PCharter)

1. **§7.3, Fase 1:** dice "OE1 (desarrollo del algoritmo)" y "OE2 (dashboard)". En §3.2 es al revés: OE1 es la interfaz y OE2 el motor analítico. Corregir la Fase 1.
2. **§4 (párrafo inicial) y Figura 2 (5W1H):** dicen que el piloto es en el **Portón Playa**. El resto del documento dice **Portón Tegualda**. Unificar.
3. **§5, Tablas 3–5:** proponen YOLOv8 + DeepSORT. Se usó **YOLO11s ajustado + ByteTrack**. Justificar el cambio en el informe: YOLO11 es la versión vigente de la misma familia, y ByteTrack viene integrado en supervision y no necesita un modelo de re-identificación, lo que también favorece la privacidad.
4. **Entregable 1, criterio "no registrar ningún fotograma en disco":** la plataforma lo cumple (RNF-01). Las herramientas de validación (`conteo/*.mp4`) sí escriben video, pero son de uso interno y no son parte del producto. Aclararlo para que no parezca un incumplimiento.

## 5. Datos y privacidad

- **Imágenes:** no usar en la presentación ni en el informe frames sin difuminar del dataset (`data/yolo_dataset`) ni de `conteo/*.mp4`. Para evidencia visual, usar `pagina/media/test_conteo.mp4`, donde las personas están difuminadas. El difuminado depende de que el detector encuentre a cada persona, así que conviene revisar el frame antes de usarlo.
- **Video de muestra:** las mediciones antiguas de SCRUM-20, 23, 30 y 35 usaron un video de muestra sin autorización formal. Las mediciones nuevas usan solo F01. Se propone reportar solo estas últimas; **decide el usuario**.
- **Documento de decisión de la línea (Claude Docs):** describe la línea A, pero la línea vigente es Bext. Hay que actualizarlo.
