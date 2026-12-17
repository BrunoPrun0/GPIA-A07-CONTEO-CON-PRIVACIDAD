# Revisión cruzada: informe, Jira y repositorio (16 y 17/12/2026)

**Para:** Diego, Felipe y el agente que aplica los cambios en el informe y en Jira. Para la presentación final, usar `PRESENTACION_FINAL.md`.
**Base:** las 55 tarjetas de Jira leídas el 16/12 y actualizadas el 17/12 (solo lectura), el repositorio en el commit `ae0e0b2`, `Informe_tecnico_avance_A07 (2).pdf` y `Control_de_avance_A07 (3).pdf`.
**Entrega final:** 18/12/2026.

## 1. Resumen al 17/12

- No queda programación obligatoria. El MVP funciona y se instala con doble clic (secciones 7 y 9.4).
- **Avance: 76 de 88 SP (86,4 %) al 17/12 y 86 de 88 (97,7 %) con la entrega del 18/12.** El informe dice 62 de 88 (70,5 %), correcto para su corte del 11/12 (sección 9.2).
- **Error oficial: 4,0 % en entradas (cumple) y 5,7 % en salidas (no cumple).** La auditoría de las discrepancias está terminada (sección 6).
- Los 6 tramos de prueba se corrieron con dos juegos de versiones de librerías. Hay que declararlo en el informe (sección 6).
- Falta: corregir el informe (secciones 4, 6 y 9), la presentación, la retrospectiva, y la demo y revisión con R. Moreno, que se hacen en la entrega final.

## 2. Jira: cambios propuestos

| Tarea | En Jira (17/12) | Propuesta |
|---|---|---|
| SCRUM-50 · Documentación y manual | En curso | **Terminado:** Felipe la completó el 17/12 |
| SCRUM-42, 48 y 52 · Revisión, demo, entrega y retrospectiva | Terminado desde el 17/12 a la 01:07 | Ocurren en la entrega final. Dejarlas En curso hasta entonces, o mostrar los gráficos con el tramo punteado |
| SCRUM-49 y 51 · Informe y presentación | Terminado desde el 17/12 a la 01:07 | Correcto solo cuando se terminen las correcciones |
| SCRUM-43 · Protocolo | Terminado (17/12) | Agregar un comentario: 6 tramos como conjunto final y sin segundo conteo independiente, declarado como limitación |
| SCRUM-45 · Error y ajuste | Terminado (17/12) | Agregar un comentario con el resultado de la auditoría y la referencia a `conteo/INSTRUCCIONES_CONTEO_MANUAL.md` |
| SCRUM-39 · Calibración por oclusiones | Terminado (12/12), sin comentario | Agregar como evidencia el análisis de la sección 6 |
| SCRUM-47 · Exportación a CSV | Terminado (17/12) | Agregar un comentario: botón en el dashboard, `/api/exportar.csv`, pruebas PR-13 y PR-14 |
| SCRUM-57 · Interfaz genérica de fuente | Terminado (17/12) | Agregar un comentario: es solo la interfaz, sin conexión en vivo |
| SCRUM-58 · Conteo manual | Terminado | Corregir el comentario que cita `conteo/conteo_manual_val_12-17.csv`: ese archivo es una plantilla con una fila de ejemplo |
| SCRUM-46 · Reportes históricos | Por hacer | No se hace (Could). Dejarla abierta o marcarla como postergada |
| Sprints 3 a 8 | Activos al 16/12 | Cerrarlos. Sprint 8: corregir las fechas a 03/12–09/12 |
| Sprint 9 | Termina el 17/12 | Mover el término al 18/12 |
| Prioridades | Casi todas en "Medium" | Agregar etiquetas Must, Should y Could, o aclarar en el informe que la clasificación está en la Tabla 36 |

### Trabajo hecho que no tiene tarjeta

- La página de presentación (`pagina/`), enlazada desde el dashboard.
- La herramienta de conteo manual y el comparador (`conteo/conteo_manual.py`, `conteo/comparar_conteos.py`). Se pueden mencionar en SCRUM-43.

## 3. Tareas terminadas y su respaldo

