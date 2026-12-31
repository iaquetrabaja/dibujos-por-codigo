"""OPCIONAL. Mide si el vídeo se mueve de verdad o parece un pase de diapositivas.

  python medidor.py salida/video.mp4

Usa motion.py, de sanskarprajapati (licencia MIT), que se descarga de su página la primera vez:
https://github.com/sanskarprajapati/claude-2D-animation

Cómo leerlo (el informe sale en inglés):
  drawn    parte de los cambios que son dibujo nuevo y no solo cámara. Bien: más del 65 %
  poses/s  posturas distintas por segundo. Bien: más de 2
  longest  lo máximo que pasa sin moverse nada. Bien: menos de 0,7 s
  pops     saltos de una postura a otra en un fotograma: ahí falta un dibujo intermedio
  jerks    tirones de la cámara
"""
import hashlib
import importlib.util
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np

from munecos.util import ffmpeg

DIRECCION = ("https://raw.githubusercontent.com/sanskarprajapati/claude-2D-animation/"
             "b4d3159906b10ee4dbfea7246f244943f136685c/skills/2d-animation/scripts/motion.py")
HUELLA = "ad49b94148026f85cae95cfc64bc19ebc4d41c6ac2bd2d1adab58d9d17ef0889"
ARCHIVO = Path("externos/motion.py")


def carga():
    if not ARCHIVO.exists():
        with urllib.request.urlopen(DIRECCION, timeout=60) as respuesta:
            contenido = respuesta.read()
        if hashlib.sha256(contenido).hexdigest() != HUELLA:
            raise SystemExit("El medidor descargado no es el que esperaba. No lo uso.")
        ARCHIVO.parent.mkdir(exist_ok=True)
        ARCHIVO.write_bytes(contenido)
    ficha = importlib.util.spec_from_file_location("motion", ARCHIVO)
    modulo = importlib.util.module_from_spec(ficha)
    ficha.loader.exec_module(modulo)

    def fotogramas(video):                                   # con el ffmpeg de pip en vez del del sistema
        proceso = ffmpeg("-i", video, "-vf", f"fps={modulo.FPS},scale={modulo.W}:{modulo.H}:flags=area",
                         "-pix_fmt", "gray", "-f", "rawvideo", "-", stdout=subprocess.PIPE)
        datos = proceso.communicate()[0]
        if proceso.returncode:
            raise SystemExit(f"No puedo leer {video}")
        return np.frombuffer(datos, np.uint8).reshape(-1, modulo.H, modulo.W)

    modulo.frames = fotogramas
    return modulo


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    carga().main(sys.argv[1])
