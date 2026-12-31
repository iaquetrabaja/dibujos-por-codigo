"""Funciones pequeñas que usan todos los demás módulos."""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

# En Windows evita que cada llamada a ffmpeg abra una ventana negra.
SIN_VENTANA = 0x08000000 if sys.platform == "win32" else 0


def suave(u):
    """Pasa de 0 a 1 arrancando y frenando poco a poco."""
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def mezcla(a, b, u):
    """Punto intermedio entre a y b (u = 0 da a, u = 1 da b)."""
    return a + (b - a) * u


def lee_json(ruta):
    ruta = Path(ruta)
    try:
        return json.loads(ruta.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise SystemExit(f"No encuentro el archivo {ruta}")
    except json.JSONDecodeError as error:
        raise SystemExit(f"{ruta}, línea {error.lineno}: el JSON está mal escrito ({error.msg})")


def lee_imagen(ruta, con_alfa=False):
    """Como cv2.imread, pero funciona con tildes y eñes en la ruta."""
    ruta = Path(ruta)
    if not ruta.exists():
        raise SystemExit(f"Falta el dibujo {ruta}")
    datos = np.frombuffer(ruta.read_bytes(), np.uint8)
    imagen = cv2.imdecode(datos, cv2.IMREAD_UNCHANGED if con_alfa else cv2.IMREAD_COLOR)
    if imagen is None:
        raise SystemExit(f"No puedo abrir {ruta}: no es una imagen válida")
    if con_alfa and (imagen.ndim != 3 or imagen.shape[2] != 4):
        raise SystemExit(f"{ruta} no tiene fondo transparente. Pásalo por: python anima.py recorta")
    return imagen


def guarda_imagen(ruta, imagen):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    bien, datos = cv2.imencode(ruta.suffix, imagen)
    if not bien:
        raise SystemExit(f"No puedo guardar {ruta}")
    ruta.write_bytes(datos.tobytes())


def color(hexadecimal):
    """'#RRGGBB' -> (azul, verde, rojo), que es el orden de OpenCV."""
    h = hexadecimal.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (4, 2, 0))


def ffmpeg(*argumentos, **opciones):
    """Lanza el ffmpeg que instala pip (no hace falta tener otro)."""
    import imageio_ffmpeg
    orden = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", *map(str, argumentos)]
    return subprocess.Popen(orden, creationflags=SIN_VENTANA, **opciones)
