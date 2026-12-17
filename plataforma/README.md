# Plataforma de conteo · Portería UCN

Aplicación local que recibe un video, cuenta las personas que cruzan la línea de conteo
(entradas y salidas) y muestra el resumen en un dashboard. Cubre SCRUM-56 (carga de video)
y SCRUM-37 (servicio de métricas).

## Instalar

**En Windows, con doble clic:** abre `iniciar_plataforma.bat`. La primera vez crea el entorno e instala las librerías; después solo inicia la plataforma. Necesita:

- [Python 3.13](https://www.python.org/downloads/) instalado;
- internet, solo la primera vez;
- la carpeta completa del proyecto. Si se descargó como `.zip`, hay que extraerla antes.

Para instalar a mano:

```bash
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install -r plataforma/requirements.txt
```

Se necesitan los pesos entrenados en `models/custom_v1/weights/best.pt`, que van incluidos en el repositorio.

## Usar

En Windows, doble clic en `iniciar_plataforma.bat`: el navegador se abre solo cuando la plataforma está lista. La ventana negra debe quedar abierta mientras se usa. Para iniciarla a mano:

```bash
python plataforma/servidor.py
```

Luego abre http://localhost:8000.

1. Arrastra un video (MP4, MKV, AVI o MOV) y presiona **Procesar video**.
2. El avance se ve en pantalla. En CPU procesa unos 8 fotogramas por segundo, así que un video de 5 minutos a 25 fps tarda unos 15 minutos.
3. Al terminar se actualizan entradas, salidas, aforo neto, ritmo por hora y cruces por minuto.
4. **Exportar CSV** (junto a "Videos procesados") descarga los cruces por minuto de todos los videos. El archivo usa `;` como separador y UTF-8 con BOM, así que se abre directo en Excel en español. Solo trae conteos, sin imágenes ni identificadores.

Si el nombre del archivo trae la fecha y hora de la cámara (`ESC01_20261130-1200…`), el gráfico usa la hora real.

## Configuración

`plataforma/config.json` define el modelo, la línea de conteo, los umbrales, los formatos admitidos, el tamaño máximo y el puerto. La geometría de las líneas está en `conteo/contar_lineas.py` (`LINEAS`). La línea vigente es `Bext`, calibrada en validación.

## Errores

| Caso | Qué pasa |
|---|---|
| Formato no admitido | Se rechaza y el conteo acumulado no cambia |
| Archivo dañado o que no es video | Se rechaza y el conteo acumulado no cambia |
| Falla a mitad del proceso | Se informa el error y el conteo acumulado no cambia |
| Otro video mientras se procesa uno | Se rechaza; hay que esperar a que termine |

## Privacidad

El video cargado se guarda en `plataforma/tmp/` solo mientras se procesa y se borra al terminar, aunque falle. Los fotogramas se leen en memoria y no se escriben a disco. En `plataforma/datos/conteos.json` se guardan solo conteos por minuto, sin imágenes ni identificadores de personas. El servidor escucha solo en `127.0.0.1`.

## API

| Método | Ruta | Devuelve |
|---|---|---|
| POST | `/api/videos` (campo `video`) | 202 si se aceptó; 400, 409 o 413 con el motivo |
| GET | `/api/estado` | estado, progreso y tiempo restante |
| GET | `/api/metricas` | totales acumulados y cruces por minuto de cada video |
| GET | `/api/exportar.csv` | cruces por minuto de todos los videos (video, procesado, línea, minuto, hora, entradas, salidas, neto) |
| DELETE | `/api/videos/<id>` | quita los conteos de un video |

## Fuentes de video

El motor recibe los fotogramas desde una fuente (`fuentes.py`). Hoy la única implementada es `FuenteArchivo`, para videos cargados. Para agregar otra se crea una clase que herede de `FuenteVideo` y se llama a `motor.contar_fuente(fuente, cfg)`; la detección, el seguimiento y el conteo no cambian.

La conexión a una cámara en vivo **no está implementada** y quedó fuera de alcance (CR-01). Además de la fuente, requiere acceso a la cámara, un equipo que procese a la velocidad del video y guardar los conteos mientras la señal sigue abierta.

## Pruebas

```bash
python -m pytest plataforma/tests -q
```

Son 18 pruebas rápidas, incluidas la exportación CSV y las fuentes de video (el modelo se reemplaza por un doble de prueba). La prueba de regresión con el modelo real corre solo si se define `UCN_VIDEO_12PM` con la ruta del video de las 12:00. Tarda unos 3 minutos y comprueba que val 12:00–13:00 dé 1 entrada y 6 salidas, igual que el conteo manual.
