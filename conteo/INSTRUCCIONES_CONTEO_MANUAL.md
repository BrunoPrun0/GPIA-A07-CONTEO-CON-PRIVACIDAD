# Conteo manual de tramos de test (SCRUM-58/45)

**Objetivo:** medir el error del sistema (meta del charter: < 5 %) en más tramos de test, con IN y OUT por separado. Hoy solo hay 1 tramo de 5 min.

## Checklist de tramos

Al terminar un tramo, marca la casilla, anota tu nombre y haz push del CSV. Todos los tramos están dentro de test (minutos 20–50 y 70–90 del video de las 12:00), a 2 min o más de cualquier imagen de train o val (revisado contra `ucn_dataset_split_v1/split_manifest.csv`).

| Hecho | Tramo | Responsable | CSV manual | Sistema corrido |
|---|---|---|---|---|
| [X] | 44:00–49:00 | Diego | `conteo/conteo_manual_test_4400-4900.csv` | [X] manual IN 4 / OUT 9 · sistema IN 4 / OUT 10 |
| [X] | 39:00–44:00 | Felipe | `conteo/conteo_manual_test_3900-4400.csv` | [X] manual IN 3 / OUT 6 · sistema IN 3 / OUT 5 |
| [X] | 71:00–76:00 | Felipe | `conteo/conteo_manual_test_7100-7600.csv` | [X] manual IN 4 / OUT 20 · sistema IN 4 / OUT 18 |
| [X] | 80:00–85:00 | Felipe | `conteo/conteo_manual_test_8000-8500.csv` | [X] manual IN 11 / OUT 4 · sistema IN 12 / OUT 3 |
| [X] | 24:30–29:30 (opcional) | Felipe | `conteo/conteo_manual_test_2430-2930.csv` | [X] manual IN 0 / OUT 7 · sistema IN 0 / OUT 7 |

**No usar** el tramo 29:30–34:30: ya se evaluó y vimos la salida del sistema.

## Discrepancias auditadas

Las discrepancias se revisan después del conteo ciego y se documentan aquí. El CSV manual **no se modifica**: el resultado que se informa es el original.

| Tramo | Momento | Manual | Sistema | Revisión del video (11/12, Diego) | Conclusión |
|---|---|---|---|---|---|
| 44:00–49:00 | 45:08–45:12 | 1 OUT (45:10.12) | 2 OUT (45:08.92 track 37; 45:11.08 track 29) | Un solo hombre cruza: camina **sobre** la línea y termina en el lado izquierdo (portón), saliendo hacia abajo. Al inicio aparece una mujer que se mueve siempre por el lado izquierdo y nunca cruza. | **Falso positivo del sistema (doble conteo).** El conteo manual es correcto. Causa probable: al caminar sobre la línea, el tracker partió a la persona en dos tracks (o intercambió su ID con el de la mujer cercana), y cada track contó un cruce. |

Los cinco casos siguientes los revisó Diego en video el 17/12. Los clips se generaron con las versiones fijadas en `plataforma/requirements.txt`, no con las de la corrida oficial: el video confirma cuántas personas cruzan y cómo, y la causa en el seguimiento se deduce de las trayectorias.

| Tramo | Momento | Diferencia del sistema | Revisión del video | Conclusión |
|---|---|---|---|---|
| 39:00–44:00 | 40:48 | Falta 1 OUT | Dos salidas casi juntas | **Omisión del sistema.** El conteo manual es correcto. Con las versiones fijadas cuenta las dos |
| 71:00–76:00 | 73:17 | Falta 1 OUT | La persona pasa por encima del extremo superior de la línea, junto a la caseta de los guardias. Según el equipo, por ahí circulan guardias que no salen de la universidad | **Caso límite, sin acuerdo entre revisores.** Felipe la contó como salida; en la revisión, Diego vio que pasa por fuera del extremo, y la regla 1 dice que entonces no cuenta. Las trayectorias la ubican unos 5 píxeles por fuera, un margen muy chico. El conteo manual no se modifica y el caso sigue contando como error del sistema |
| 71:00–76:00 | 75:03–75:11 | Falta 1 OUT | Salen 10 personas, en grupos de 2, 6 y 2 | **Omisión del sistema** en un grupo. El conteo manual es correcto. Con las versiones fijadas cuenta las 10 |
| 80:00–85:00 | 82:08 | Sobra 1 IN | Entran solo dos personas | **Falso positivo del sistema.** El conteo manual es correcto. Con las versiones fijadas cuenta las dos |
| 80:00–85:00 | 83:26 | Falta 1 OUT | Dos salidas casi pegadas | **Omisión del sistema.** El conteo manual es correcto. Causa probable: un seguimiento se corta justo al cruzar |