| Tareas | Respaldo comprobado | Resultado |
|---|---|---|
| SCRUM-31 a 34 | `plataforma/motor.py`, `conteo/contar_lineas.py` | Implementado |
| SCRUM-36, 37, 38 y 56 | `plataforma/`, con 18 pruebas rápidas que pasan (eran 14 antes de SCRUM-57) | Implementado |
| SCRUM-54 | 485 imágenes y 873 cajas, con las mismas particiones del informe | Coincide |
| SCRUM-55 | `results.csv`, `args.yaml` y `train_log.txt`: 100 épocas, la mejor es la 84 | Coincide |
| SCRUM-58 | 6 conteos manuales; el error recalculado es el mismo del informe | Coincide |
| SCRUM-23, 30 y 35 | Solo conteos del prototipo, sin conteo manual ni error medido. Sin descripción en Jira | Sin respaldo del error. El informe las declara exploratorias, lo que es correcto |
| SCRUM-14 a 22, 29 y 59 | Son documentos y gestiones. En el repositorio no hay respaldo | Juntar correos, charter y aprobación de CR-01 para el anexo |

## 4. Informe: correcciones

| Dónde | Dice | Corrección |
|---|---|---|
| 4.3, último párrafo | `contar_lineas.py` trae la línea Bext por defecto | **Falso:** el valor por defecto es la línea A. Bext se indica con `--lineas Bext`. Los CSV de eventos sí registran Bext en los 6 tramos, así que el resultado no cambia. Texto propuesto: "los CSV de eventos registran la línea Bext, que se indicó con `--lineas Bext`" |
| Tablas 29, 38 y 40; sección 5.2 | Versión de entrega: commit `ed307fa` | Esa versión no contiene `comparison_val.csv`, `rendimiento_cpu_val_12-17.txt` ni `val_12-17_Bext_eventos.csv`, que el informe cita. Están desde `ae0e0b2`. Citar el commit final de la entrega |
| Tabla 28, V01 | Kickoff con R. Moreno el 30/10/2026 | **La fecha es correcta.** Corregir la Tabla 9 y agregar la nota de la sección 9.1 |
| 3.2 | Cierres en lotes: 13/10, 03/11, 24/11 y 10–11/12 | Falta el 14/11 (SCRUM-31) |
| Tabla 25, nota a | El tramo 29:30–34:30 se contó por persona | Agregar que el CSV manual registra cruces de la línea A (columna `cruza_A`). Se revisaron las trayectorias: las mismas 10 personas cruzan A y Bext en el mismo sentido, así que el 10 de 10 se mantiene |
| 3.3 | Claude Code apoyó la validación "sin usar los videos de F01" | Los scripts que ejecutó sí procesaron esos videos en el equipo local. Texto propuesto: "procesó los videos de F01 solo en el equipo local". **Confirmar con el equipo si algún asistente vio imágenes sin difuminar** |
| 4.3, pasos 3 y 4 | El sistema se corre con la versión congelada | Los parámetros, el modelo y la línea sí estaban congelados; las versiones de las librerías no. Ver el texto propuesto en la sección 6 |
| 5.1, Análisis de errores | La salida de 73:17 es aislada y la oclusión no la explicaría | Reemplazar por el texto de la sección 6 ("Texto propuesto… Análisis de errores"), que trata 73:17 como caso límite |
| 6.1, Instalación | `requirements.txt` fija solo versiones mínimas | Desde el 17/12 fija las versiones exactas |
| 4, primer párrafo | "midió el error de conteo en un tramo reservado" | Son seis tramos |
| Tabla 5, exclusión CR-01 | Tratamiento: "Interfaz genérica como preparación" | Ahora es correcto: la interfaz existe desde el 17/12. Actualizar la sección 4.2 y la Tabla 27, que la dan por no implementada, y aclarar que no hay conexión en vivo |
| Portada | "Informe técnico final" y "(avance)" | Quitar "(avance)" en la versión final |
| Cifras de avance | 62 de 88 SP, corte 11/12 | Actualizar con el corte final |

## 5. Presentación

Ver `PRESENTACION_FINAL.md`.

## 6. Auditoría de las 5 discrepancias (SCRUM-45 y SCRUM-39)

### Qué se encontró

Se repitieron los tramos con casos pendientes usando el mismo modelo, los mismos parámetros y la línea Bext, con dos juegos de librerías:

| Entorno | Versiones principales |
|---|---|
| Validado: el del informe, en el equipo de Diego | ultralytics 8.4.191, supervision 0.31.2, trackers 2.6.1, torch 2.14.1 |
| Nuevo: lo que se instala hoy sin fijar versiones | ultralytics 8.4.244, supervision 0.34.0, trackers 2.7.1, torch 2.16.0 |
| Felipe: su `pip list`, recibido el 17/12 | ultralytics 8.4.234, supervision 0.33.2, trackers 2.7.1, torch 2.15.0, torchvision 0.29.2, opencv 5.1.0.95, numpy 2.5.5, Python 3.13.3 |

- El entorno **nuevo** reproduce los CSV de Felipe en las ventanas repetidas, con los mismos instantes y los mismos números de track. El `pip list` de Felipe confirma que su entorno es más nuevo que el validado, aunque no idéntico al nuevo: solo coincide en trackers 2.7.1 entre las librerías principales. Los tramos no se repitieron con sus versiones exactas. Según Diego, Felipe confirmó que no actualizó nada después de correrlos.
- El entorno **validado** da otro resultado en 3 de los 5 casos. Repetido dos veces en 39:00–41:00, entrega un archivo idéntico: la diferencia no es azar.
- No se determinó cuál de las librerías produce el cambio. `trackers` (2.6.1 frente a 2.7.1) es la principal sospechosa, porque hace el seguimiento y es la misma versión en los dos entornos que dan el resultado de los CSV, pero no se probó por separado.

| Caso | CSV oficial | Entorno validado | Causa según las trayectorias | Clip para confirmar |
|---|---|---|---|---|
| 40:48 OUT | Falta 1 | Cuenta las 2 | Dos personas casi juntas; depende de la versión | `caso_4048.mp4` |
| 75:06 OUT | Falta 1 | No falta ninguna en el grupo (10 de 10) | Grupo grande con cortes de seguimiento; depende de la versión | `caso_7506.mp4` |
| 82:09 IN | Sobra 1 | No sobra | Trayectorias cortadas junto a la línea; depende de la versión | `caso_8209.mp4` |
| 83:26 OUT | Falta 1 | También falta | Dos personas casi pegadas: un track se corta justo al cruzar y no completa los 5 fotogramas exigidos | `caso_8326.mp4` |
| 73:17 OUT | Falta 1 | También falta | Cruza a la altura 0,125 de la imagen y la línea empieza en 0,13: pasa unos 5 píxeles por fuera del extremo | `caso_7317.mp4` |

Los clips están en `conteo/auditoria/`, solo en el equipo de Diego. Tienen personas sin difuminar: **no se comparten ni se suben**.

En 73:17, la regla 1 del conteo manual dice que quien pasa por fuera de los extremos no cuenta. Diego lo confirmó en video: la persona pasa junto a la caseta, por encima de la línea. Felipe, que hizo el conteo, sí la contó como salida. Queda como **caso límite**: el margen es de unos 5 píxeles. El CSV manual no se modifica y el caso sigue contando como error del sistema.

**Revisión en video hecha por Diego el 17/12:** los otros cuatro conteos manuales son correctos (40:48, dos salidas casi juntas; 75:03–75:11, diez salidas en grupos de 2, 6 y 2; 82:08, solo dos entradas; 83:26, dos salidas casi pegadas). El registro está en `conteo/INSTRUCCIONES_CONTEO_MANUAL.md`.

Texto propuesto para el informe (5.1, Análisis de errores; reemplaza "Las otras cinco están por auditar…"):

> Las otras cinco se revisaron en video. Tres son salidas que el sistema no contó con personas muy juntas (40:48, 75:06 y 83:26) y una es una entrada contada de más, donde solo entran dos personas (82:09). La quinta (73:17) es un caso límite: la persona pasa junto al extremo superior de la línea, cerca de la caseta de los guardias. El conteo manual la registró como salida, pero en la revisión se observó que pasa por fuera del extremo, donde según la regla no se cuenta. El conteo manual no se modificó y el error informado la incluye. El caso muestra que un segundo conteo independiente ayudaría a resolver cruces dudosos.

### Qué informar

**El resultado oficial sigue siendo 4,0 % en entradas y 5,7 % en salidas**, porque es el de la primera evaluación. No corresponde reemplazarlo por la repetición solo porque da mejor: sería elegir la versión mirando los datos de prueba.

