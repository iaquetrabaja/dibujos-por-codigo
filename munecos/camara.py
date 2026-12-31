"""Cámara: decide qué trozo del mundo se ve, cómo se mueve y dibuja el decorado por capas.

El mundo mide 1080 de alto y lo que quieras de ancho. Acercarse es recortar.
"""
import math

import cv2
import numpy as np

from .util import mezcla, suave

MOVIMIENTOS = ("quieta", "acercar", "alejar", "panoramica", "seguir", "golpe", "temblor", "vertigo", "subir", "bajar", "grua", "girar")


class Camara:
    def __init__(self, centro_x, centro_y, ancho, salida=(1920, 1080), mundo=None, vertigo=0.0):
        self.salida_ancho, self.salida_alto = salida
        alto = ancho * self.salida_alto / self.salida_ancho
        self.mundo = mundo or salida
        self.vertigo = vertigo                               # cuánto se agranda el fondo sin tocar al muñeco
        if mundo:                                            # nunca se ve el borde del decorado
            centro_x = min(max(centro_x, ancho / 2), mundo[0] - ancho / 2)
            centro_y = min(max(centro_y, alto / 2), mundo[1] - alto / 2)
        self.x, self.y, self.ancho = centro_x, centro_y, ancho
        self.izquierda, self.arriba = centro_x - ancho / 2, centro_y - alto / 2
        self.zoom = self.salida_ancho / ancho

    def punto(self, x, y):
        """Del mundo a la pantalla."""
        return (x - self.izquierda) * self.zoom, (y - self.arriba) * self.zoom

    def matriz_de_capa(self, x, y, ancho, imagen, factor, espejo=False):
        """Dónde cae una capa del decorado. factor: 1 = a la altura de los muñecos,
        menos = lejos (se mueve poco), más = delante (se mueve mucho)."""
        medio_x, medio_y = self.mundo[0] / 2, self.mundo[1] / 2
        zoom = self.zoom ** (0.4 + 0.6 * factor)             # lo lejano también crece menos al acercarse
        zoom *= 1 + self.vertigo * (1.15 - min(factor, 1))
        escala = ancho / imagen.shape[1] * zoom
        px = self.salida_ancho / 2 + (x - medio_x - (self.x - medio_x) * factor) * zoom
        py = self.salida_alto / 2 + (y - medio_y - (self.y - medio_y) * factor) * zoom
        lado = -1 if espejo else 1
        return np.float32([[escala * lado, 0, px - lado * escala * imagen.shape[1] / 2],
                           [0, escala, py - escala * imagen.shape[0] / 2]])


class Toma:
    """Un trozo de película sin cortes. Sabe dónde está la cámara en cada momento."""

    def __init__(self, inicio, base, movimientos, encuadre, actores):
        self.inicio, self.fin, self.base = inicio, inicio, np.array(base, float)
        self.movimientos, self.encuadre, self.actores = movimientos, encuadre, actores

    def donde(self, t):
        """[centro x, centro y, ancho] en el instante t."""
        lugar = self.base.copy()
        dx = dy = 0.0
        for m in self.movimientos:
            u = t - self.inicio - m.get("t", 0)
            tarda = m.get("tarda", max(self.fin - self.inicio - m.get("t", 0), 0.1))
            avance = suave(u / tarda)
            hacia = self.encuadre(m["hacia"]) if "hacia" in m else None
            tipo = m["mueve"]
            if tipo == "seguir":
                lugar[0] = self._sigue(m, t)
            elif tipo == "panoramica":
                lugar = mezcla(lugar, hacia, avance)
            elif tipo in ("acercar", "alejar"):
                fuerza = m.get("fuerza", 0.10) * (1 if tipo == "acercar" else -1)
                lugar = mezcla(lugar, hacia, avance) if hacia is not None else lugar * (1, 1, 1 - fuerza * avance)
            elif tipo == "golpe" and u > 0:
                # Entra en una décima y media, se pasa un poco y se queda.
                llega = suave(u / 0.16) if u < 0.16 else 1 + 0.10 * math.exp(-9 * (u - 0.16)) * math.sin(22 * (u - 0.16))
                destino = hacia if hacia is not None else lugar * (1, 1, 1 - m.get("fuerza", 0.25))
                lugar = mezcla(lugar, destino, llega)
            elif tipo == "temblor" and u > 0:
                fuerza = m.get("fuerza", 14) * math.exp(-6 * u)
                dx += fuerza * math.sin(u * 71)
                dy += fuerza * math.sin(u * 93 + 1)
        return lugar + (dx, dy, 0)

    def vertigo(self, t):
        """El muñeco se queda igual y el fondo se le echa encima."""
        total = 0.0
        for m in self.movimientos:
            if m["mueve"] == "vertigo":
                desde = self.inicio + m.get("t", 0)
                total += m.get("fuerza", 0.6) * suave((t - desde) / m.get("tarda", max(self.fin - desde, 0.1)))
        return total

    def _sigue(self, m, t):
        """Va con el personaje, pero con su propia inercia: no copia cada paso."""
        actor = self.actores[m["quien"]]
        momentos = np.linspace(-0.45, 0.45, 13)
        pesos = np.cos(momentos / 0.45 * math.pi / 2) + 1e-6
        return float(np.average([actor.camina(t + d)[0] for d in momentos], weights=pesos)) + m.get("delante", 0)


