"""El visor de la cámara de fotos y la portada de revista del final. Las letras son siempre de verdad."""
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .camara import funde, mancha
from .util import color

LETRA = Path(__file__).parent / "letra" / "Anton-Regular.ttf"


def visor(lienzo, t):
    """Esquinas y punto rojo, como si miráramos por la cámara."""
    alto, ancho = lienzo.shape[:2]
    lienzo[:] = lienzo * 0.93
    izquierda, arriba, largo = int(ancho * 0.23), int(alto * 0.07), 90
    capa = np.zeros((alto, ancho), np.uint8)
    for x, sx in ((izquierda, 1), (ancho - izquierda, -1)):
        for y, sy in ((arriba, 1), (alto - arriba, -1)):
            cv2.line(capa, (x, y), (x + sx * largo, y), 255, 7, cv2.LINE_AA)
            cv2.line(capa, (x, y), (x, y + sy * largo), 255, 7, cv2.LINE_AA)
    cv2.line(capa, (ancho // 2 - 22, alto // 2), (ancho // 2 + 22, alto // 2), 255, 3, cv2.LINE_AA)
    cv2.line(capa, (ancho // 2, alto // 2 - 22), (ancho // 2, alto // 2 + 22), 255, 3, cv2.LINE_AA)
    funde(lienzo, (250, 252, 255), capa.astype(np.float32) / 255 * 0.85)
    fuera = np.ones((alto, ancho), np.float32) * 0.62
    fuera[arriba - 30:alto - arriba + 30, izquierda - 30:ancho - izquierda + 30] = 0
    funde(lienzo, (22, 14, 12), cv2.GaussianBlur(fuera, (0, 0), 3))


def revista(foto, datos):
    """Monta la portada: foto a sangre y texto encima."""
    ancho, alto = 1000, 1300
    lado = alto
    grande = cv2.resize(foto, (lado, lado), interpolation=cv2.INTER_CUBIC)
    x = (lado - ancho) // 2 + int(datos.get("mueve_foto", 0))
    hoja = grande[:, x:x + ancho].astype(np.float32)
    degradado = np.linspace(0, 1, alto, dtype=np.float32)[:, None]
    sombra = np.clip((degradado - 0.62) / 0.3, 0, 1) * 0.78 + np.clip((0.24 - degradado) / 0.24, 0, 1) * 0.35
    funde(hoja, color("#1B1838"), np.repeat(sombra, ancho, 1))
    imagen = Image.fromarray(hoja[..., ::-1].clip(0, 255).astype(np.uint8))
    lapiz = ImageDraw.Draw(imagen)

    def escribe(texto, y, tamano, tono, ancho_justo=None):
        letra = ImageFont.truetype(str(LETRA), tamano)
        while ancho_justo and lapiz.textlength(texto, font=letra) > ancho_justo:
            tamano -= 2
            letra = ImageFont.truetype(str(LETRA), tamano)
        lapiz.text((ancho / 2, y), texto, font=letra, fill=tono, anchor="mm")

    escribe(datos["cabecera"], 120, 190, "#FFD23F", 900)
    escribe(datos["titulo"], 1075, 190, "#FFFFFF", 900)
    escribe(datos["subtitulo"], 1208, 82, "#FFD23F", 860)
    lapiz.rectangle((14, 14, ancho - 15, alto - 15), outline="#FFFFFF", width=4)
    return np.asarray(imagen)[..., ::-1].astype(np.float32)


def cae_revista(fondo, hoja, u, dura):
    """La revista cae sobre la mesa, rebota un poco y se queda acercándose despacio."""
    alto, ancho = hoja.shape[:2]
    escala = 0.74 * (1 + 0.55 * math.exp(-11 * u) * math.cos(10 * u)) * (1 + 0.10 * u / dura)
    giro = 3.0 - 1.6 * u / dura + 9 * math.exp(-10 * u) * math.cos(9 * u)
    matriz = cv2.getRotationMatrix2D((ancho / 2, alto / 2), giro, escala)
    matriz[:, 2] += (fondo.shape[1] / 2 - ancho / 2, fondo.shape[0] / 2 - alto / 2)
    esquinas = np.array([[0, 0, 1], [ancho, 0, 1], [ancho, alto, 1], [0, alto, 1]], float) @ matriz.T
    lejos = 14 + 60 * math.exp(-11 * u)
    mancha(fondo, esquinas + (lejos * 0.7, lejos), (40, 24, 20), 0.55, 10 + lejos * 0.3)
    capa = cv2.warpAffine(cv2.GaussianBlur(hoja, (0, 0), 0.5), matriz, fondo.shape[1::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    forma = np.zeros(fondo.shape[:2], np.uint8)
    cv2.fillPoly(forma, [np.int32(esquinas * 16)], 255, cv2.LINE_AA, 4)
    funde(fondo, capa, forma.astype(np.float32) / 255)
    return fondo