Además, el 11/12 la plataforma procesó 71:00–76:00 en el equipo de Diego, como clip recortado, y dio 18 salidas, no 19. Por eso tampoco se puede afirmar que el entorno validado siempre acierte más: en grupos, el conteo varía en uno o dos cruces ante cambios pequeños.

Texto propuesto para el informe (5.1, Limitaciones):

> El modelo, los parámetros y la línea se mantuvieron congelados, pero no las versiones de las librerías: dos tramos se corrieron con las versiones de la sección 4.2 y cuatro con versiones más nuevas (ultralytics 8.4.234, supervision 0.33.2, trackers 2.7.1 y torch 2.15.0). Al repetir los minutos con discrepancias usando las versiones de la sección 4.2, tres de los cinco casos pendientes no aparecen. Como dato adicional, los cuatro tramos se repitieron completos con las versiones de la entrega: el error fue de 0,0 % en entradas (25 de 25) y de 3,8 % en salidas (51 de 53), con 75 de 78 cruces encontrados y una omisión nueva (42:34). Esa repetición no es una evaluación ciega y no reemplaza el resultado oficial; muestra que el conteo puede variar en uno o dos cruces según el entorno. El error informado corresponde a la primera evaluación, y la versión entregada fija las versiones exactas.

Frases del informe que hay que ajustar para que no contradigan ese párrafo:

- **4.3, paso 3:** "El sistema se corre con el modelo, los parámetros y la línea congelados: YOLO11s ajustado…", y al final del paso: "Las versiones de las librerías variaron entre equipos (ver Limitaciones, 5.1)."
- **6.1, Instalación:** "`requirements.txt` fija las versiones exactas con que se probó la plataforma."

### Corrida adicional (hecha el 17/12, 10:12–11:12)

Cuatro de los seis tramos se midieron con versiones distintas de las que se entregan. Se corrieron completos esos cuatro con las versiones fijadas; los otros dos ya estaban medidos con ellas. Antes de correrla se fijó la regla: se informa como dato adicional, salga mejor o peor, y **no reemplaza el resultado oficial**.

| Medida | Oficial (primera evaluación) | Versión entregada (adicional) |
|---|---|---|
| Entradas, sistema / manual | 26 / 25 → 4,0 % | 25 / 25 → 0,0 % |
| Salidas, sistema / manual | 50 / 53 → 5,7 % | 51 / 53 → 3,8 % |
| Error sin compensar | 6 / 78 → 7,7 % | 4 / 78 → 5,1 % |
| Cruces encontrados | 74 de 78 (94,9 %) | 75 de 78 (96,2 %) |

No todo mejora: 40:48, 75:06 y 82:09 desaparecen, pero surge una omisión nueva en 42:34, que en la corrida oficial sí se contó. Es coherente con que el conteo varía en uno o dos cruces según el entorno. Esta corrida se hizo conociendo ya los datos de prueba, así que no es una evaluación ciega. Archivos: `conteo/corrida_adicional/`.

## 7. MVP: prueba de instalación desde cero

Se clonó el repositorio publicado (`ae0e0b2`) en una carpeta vacía, se instaló y se cargó un video real de 1 minuto (validación, 12:00–13:00).

| Prueba | Resultado |
|---|---|
| Instalación y 22 pruebas automatizadas | Pasan, con las versiones nuevas y con las fijadas |
| Archivo `.txt` y `.mp4` falso | Rechazados; el conteo no cambia |
| Segundo video mientras otro se procesa | Rechazado |
| Video válido | 1 entrada y 6 salidas, igual que el conteo manual |
| Exportar CSV y borrado del video temporal | Correctos |
| Video de la página de presentación | **Error 404:** `pagina/media/` no está en el repositorio. Hay que copiarlo a mano en el equipo de la demo |

Cambios en el repositorio incluidos en el commit `9ab0d84`:

- `plataforma/requirements.txt`: versiones exactas.
- `plataforma/fuentes.py` y `plataforma/motor.py`: la lectura del video quedó separada del conteo (SCRUM-57). Se corrieron las 27 pruebas (18 de la plataforma, 8 del toolkit y la regresión con el modelo real) y pasan; la regresión sigue dando 1 entrada y 6 salidas. La instalación se volvió a probar después de este cambio (sección 9.4).
- `pagina/index.html`: mostraba 10 de 10 en un tramo; ahora muestra los 6 tramos y el error por sentido.