def pega_capa(lienzo, imagen, matriz, desenfoque=0.0):
    """Dibuja una capa del decorado (con o sin transparencia)."""
    alto, ancho = lienzo.shape[:2]
    escala = abs(float(matriz[1, 1]))
    if imagen.shape[2] == 3:
        modo = cv2.INTER_AREA if escala < 1 else cv2.INTER_CUBIC
        capa = cv2.warpAffine(imagen, matriz, (ancho, alto), flags=modo, borderMode=cv2.BORDER_REFLECT)
        if desenfoque > 0.4:
            capa = cv2.GaussianBlur(capa, (0, 0), desenfoque)
        lienzo[:] = capa
        return
    margen = int(desenfoque * 3) + 2
    x_a, x_b = sorted((matriz[0, 2], matriz[0, 2] + matriz[0, 0] * imagen.shape[1]))
    y_a, y_b = matriz[1, 2], matriz[1, 2] + escala * imagen.shape[0]
    x0, x1 = max(int(x_a) - margen, -margen), min(int(x_b) + margen, ancho + margen)
    y0, y1 = max(int(y_a) - margen, -margen), min(int(y_b) + margen, alto + margen)
    if x1 <= x0 or y1 <= y0:
        return
    matriz = matriz.copy()
    if escala < 0.6:
        imagen = cv2.resize(imagen, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
        matriz[:, :2] /= escala
    matriz[:, 2] -= (x0, y0)
    color = cv2.warpAffine(imagen[..., :3], matriz, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    alfa = cv2.warpAffine(imagen[..., 3], matriz, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    if desenfoque > 0.4:
        color, alfa = cv2.GaussianBlur(color, (0, 0), desenfoque), cv2.GaussianBlur(alfa, (0, 0), desenfoque)
    funde(lienzo, color.astype(np.float32), alfa.astype(np.float32) / 255, x0, y0)


def funde(lienzo, capa, mascara, x=0, y=0):
    """Pega 'capa' sobre 'lienzo' con transparencia, recortando lo que se salga.

    Si el lienzo tiene 4 canales, el cuarto guarda qué parte está ya pintada (de 0 a 1)."""
    alto, ancho = mascara.shape[:2]
    y0, y1 = max(0, y), min(lienzo.shape[0], y + alto)
    x0, x1 = max(0, x), min(lienzo.shape[1], x + ancho)
    if x1 <= x0 or y1 <= y0:
        return
    m = mascara[y0 - y:y1 - y, x0 - x:x1 - x, None]
    c = capa[y0 - y:y1 - y, x0 - x:x1 - x] if isinstance(capa, np.ndarray) and capa.ndim == 3 else capa
    zona = lienzo[y0:y1, x0:x1]
    zona[..., :3] = zona[..., :3] * (1 - m) + np.asarray(c, np.float32) * m
    if zona.shape[2] == 4:
        zona[..., 3:] = zona[..., 3:] * (1 - m) + m


def mancha(lienzo, puntos, tono, fuerza=1.0, desenfoque=0.0):
    """Rellena un polígono de color, con el borde suave si se pide."""
    puntos = np.asarray(puntos, np.float32)
    margen = int(desenfoque * 3) + 3
    x0, y0 = np.floor(puntos.min(0)).astype(int) - margen
    x1, y1 = np.ceil(puntos.max(0)).astype(int) + margen
    x0, y0 = max(x0, -margen), max(y0, -margen)
    x1, y1 = min(x1, lienzo.shape[1] + margen), min(y1, lienzo.shape[0] + margen)
    if x1 <= x0 or y1 <= y0:
        return
    mascara = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(mascara, [np.int32((puntos - (x0, y0)) * 16)], 255, cv2.LINE_AA, 4)
    if desenfoque:
        mascara = cv2.GaussianBlur(mascara, (0, 0), desenfoque)
    funde(lienzo, tono, mascara.astype(np.float32) / 255 * fuerza, x0, y0)


def ovalo(x, y, radio_x, radio_y, puntos=40):
    a = np.linspace(0, 2 * np.pi, puntos, endpoint=False)
    return np.stack([x + radio_x * np.cos(a), y + radio_y * np.sin(a)], 1)


def pega_dibujo(lienzo, pieza, matriz, luz=1.0):
    """Pega un dibujo transparente con giro y escala. Trabaja en un recuadro para ir rápido."""
    alto, ancho = pieza.shape[:2]
    esquinas = np.array([[0, 0, 1], [ancho, 0, 1], [0, alto, 1], [ancho, alto, 1]], float) @ matriz.T
    x0, y0 = np.floor(esquinas.min(0)).astype(int) - 2
    x1, y1 = np.ceil(esquinas.max(0)).astype(int) + 2
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, lienzo.shape[1]), min(y1, lienzo.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    matriz = matriz.copy()
    reduce = math.hypot(matriz[0, 0], matriz[1, 0])
    if reduce < 0.6:
        pieza = cv2.resize(pieza, None, fx=reduce, fy=reduce, interpolation=cv2.INTER_AREA)
        matriz[:, :2] /= reduce
    matriz[:, 2] -= (x0, y0)
    capa = cv2.warpAffine(pieza, matriz, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR)
    funde(lienzo, capa[..., :3] * luz, capa[..., 3] / 255, x0, y0)
