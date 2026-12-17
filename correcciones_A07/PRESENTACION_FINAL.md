# Presentación final A07: contenido y reglas

**Para:** el agente que arma la presentación final.
**Presentan:** Diego Parga y Felipe Parga. **Público:** el profesor guía (J. Bekios) y el cliente (R. Moreno).
**Ocasión:** entrega final del 18/12/2026, que incluye la demo del MVP y la revisión con el cliente.
**Asignatura:** Gestión de Proyectos en IA. La gestión pesa tanto como lo técnico.
**Punto de partida:** `Control_de_avance_A07 (3).pdf`, la presentación del 11/12 (10 diapositivas, 10 minutos). Mantener su diseño. **Confirmar con el equipo si hay una pauta para la presentación final.**
**Duración:** entre 12 y 15 minutos, con la demo incluida. El plan de la sección 2 suma 13:10.

Este documento basta para armar la presentación. Si otro archivo del repositorio da una cifra distinta, vale la de aquí.

## 1. Reglas

1. **El error oficial es 4,0 % en entradas y 5,7 % en salidas.** No decir que se cumplió la meta en salidas ni destacar solo la cifra más favorable.
2. La repetición con las versiones de la entrega (0,0 % y 3,8 %) es un **dato adicional, no una prueba ciega**. Si se muestra, va con esa aclaración y nunca como resultado principal.
3. **No hay conexión en vivo a cámaras.** Existe una interfaz para agregar otras fuentes de video, y nada más.
4. **No usar imágenes ni videos de personas sin difuminar.** Solo los recursos de la sección 4. No usar nada de `conteo/auditoria/` ni `conteo/demo/`.
5. La demo y la aceptación del cliente **no han ocurrido**: suceden en esta presentación. No ponerlas como hechas.
6. No inventar fechas, citas ni cifras. Si falta un dato, preguntar al equipo.
7. Evitar atribuir tareas a Diego o Felipe, salvo en tablas de responsables.
8. No mencionar direcciones, usuarios ni contraseñas de servidores.

## 2. Diapositivas propuestas

| N.º | Tiempo | Título | Contenido | Cambio respecto del 11/12 |
|---|---|---|---|---|
| 1 | 0:20 | Conteo de personas con privacidad | Entrega final · 18/12/2026 · Equipo | Quitar "Control de avance" y "Corte 11/12" |
| 2 | 0:50 | Problema y usuario | Hasta 5.700 personas al día y ningún registro peatonal. En una evacuación no hay cifra para bomberos | Sin cambios |
| 3 | 0:50 | Objetivo y alcance | MVP que procesa videos cargados, con error < 5 %. Excluye video en directo, cámaras UCN y biometría | Cambiar "interfaz lista para fuente en vivo" por "motor preparado para agregar otras fuentes, sin conexión en vivo" |
| 4 | 1:00 | Cómo se gestionó | Scrumban en Jira, 9 sprints, MoSCoW. Límite WIP de 3 ítems, 6 desde el Sprint 9. Alcance: 78 SP → 88 SP con CR-01 (−8 y +18) | Reemplaza la tabla de backlog |
| 5 | 0:50 | Burnup | `burnup_producto.png`. Mensaje: "86 de 88 SP con esta entrega" | Nueva; reemplaza las barras de avance |
| 6 | 1:00 | Burndown | `burndown_producto.png`. Mensaje: "El acceso a la cámara nos detuvo en el Sprint 7; el cambio de alcance permitió terminar" | Nueva |
| 7 | 1:00 | Cómo funciona | Video → detección (YOLO11s ajustado) → seguimiento (ByteTrack) → cruce de línea → conteos. Todo local, sin GPU. No guarda imágenes ni identidades | Nueva |
| 8 | 2:30 | Demo | `captura_dashboard_diapo8.png` de respaldo, y demo en vivo (sección 5) | Quitar "Falta: auditar 5 discrepancias" y el commit antiguo |
| 9 | 1:15 | Resultados | Tabla de la sección 3. Mensaje: "Cumple en entradas; en salidas queda a un cruce de la meta" | Actualizar pruebas y mAP |
| 10 | 0:50 | Qué aprendimos de los errores | 6 diferencias revisadas en video (sección 3) | Nueva |
| 11 | 0:45 | Limitaciones | Un día y una cámara; un contador por tramo; el conteo varía en uno o dos cruces según las versiones de las librerías; 8,8 fps en CPU, no es tiempo real | Nueva |
| 12 | 1:10 | Lecciones y retrospectiva | Ver sección 3. **El equipo debe revisarla** | Nueva |
| 13 | 0:50 | Continuidad y decisión solicitada | Medir con otro día y otra cámara; acordar el acceso a la cámara con Informática; entrenar con más grupos de personas. **Se solicita la aceptación del MVP** | Reemplaza "Próximos pasos" |

**Total: 13:10.** Deja casi 2 minutos de margen antes del máximo. Escribir el tiempo en las notas del orador de cada diapositiva.

- **Si se pasan en el ensayo:** acortar 7 y 10. No recortar la demo, los resultados ni los gráficos de avance.
- **Si quedan bajo 12 minutos:** alargar la 12 (retrospectiva) y la lectura de los gráficos.
- **Si la demo falla:** mostrar la captura y el video difuminado en el mismo tiempo (2:30). Sin demo, la presentación duraría menos de 12 minutos.
- Las preguntas no están incluidas en el tiempo; confirmar con el profesor si cuentan.