## 8. Pendientes hasta el 18/12

| Orden | Tarea | Qué falta |
|---|---|---|
| 1 | SCRUM-49 · Informe final | Aplicar las secciones 4, 6 y 9 (la 9.5 indica cómo dejarlo cerrado) |
| 2 | SCRUM-51 · Presentación final | Aplicar `PRESENTACION_FINAL.md` |
| 3 | SCRUM-52 · Retrospectiva | Escribir media página: qué funcionó, qué no y qué cambiarían |
| 4 | Instalador | Probar `iniciar_plataforma.bat` en otro computador |
| 5 | SCRUM-42, 48 y 52 · Entrega, demo y revisión | En la presentación final. Commit final, y citarlo en el informe |

## 9. Revisión de coherencia del 17/12 (informe y presentación completos)

### 9.1 Kickoff (Tabla 28, V01)

**El 30/10/2026 es correcto:** un correo del 29/10 agendó la reunión para el viernes 30/10. Lo que no calza es el resto: SCRUM-2 figura cerrada el 13/10, antes de la reunión, y la Tabla 9 ubica el kickoff en S1–S2 (27/08–23/09).

- **Tabla 28:** mantener el 30/10 y citar el correo como evidencia.
- **Tabla 9:** quitar "Kickoff" de S1–S2, o agregar la nota.
- **Nota propuesta, bajo la Tabla 28:** "La reunión con R. Moreno se realizó el 30/10/2026, a partir del charter autorizado por el profesor guía el 30/09. El registro de SCRUM-2 en Jira corresponde a la carga inicial del tablero (12 y 13/10)."
- En esa fecha el charter ya existía (30/09). Si en esa reunión también se presentó el charter (SCRUM-18, cerrada el 03/11), V01 y V02 son la misma reunión y conviene unirlas.

### 9.2 Avance, burnup y burndown

El instructivo del curso pide burndown por sprint, burnup y sus datos en CSV (3.2 y G09), y declarar la frecuencia real de registro. El informe dice "No hay burndown": hay que reemplazarlo.

- Archivos: `graficos/burnup_producto.png`, `graficos/burndown_producto.png`, `graficos/burndown_sprint9.png`, sus `.csv` y `graficos.py`. Los PNG están ignorados por git.
- El burndown del producto cubre todo el proyecto, con un punto por cierre de sprint. El diario es solo del Sprint 9, el único con cierres en varios días.
- **No repartir fechas de manera uniforme dentro de cada sprint.** El instructivo dice "No invente mediciones diarias si no dispone de historial; declare su frecuencia real de registro" y "No reconstruya registros como si fueran históricos: declare cualquier estimación retrospectiva". Además, una distribución uniforme copia la línea ideal y no muestra nada. Solo se puede decir "a partir de registros" si esos registros existen y se adjuntan.

| Cifra | Corte 11/12 | Corte 17/12 | Con la entrega, 18/12 (previsto) |
|---|---|---|---|
| Alcance vigente (88 SP) | 62 (70,5 %) | 76 (86,4 %) | 86 (97,7 %) |
| Línea base (78 SP) | 46 (59,0 %) | 58 (74,4 %) | 68 (87,2 %) |
| Sprint 9 (33 SP) | 13 (39 %) | 23 (70 %) | 33 (100 %) |

Jira muestra 84 de 88 (95,5 %) el 17/12 a las 11:00, porque SCRUM-42, 48, 49, 51 y 52 (10 SP) se cerraron antes de realizarse (97,7 % cuando se cierre SCRUM-50). La línea base no puede llegar al 100 %: CR-01 canceló 8 SP y SCRUM-46 (2 SP) no se hace.

Texto propuesto para 3.2 (reemplaza "No hay burndown…"):

> La Figura X muestra el burndown del producto, con los story points pendientes al cierre de cada sprint. Cada tarea se cuenta en el sprint al que estaba asignada (Tabla 11), porque los cierres de los sprints 3 a 8 se ingresaron en Jira en lote y no hay historial diario. La Figura Y muestra el burndown diario del Sprint 9, construido con las fechas de término de Jira. Quedaban 33 SP al inicio y 17 el 12/12; entre el 13 y el 16/12 no se registraron cierres, y el resto se concentró en los dos últimos días.