## 1. Contar un tramo

Necesitas el video `ESC01_20261130-1200.mkv` (no está en el repo) y el entorno de Python del proyecto. En PowerShell, desde la carpeta del repo:

```powershell
$PY = ".venv\Scripts\python.exe"                      # entorno del repo (crear una vez, ver abajo)
$V  = "C:\ruta\a\ESC01_20261130-1200.mkv"             # o video12pm.mkv: es el mismo video
& $PY conteo\conteo_manual.py $V --inicio 44:00 --fin 49:00 --salida conteo\conteo_manual_test_4400-4900.csv
```

Si el repo no tiene `.venv`, créalo una vez (sirve para el conteo manual, el sistema y la plataforma; `.gitignore` lo excluye):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r plataforma\requirements.txt
.venv\Scripts\python.exe -m pytest plataforma\tests tests -q   # debe pasar todo
```

Cambia `--inicio`, `--fin` y `--salida` según la fila de la checklist. Cada marca se guarda al instante. Si cierras la ventana a mitad, vuelve a correr el mismo comando y sigues donde quedaste.

### Controles

| Tecla | Acción |
|---|---|
| **I** | Entrada (cruza hacia el campus, lado "IN") |
| **O** | Salida (cruza hacia el portón) |
| **Espacio** | Pausa / continuar (el tramo parte en pausa) |
| **A** / **D** (o ← →) | Retroceder / avanzar 2 s |
| **,** / **.** | Fotograma anterior / siguiente (en pausa) |
| **−** / **+** | Velocidad de 0,25x a 2x |
| **Z** | Deshacer la última marca |
| **Q** o **Esc** | Guardar y salir |

### Reglas (iguales para los dos)

1. Solo cuenta quien cruza la **línea magenta** (Bext), mirando los **pies**. Si alguien pasa por fuera de los extremos de la línea, no cuenta.
2. **I** = cruza hacia el lado "IN (campus)". **O** = cruza hacia el portón.
3. Cada cruce es una marca. Si alguien cruza y se devuelve, son dos marcas.
4. Marca **en el momento del cruce**, no cuando la persona aparece.
5. Si alguien ya está sobre la línea al iniciar el tramo, cuenta solo si termina de cruzar dentro del tramo.
6. En grupos, pausa y avanza fotograma a fotograma hasta separar a cada persona.
7. **Protocolo ciego:** no mires ninguna salida del sistema de ese tramo antes de terminar tu conteo. La línea Bext está congelada y no se ajusta con test.

### Al terminar

```powershell
git add conteo\conteo_manual_test_4400-4900.csv conteo\INSTRUCCIONES_CONTEO_MANUAL.md
git commit -m "Conteo manual tramo test 44:00-49:00"
git push
```

## 2. Correr el sistema (solo después del conteo manual)

Tarda unos 15 minutos por tramo en CPU:

```powershell
& $PY conteo\contar_lineas.py $V --inicio 44:00 --fin 49:00 --lineas Bext --salida conteo\test_4400-4900_Bext
```

Esto genera `conteo\test_4400-4900_Bext_eventos.csv`, que se sube al repo, y un `.mp4` sin difuminar, que se queda local porque `.gitignore` lo ignora y no se publica. Marca "Sistema corrido" en la checklist.

## 3. Comparar (cuando haya tramos con ambos CSV)

```powershell
& $PY conteo\comparar_conteos.py --detalle `
    --manual  conteo\conteo_manual_test_4400-4900.csv conteo\conteo_manual_test_3900-4400.csv `
    --sistema conteo\test_4400-4900_Bext_eventos.csv   conteo\test_3900-4400_Bext_eventos.csv
```

Entrega el error IN y OUT por tramo y en total, y lista los cruces sin pareja (perdidos o falsos). Ese resultado va al informe (resultados y OE4) y a la diapositiva 9, aunque el error supere el 5 %: se informa tal como salga.