## 3. Datos

**Avance**

| | 11/12 | 17/12 | Con la entrega, 18/12 |
|---|---|---|---|
| Alcance vigente, 88 SP | 62 (70,5 %) | 76 (86,4 %) | 86 (97,7 %) |
| Sprint 9, 33 SP | 13 (39 %) | 23 (70 %) | 33 (100 %) |

- Los 2 SP restantes son SCRUM-46, reportes históricos (Could), que no se hizo.
- El tramo punteado de los gráficos es el cierre previsto con esta entrega. Poner esta nota: "Incluye el hito final (demo, revisión y entrega), que se cumple con esta presentación".
- Jira puede mostrar un avance mayor el 17/12, porque hay tareas del hito final cerradas antes. Usar las cifras de esta tabla.
- Si preguntan por burndown diario: solo existe para el Sprint 9 (`burndown_sprint9.png`), porque los cierres anteriores se registraron en lote.

**Conteo: 6 tramos de 5 minutos, 78 cruces contados a mano antes de ver el sistema**

| | Sistema | Manual | Error | Meta < 5 % |
|---|---|---|---|---|
| Entradas | 26 | 25 | 4,0 % | Cumple |
| Salidas | 50 | 53 | 5,7 % | No cumple |

- Cruces encontrados: 74 de 78 (94,9 %). Error sin compensar: 7,7 %.
- Dato adicional, con las versiones de librerías de la entrega: entradas 25 de 25 (0,0 %), salidas 51 de 53 (3,8 %). No es una prueba ciega.

**Detección, en validación:** mAP@0,5 de 0,869 frente a 0,811 del modelo base; recall de 0,805 frente a 0,724.

**Pruebas automatizadas:** 18 de la plataforma, más 1 de regresión con el modelo real, y 8 del toolkit. Todas pasan.

**Las 6 diferencias**

| Cantidad | Qué pasó |
|---|---|
| 3 | Salidas no contadas, con personas muy juntas |
| 1 | Entrada contada de más |
| 1 | Persona que camina sobre la línea y se cuenta dos veces |
| 1 | Caso límite: la persona pasa junto al extremo de la línea |

**Lecciones** (Tabla 32 del informe)

- Una dependencia externa sin plazo bloqueó el proyecto más de cinco semanas. Acción: toda dependencia lleva fecha límite y plan B.
- Los cierres en lote en Jira impidieron medir tiempos reales. Acción: mover cada tarjeta el día en que cambia.
- El primer tramo de prueba dio 0 % de error; con seis, las salidas dieron 5,7 %. Acción: evaluar siempre en varios tramos.
- Las versiones de las librerías cambian el conteo. Acción: fijarlas desde el inicio.

## 4. Recursos

| Archivo | Uso |
|---|---|
| `correcciones_A07/graficos/burnup_producto.png` | Diapositiva 5 |
| `correcciones_A07/graficos/burndown_producto.png` | Diapositiva 6 |
| `correcciones_A07/graficos/burndown_sprint9.png` | Respaldo |
| `correcciones_A07/captura_dashboard_diapo8.png` | Diapositiva 8. Muestra 71:00–76:00: 4 entradas y 18 salidas (manual: 4 y 20) |
| `pagina/media/test_conteo.mp4` | Video difuminado, respaldo de la demo |

Los PNG de `graficos/` y el video no se suben a GitHub: hay que entregarlos aparte.

## 5. Demo

1. Antes de empezar, abrir la plataforma con `iniciar_plataforma.bat`.
2. Cargar un video de 1 minuto **al comenzar la presentación**: el proceso tarda cerca de 3 minutos en el equipo de Diego y la demo empieza cerca del minuto 5:50. Mientras procesa no se puede cargar otro.
3. En la diapositiva 8 (2:30 en total), mostrar entradas, salidas, aforo neto y la exportación a CSV. El clip preparado da 1 entrada y 6 salidas, igual que el conteo manual.
4. La plataforma no muestra el video, solo cifras. No abrir el clip original frente al público, porque no está difuminado.
5. Si algo falla, usar la captura y el video difuminado.

## 6. Preguntas probables

| Pregunta | Respuesta |
|---|---|
| ¿Cumple la meta? | En entradas sí; en salidas no, por un cruce. Para confirmarlo hay que medir con videos de otro día |
| ¿Por qué no se corrige con un factor? | Habría que estimarlo y validarlo en otros tramos, y no corrige los errores que se compensan. Es preferible mejorar el entrenamiento y el seguimiento |
| ¿Por qué error absoluto porcentual y no MAPE? | Es la métrica del charter. El MAPE no se define en tramos sin cruces y da el mismo peso a un tramo de 4 salidas que a uno de 20. Calculado por tramo, daría 10,5 % en salidas |
| ¿Funciona en vivo? | No. Procesa a 8,8 fps en CPU y la cámara entrega 25 |
| ¿Guarda imágenes? | No. El video se borra al terminar y solo quedan conteos |
| ¿Por qué el avance no llega al 100 %? | Los reportes históricos eran opcionales (Could) y se priorizó lo obligatorio |