Actualizar también: Resumen ejecutivo, Figura 3, Tablas 11 a 15, 16, 35 y 36, y Conclusiones (avance y "el cierre sigue en riesgo"). Tabla 15 con fechas de Jira: SCRUM-39, fin 12/12, ciclo 20 y lead 60; SCRUM-43 y 45, fin 17/12, ciclo 7 y lead 65. SCRUM-50: Felipe la terminó el 17/12; falta pasarla a Terminado en Jira. Al cierre, el Sprint 9 suma 37 SP y 15 ítems: los 33 SP seleccionados más SCRUM-47 y SCRUM-57, que no estaban en la selección.

### 9.3 Otras incoherencias

| Dónde | Problema | Corrección |
|---|---|---|
| Tablas 4, 21, 27, 31, 34 y 36; Figuras 5 y 7; sección 4.2 | SCRUM-57 (RF-06) como pendiente o propuesta | Implementada el 17/12, solo la interfaz. La fuente en vivo sigue fuera de alcance |
| Tablas 14, 27, 34 y 36 | SCRUM-47 (CSV) abierta en Jira | Cerrada el 17/12 |
| 5.2; Tablas 27, 29, 39 y 40 | 14 pruebas, commit `ed307fa` | 18 pruebas más la regresión. Agregar las 4 nuevas a la Tabla 40 y revisar los números de línea: el archivo cambió |
| Tabla 16, R04 | Revisión de avance el 14/12 | No se hizo. Se realiza en la entrega final |
| Tabla 16, I01 y R02 | "Auditar 5 discrepancias", abierta | Auditoría terminada el 17/12; el 5,7 % sigue sin cumplir la meta |
| 3.2, 5.2, Tabla 28 | Demo pendiente | "La demo y la revisión se realizan en la entrega final". Agregar V05 con el resultado, o declarar que aún no hay aceptación |
| Conclusiones | La oclusión "es una hipótesis que falta confirmar" y "tres de las cuatro salidas" | Actualizar con la auditoría (sección 6) |
| 3.3 y Tabla 37 | Uso de IA hasta el 11/12 | Agregar el 17/12: Claude Code revisó la coherencia, separó la fuente de video del motor, fijó versiones, repitió tramos y generó los gráficos; el equipo revisó los clips y decidió |
| 3.1 y Tabla 13 | El texto dice WIP máximo 3 hasta el Sprint 8; la tabla dice "s/d" en esos sprints | Dejar una sola versión. Usar el límite acordado (9.4) |
| 6.1 y Tabla 38 (T08) | Instalación manual con entorno de Python | Doble clic en `iniciar_plataforma.bat`, que instala solo la primera vez. Ver 9.4 |
| 3.1 | "sin desviaciones significativas" en estimación, pero el tamaño real no se midió | "no se midió la desviación" |
| Portada, encabezados de tablas y pie de figuras | 12/12 "(avance)" y "al 11/12/2026" | Fecha final y corte nuevo |

### 9.4 Comentarios de Felipe

- **Integrantes:** quitar nombres de 4.1, 4.2 (elección de Bext), 4.3 y la nota b de la Tabla 25. Mantenerlos en las tablas de responsables (7, 16 y G11), porque el instructivo los pide. En la Tabla 25, la columna "Contó" puede pasar a "Contador 1 / 2".
- **Límites WIP:** Diego confirmó el 17/12 que el equipo los acordó en su momento. Reemplazar "No se registraron límites WIP formales" por: "El equipo acordó un límite de 3 ítems en curso, que subió a 6 en el Sprint 9, tras CR-01. El límite no se configuró en Jira". En la Tabla 14, cambiar "En curso (sin límite)" por "En curso (máx. 6)".
- **EAP o MAPE:** el charter promete "Error Absoluto Porcentual" (indicador clave y OE4). No hubo cambio de métrica. El MAPE sí se puede calcular (promedio de los tramos): 1,8 % en entradas, sin el tramo de 0 entradas, y 10,5 % en salidas. No conviene decir que faltan datos. La razón es que no se define con cero cruces y da el mismo peso a un tramo de 4 salidas que a uno de 20.
- **Sesgo y factor de corrección** (5.1, después del análisis de errores):

