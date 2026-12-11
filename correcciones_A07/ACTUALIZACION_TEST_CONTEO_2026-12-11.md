# Actualización: test de conteo ampliado (11/12/2026)

Esta nota es para el agente que lleva Jira y la presentación de avance. Explica qué se hizo y con qué resultados. Úsala como estimes conveniente. No trae instrucciones de cambios concretos.

## Qué se hizo

Se amplió el test de conteo de un solo clip a seis tramos de 5 minutos. Esto cubre la pendiente de "más clips de test con conteo manual" (SCRUM-58/45). Los seis tramos son del video de las 12:00 (`ESC01_20261130-1200.mkv`) y caen dentro de los bloques reservados para test (minutos 20–50 y 70–90).

Se respetó el protocolo ciego:

1. **Primero el conteo manual.** Cada persona marcó los cruces con `conteo/conteo_manual.py` sin haber visto la salida del sistema. Diego contó el tramo 44:00–49:00 y Felipe los otros cuatro.
2. **Después el sistema.** Se corrió con la versión congelada:
   - Detector: YOLO11s fine-tuned, imgsz 960, conf 0.25.
   - Tracker: ByteTrack con activación 0.4.
   - Conteo: línea Bext, min_frames 5.
   - No se ajustó nada usando estos datos.
3. **Al final, la comparación.** Se usó `conteo/comparar_conteos.py`, que empareja cada cruce manual con uno del sistema si están a menos de 3 s. IN y OUT se reportan por separado.

Felipe corrió el sistema en sus cuatro tramos. `contar_lineas.py` y el modelo no cambiaron desde el commit de la plataforma, así que los valores por defecto son los congelados. Todavía falta que Felipe confirme el comando exacto que usó.

En el tramo 71:00–76:00 hay dos marcas manuales con el mismo instante (71:25.84). Son dos personas que cruzaron juntas, no un error de tecla. Felipe lo confirmó.

## Resultados por tramo (línea Bext)

| Tramo | Contó | IN manual / sistema | OUT manual / sistema | Cruces que coinciden |
|---|---|---|---|---|
| 29:30–34:30 (test original, ya informado) | Diego | 3 / 3 | 7 / 7 | 10 de 10 |
| 44:00–49:00 | Diego | 4 / 4 | 9 / 10 | 13 de 13 |
| 39:00–44:00 | Felipe | 3 / 3 | 6 / 5 | 8 de 9 |
| 71:00–76:00 (incluye un grupo grande) | Felipe | 4 / 4 | 20 / 18 | 22 de 24 |
| 80:00–85:00 | Felipe | 11 / 12 | 4 / 3 | 14 de 15 |
| 24:30–29:30 | Felipe | 0 / 0 | 7 / 7 | 7 de 7 |

## Métricas agregadas

Se dan tres formas de medir el error, porque cada una dice algo distinto:

- El **error neto** compara solo los totales. Los cruces que el sistema pierde y los que cuenta de más se compensan entre sí, así que por sí solo hace ver el sistema mejor de lo que es.
- El **error absoluto** suma, en cada tramo, la diferencia de IN y la de OUT por separado. Así esos errores no se compensan.
- **Por evento** se mira cada cruce. El recall es la parte de los cruces manuales que el sistema encontró. La precisión es la parte de los conteos del sistema que eran correctos.

| Métrica | 5 tramos nuevos | 6 tramos (incluye el test original) |
|---|---|---|
| Cruces manuales (IN + OUT) | 68 (22 + 46) | 78 (25 + 53) |
| Cruces del sistema (IN + OUT) | 66 (23 + 43) | 76 (26 + 50) |
| Error del total IN | 4,5 % | 4,0 % |
| Error del total OUT | 6,5 % | 5,7 % |
| Error neto del total (IN + OUT) | 2,9 % | 2,6 % |
| Error absoluto (sin compensación) | 6 / 68 = 8,8 % | 6 / 78 = 7,7 % |
| Recall por evento | 64 / 68 = 94,1 % | 74 / 78 = 94,9 % |
| Precisión por evento | 64 / 66 = 97,0 % | 74 / 76 = 97,4 % |

Recomendamos informar las tres medidas. El error neto (< 5 %) cumple la meta del charter, pero el error absoluto (~8–9 %) no la cumple. Si se presenta solo el número neto, un revisor puede decir con razón que los errores se compensan.

## Las 6 discrepancias

| Tiempo | Tipo | Estado |
|---|---|---|
| 45:11 OUT | El sistema cuenta uno de más | **Auditada.** Es un doble conteo de una persona que camina sobre la línea (ver "Discrepancias auditadas" en `conteo/INSTRUCCIONES_CONTEO_MANUAL.md`). |
| 82:09 IN | El sistema cuenta uno de más | Pendiente. El conteo manual tiene 2 IN en 82:08 y el sistema tiene 3. |
| 40:48 OUT | Al sistema le falta uno | Pendiente. El conteo manual tiene 2 OUT seguidos y el sistema cuenta 1. |
| 73:17 OUT | Al sistema le falta uno | Pendiente. |
| 75:06 OUT | Al sistema le falta uno | Pendiente. Está dentro del grupo de unas 10 personas que sale entre 75:03 y 75:11. |
| 83:26 OUT | Al sistema le falta uno | Pendiente. Son 2 personas juntas y el sistema cuenta 1. |

**Hipótesis, todavía no verificada:** varias de las que faltan serían personas que cruzan pegadas o tapadas por otras. Esa es la limitación de grupos y oclusiones que ya se había declarado. El siguiente paso es revisar cada caso en el video y documentarlo.

## Decisiones vigentes

- **El sistema no se toca (decisión del 11/12).** Todos los tramos se evaluaron con la misma versión congelada. Por ahora no se proponen filtros contra el doble conteo ni ajustes.
- **El test sigue siendo ciego.** Estos números no deben usarse para elegir parámetros. Si en el futuro se cambia el sistema, habrá que evaluarlo en tramos nuevos.
- **Alcance:** solo se analizan videos cargados. La conexión en vivo (SCRUM-57) sigue postergada por el CR-01.

## Qué cambia respecto de lo informado antes

- Antes, el conteo en test era un solo clip de 5 minutos con 10 cruces, todos correctos (10/10). Ahora son 6 tramos y 30 minutos, con 78 cruces y 74 correctos. La afirmación "10/10" sigue siendo cierta para ese clip, pero ya no representa el resultado del test completo.
- La limitación de "test con pocas oclusiones de grupo" se reduce en parte: el tramo 71:00–76:00 tiene un grupo grande, y el sistema contó 18 de los 20 OUT de ese tramo.

## Pendiente del lado técnico

1. Auditar en video las 5 discrepancias pendientes.
2. Confirmar con Felipe el comando que usó para correr el sistema.
3. Comparación final de detección en test (`compare_models.py --split test`), que sigue pendiente del visto bueno de Felipe.

## Archivos fuente (en el repo)

- Conteos manuales: `conteo/conteo_manual_test_{2430-2930,3900-4400,4400-4900,7100-7600,8000-8500}.csv`
- Salida del sistema: `conteo/test_{2430-2930,3900-4400,4400-4900,7100-7600,8000-8500}_Bext_eventos.csv`
- Checklist, protocolo y discrepancias auditadas: `conteo/INSTRUCCIONES_CONTEO_MANUAL.md`
- Test original: `conteo/conteo_manual_test_2930-3430.csv` y `conteo/test_2930-3430_Bext_eventos.csv`

Nota aparte: `correcciones_A07/CORRECCIONES.md` dice que el repo no tiene remoto. Ya no es así, porque está publicado en GitHub.
