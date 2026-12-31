"""Luz por código: sombra que se tumba en el suelo, contraluz del sol y lado en sombra."""
import cv2
import numpy as np

from .camara import mancha, ovalo
from .util import color

# Atardecer con el sol bajo, detrás y a la izquierda.
ATARDECER = dict(sol="#FFB765", contraluz=0.85, sombra="#4B4A9C", lado_sombra=0.30, ambiente=[0.97, 0.95, 1.0],
                 sombra_x=1.45, sombra_y=0.40, sombra_fuerza=0.66)


def recuadro(muneco, margen=0):
    """La zona de la pantalla que ocupa el muñeco, para no trabajar de más."""
    lleno = muneco[..., 3] > 0.01
    filas, columnas = np.where(lleno.any(1))[0], np.where(lleno.any(0))[0]
    if not len(filas):
        return None
    return (slice(max(filas[0] - margen, 0), filas[-1] + margen + 1),
            slice(max(columnas[0] - margen, 0), columnas[-1] + margen + 1))


def ilumina(muneco, luz, zoom):
    """Contraluz cálido en el borde que da al sol y azul en el contrario. Trabaja sobre el propio muñeco."""
    zona = recuadro(muneco, 4)
    if zona is None:
        return
    trozo = muneco[zona]
    alfa = trozo[..., 3].copy()
    trozo[..., :3] *= np.float32(luz["ambiente"][::-1])

    def borde(ancho, desenfoque):
        """Parte del muñeco que queda a menos de 'ancho' de su borde izquierdo y superior."""
        movido = cv2.warpAffine(alfa, np.float32([[1, 0, ancho], [0, 1, ancho * 0.45]]), alfa.shape[::-1])
        if desenfoque:
            movido = cv2.GaussianBlur(movido, (0, 0), desenfoque)
        return (np.clip(alfa - movido, 0, 1) * alfa)[..., None]

    sol, sombra = np.float32(color(luz["sol"])), np.float32(color(luz["sombra"]))
    # Lado contrario al sol: se enfría y se oscurece poco a poco.
    movido = cv2.GaussianBlur(cv2.warpAffine(alfa, np.float32([[1, 0, -34 * zoom], [0, 1, -10 * zoom]]), alfa.shape[::-1]), (0, 0), 16 * zoom)
    frio = np.clip(alfa - movido, 0, 1)[..., None] * luz["lado_sombra"]
    trozo[..., :3] = trozo[..., :3] * (1 - frio) + trozo[..., :3] * (sombra / 255 + 0.12) * frio
    # Resplandor ancho y suave, y luego el filo.
    ancho = borde(26 * zoom, 11 * zoom) * luz["contraluz"] * 0.42
    trozo[..., :3] += (sol * alfa[..., None] - trozo[..., :3]) * ancho * 0.8
    filo = borde(3.2 * zoom + 0.8, 0.9 * zoom) * luz["contraluz"]
    trozo[..., :3] += (sol * alfa[..., None] * 1.04 - trozo[..., :3]) * filo


def sombra_en_el_suelo(lienzo, muneco, luz, camara, x, suelo, ancho_pies):
    """Tumba la silueta del muñeco sobre la nieve. Como sale de su forma, se mueve con él."""
    px, py = camara.punto(x, suelo)
    tumba_sombra(lienzo, muneco[..., 3], (px, py), luz, camara.zoom)
    # Sombra de contacto: lo que de verdad apoya al muñeco en el suelo.
    z = camara.zoom
    for ancho, fuerza in ((1.0, 0.34), (0.62, 0.50)):
        mancha(lienzo, ovalo(px + 6 * z, py, ancho_pies * ancho * z, ancho_pies * ancho * 0.13 * z), color("#2E2C66"), fuerza, 5 * z)


def tumba_sombra(lienzo, alfa, pie, luz, zoom):
    """La sombra de una silueta que apoya en el punto 'pie' de la pantalla."""
    r, (px, py) = 4, pie                                     # va borrosa: basta con un cuarto del tamaño
    pequena = cv2.resize(alfa, None, fx=1 / r, fy=1 / r, interpolation=cv2.INTER_AREA)
    # y' = py + (py - y) * sombra_y : lo que está arriba cae hacia delante y hacia la derecha.
    sx, sy, qx, qy = luz["sombra_x"], luz["sombra_y"], px / r, py / r
    matriz = np.float32([[1, -sx, sx * qy], [0, -sy, qy + sy * qy]])
    tumbada = cv2.warpAffine(pequena, matriz, pequena.shape[::-1], flags=cv2.INTER_LINEAR)
    cerca = cv2.GaussianBlur(tumbada, (0, 0), 1.0 + 0.5 * zoom)
    lejos = cv2.GaussianBlur(tumbada, (0, 0), 3.0 + 3.0 * zoom)
    largo = max(alfa.shape[0] * 0.33 / r * zoom, 1)
    u = np.clip((np.arange(pequena.shape[0], dtype=np.float32) - qy) / largo, 0, 1)[:, None]
    mascara = (cerca * (1 - u) + lejos * u) * (1 - 0.45 * u) * luz["sombra_fuerza"]
    mascara = cv2.resize(mascara, lienzo.shape[1::-1], interpolation=cv2.INTER_LINEAR)[..., None]
    tono = np.float32(color(luz["sombra"])) / 255
    lienzo[..., :3] *= 1 - mascara * (1 - tono)