> En salidas el sistema tiende a contar de menos (50 de 53). Un factor de corrección, que con estos datos sería 53/50 = 1,06, podría compensar ese sesgo en promedio. No se aplicó, porque tendría que estimarse en tramos distintos de los de prueba y validarse de nuevo; además, depende de la cámara y de la cantidad de personas, y en entradas la diferencia tiene el signo contrario (26 de 25). Tampoco resuelve la compensación entre cruces omitidos y contados de más, que solo se ve en el error sin compensar (7,7 %). El equipo prefiere continuar el entrenamiento con más imágenes de grupos y ajustar el seguimiento, porque varios errores provienen de trayectorias cortadas y no solo de la detección.

- **Instalación con un clic:** resuelta con `iniciar_plataforma.bat`, sin `.exe`. Texto para 6.1: "En Windows, la plataforma se instala y se inicia con doble clic en `iniciar_plataforma.bat`. La primera vez crea un entorno propio e instala las versiones exactas de las librerías; requiere Python 3.13 e internet". Evidencia para T08: el 17/12 se probó en una carpeta vacía del equipo de Diego. Instaló y abrió en menos de 3 minutos (con descargas ya guardadas en ese equipo; en otro tardará más), pasaron las 26 pruebas rápidas y el clip de validación dio 1 entrada y 6 salidas. La instalación ocupa 1,4 GB. Falta probarlo en otro computador.

### 9.5 Cierre del proyecto en el informe

El informe final debe presentar el proyecto **cerrado al 18/12/2026**: sin marcas "[Pendiente…]", sin "falta", "por auditar" ni "queda abierta". Cada pendiente pasa a uno de tres estados: **terminado**, **no cumplido** o **trabajo futuro**.

| Dónde | Hoy | En el cierre |
|---|---|---|
| Resumen, 3, 3.2, 5 y Conclusiones | "Al corte del 11/12", 62 de 88 SP, "faltan 26 SP", "el cierre sigue en riesgo" | "Al cierre, 18/12/2026", 86 de 88 SP (97,7 %) |
| Tablas 11 a 14, 35 y 36 | Sprint 9 en curso, tareas por hacer | Sprint 9 cerrado, 33 de 33 SP. SCRUM-46 no realizada |
| Tabla 16 · R02 y R05 | Abierto | Aceptado: se traspasa a continuidad (Tabla 31) |
| Tabla 16 · R04 | Abierto | Cerrado: los Must se terminaron |
| Tabla 16 · I01 | Abierta | Cerrada: auditoría hecha; meta de salidas no cumplida |
| Tabla 16 · R07; Tabla 28 (V05) | Demo pendiente | Según lo que ocurra en la presentación |
| Tabla 27 · OE4 y RF-01 | Parcial, "5 discrepancias por auditar" | **Cumplimiento parcial:** entradas sí, salidas no. Es un resultado, no un pendiente |
| Tabla 27 · OE1 | Parcial, falta el usuario | Según la demo |
| Tablas 27 y 34 · RF-06 | Pendiente | Cumplido |
| Tablas 27 y 34 · RF-05 | Pendiente | No realizado (Could) |
| 5.2 | "queda abierta" | "se cierra con cumplimiento parcial" |
| 6 | "La versión entregable se fijará al cierre del Sprint 9" | Citar el commit final |
| Tabla 31 | "Pendientes de continuidad" | "Trabajo futuro, fuera del alcance de este proyecto". Quitar SCRUM-48 y la interfaz de SCRUM-57 |

Texto propuesto para el inicio de las Conclusiones:

> El proyecto se cierra el 18/12/2026 con el MVP entregado y 86 de 88 SP terminados (97,7 %). Se completaron todas las tareas obligatorias; los reportes históricos (2 SP, opcionales) no se realizaron. La meta de error se cumplió en entradas (4,0 %) y no en salidas (5,7 %), por lo que el objetivo OE4 se cierra con cumplimiento parcial. Las mejoras propuestas en la Tabla 31 quedan como trabajo futuro, fuera del alcance de este proyecto.

**Aceptación del cliente.** Si el informe se entrega antes de la presentación: "La aceptación del cliente se solicita en la presentación final del 18/12/2026; a la fecha de este informe no se ha emitido". Si se entrega después, registrar lo que ocurrió y adjuntar el acta o correo.
