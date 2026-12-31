"""Recortes de papel: cada zona de color es una cartulina, con su grosor y su sombra sobre la de abajo."""
import math
import random

import cv2
import numpy as np

from ..camara import mancha, ovalo
from ..personaje import DETALLE
from .base import EscenaConEstilo, hoja_de_papel, mueve, pega, ruido, sin_lineas, zonas
from .tebeo import tinta_negra


def cartulinas(color, alfa, cuantas, suave, minimo, linea, sombra, semilla=5, muestra=None):
    """Convierte un dibujo en cartulinas apiladas: las claras encima de las oscuras."""
    alto, ancho = color.shape[:2]
    dentro = np.ones((alto, ancho), bool) if alfa is None else alfa > 127
    limpio = cv2.bilateralFilter(sin_lineas(color, linea), 9, 40, 9)
    mapa, tonos = zonas(limpio, dentro, cuantas, suave, minimo, saturacion=1.22, muestra=muestra)
    altura = mapa.astype(np.float32)
    tonos = np.clip(tonos * 1.05 + 5, 0, 255)
    papel = hoja_de_papel(alto, ancho, semilla)
    salida = np.zeros((alto, ancho, 3), np.float32)
    for i, tono in enumerate(tonos):                         # cada cartulina, con un trozo distinto de papel
        m = mapa == i
        salida[m] = tono * np.roll(papel, (i * 173, i * 311), (0, 1))[m][:, None]
    # Sombra: la da todo lo que esté más alto hacia la luz (arriba a la izquierda).
    caida = np.zeros((alto, ancho), np.float32)
    for paso in (0.35, 0.7, 1.0):
        encima = np.clip(mueve(altura, sombra * paso, sombra * paso * 1.25) - altura, 0, 1)
        caida += cv2.GaussianBlur(encima, (0, 0), sombra * 0.35) / 3
    caida = np.minimum(caida, 1) * (altura < altura.max())
    salida *= 1 - caida[..., None] * np.float32([0.40, 0.50, 0.52])
    # El canto del papel cortado coge luz.
    canto = np.clip(altura - mueve(altura, 1.6, 2.0), 0, 1)
    salida += (255 - salida) * canto[..., None] * 0.42
    return salida.clip(0, 255), papel


def _paso(v, desde, hasta):
    return np.clip((v - desde) / (hasta - desde), 0, 1)


def _sombra_de_los_ojos(dibujo, cara):
    """Los ojos también son papeles pegados: dejan su sombra en la cara."""
    for ojo in cara["ojos"]:
        (x, y), (rx, ry) = ojo["centro"], ojo["radio"]
        mancha(dibujo, ovalo((x + 5) * DETALLE, (y + 7) * DETALLE, (rx + 2) * DETALLE, (ry + 2) * DETALLE), (70, 62, 92), 0.42, 3 * DETALLE)


class Papel(EscenaConEstilo):
    nombre = "papel"
    por_segundo = 12

    def hornea_muneco(self, color, alfa, pose):
        d = DETALLE
        alto, ancho = alfa.shape
        # Silueta de tijera: se comen los pelos finos y queda un borde blanco desigual.
        silueta = cv2.GaussianBlur(alfa, (0, 0), 3.2 * d)
        adentro = cv2.erode((silueta > 127).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (8 * d + 1, 8 * d + 1)))
        salida, papel = cartulinas(color, adentro * 255, 13, 2.2 * d, 260 * d * d, 11 * d | 1, 4.5 * d, muestra=getattr(pose, "muestra", None))
        # Dedos y costuras: a lápiz, y solo en los papeles cálidos (piel y ropa); en el pelo sobran.
        calido = _paso(salida[..., 2] - salida[..., 1] * 0.55 - salida[..., 0] * 0.55, 6, 18)
        lapiz = cv2.GaussianBlur(tinta_negra(color, alfa, 9 * d | 1, 1.0 * d, 40), (0, 0), 0.5 * d) * calido
        salida *= 1 - lapiz[..., None] * np.float32([0.62, 0.60, 0.46])
        del calido, lapiz
        lejos = cv2.distanceTransform((silueta <= 127).astype(np.uint8), cv2.DIST_L2, 5)
        margen = (5.5 + 5.0 * ruido(alto, ancho, 46 * d, 9, 2)) * d
        blanco = np.clip(margen - lejos, 0, 1)
        borde = np.clip(lejos / 1.5, 0, 1)[..., None]
        hoja = np.float32([236, 244, 248]) * papel[..., None]
        hoja *= 1 - 0.16 * np.clip(1 - lejos / (2.2 * d), 0, 1)[..., None]
        salida = salida * (1 - borde) + hoja * borde
        return salida.clip(0, 255).astype(np.uint8), (cv2.GaussianBlur(blanco, (0, 0), 0.8) * 255).astype(np.uint8)

    def hornea_capa(self, color, alfa, i):
        # Más grande que el original: si no, al acercarse se ven los escalones del recorte.
        color = cv2.resize(color, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        if alfa is None:
            salida, _ = cartulinas(color, None, 12, 7, 3200, 13, 12, 21)
            salida += (np.float32([238, 214, 226]) - salida) * 0.20                 # lo de lejos, más pálido
            return salida.astype(np.uint8), None
        alfa = cv2.resize(alfa, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_LINEAR)
        silueta = cv2.GaussianBlur(alfa, (0, 0), 3.6)
        salida, papel = cartulinas(color, np.where(silueta > 127, 255, 0).astype(np.uint8), 6, 4.5, 1100, 11, 9, 30 + i)
        lejos = cv2.distanceTransform((silueta <= 127).astype(np.uint8), cv2.DIST_L2, 5)
        margen = 6 + 6 * ruido(*alfa.shape, 60, 9 + i, 2)
        borde = np.clip(lejos / 1.5, 0, 1)[..., None]
        salida = salida * (1 - borde) + np.float32([236, 244, 248]) * papel[..., None] * borde
        return salida.clip(0, 255).astype(np.uint8), (cv2.GaussianBlur(np.clip(margen - lejos, 0, 1), (0, 0), 0.9) * 255).astype(np.uint8)

    def retoca_cara(self, p):
        p.cara["sombra_ojo"] = "#C9C2D8"
        p.cara["linea"] = p.cara.get("linea", 4) * 0.8
        p.cara["_antes"] = _sombra_de_los_ojos

    # ---- cada fotograma

    def prepara_estilo(self):
        ancho, alto = self.tamano
        self.grano = 1 + (hoja_de_papel(alto, ancho, 77, 0.25) - 1)[..., None] * 0.45       # casi nada: une las piezas
        self.marco = self._marco()

    def _marco(self):
        """Dos cartulinas con el centro recortado a tijera: parece que miras dentro de una caja."""
        ancho, alto = self.tamano
        k = self.k
        yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32) / k
        cerca = np.minimum(np.minimum(xx, 1920 - xx), np.minimum(yy, 1080 - yy))
        hojas = []
        for n, (grueso, tono) in enumerate((((62), (150, 96, 74)), ((34), (238, 246, 250)))):
            onda = grueso + 9 * np.sin(xx / 97 + n * 2) * np.cos(yy / 83 + n) + 7 * (ruido(alto, ancho, 60 * k, 40 + n, 2) - 0.5)
            alfa = np.clip((onda - cerca) * k + 0.5, 0, 1)
            canto = np.clip(1 - np.abs(onda - cerca - 1.5) / 1.5, 0, 1)[..., None]
            papel = np.float32(tono) * hoja_de_papel(alto, ancho, 50 + n)[..., None]
            hojas.append((papel + (255 - papel) * canto * 0.5, alfa))
        return hojas

    def compone(self, camara, plano, t):
        lienzo, nevado = None, False
        for tipo, nombre, capa, factor in self.capas_sueltas(camara, plano, t):
            if tipo == "fondo":
                lienzo = capa
                self.estallido(lienzo, camara, plano, t)
                continue
            if tipo == "muneco" and not nevado:              # la nieve cae por detrás: no tapa las caras
                self.copos_de_papel(lienzo, camara, t)
                nevado = True
            z = camara.zoom / self.k
            hueco = {"muneco": 15, "capa": 9 if factor <= 1 else 26}[tipo] * self.k * (0.6 + 0.4 * z)
            self.sombra(lienzo, capa[..., 3], hueco, 0.64 if tipo == "muneco" else 0.42)
            if tipo == "muneco":                             # otra más ancha: separa las manos del fondo
                self.sombra(lienzo, capa[..., 3], hueco * 2.6, 0.38)
            pega(lienzo, capa)
        for papel, alfa in self.marco:
            self.sombra(lienzo, alfa, 13 * self.k, 0.5)
            lienzo += (papel - lienzo) * alfa[..., None]
        return lienzo * self.grano

    def capas_sueltas(self, camara, plano, t, delante=None):
        # Cada muñeco se mueve un pelo cada tres fotos, como cuando se recoloca con los dedos.
        for tipo, nombre, capa, factor in super().capas_sueltas(camara, plano, t):
            if tipo == "muneco":
                azar = random.Random(f"{nombre}{int(t * 4)}")
                capa = cv2.warpAffine(capa, cv2.getRotationMatrix2D((self.tamano[0] / 2, self.tamano[1]), azar.uniform(-0.10, 0.10), 1)
                                      + np.float32([[0, 0, azar.uniform(-1, 1) * self.k], [0, 0, 0]]), self.tamano, borderMode=cv2.BORDER_REPLICATE)
            yield tipo, nombre, capa, factor

    def sombra(self, lienzo, alfa, hueco, fuerza):
        r = 2
        pequena = cv2.resize(alfa, None, fx=1 / r, fy=1 / r, interpolation=cv2.INTER_AREA)
        cerca = cv2.GaussianBlur(mueve(pequena, hueco * 0.35 / r, hueco * 0.45 / r), (0, 0), max(hueco * 0.16 / r, 0.6))
        lejos = cv2.GaussianBlur(mueve(pequena, hueco / r, hueco * 1.25 / r), (0, 0), hueco * 0.5 / r)
        m = cv2.resize(np.maximum(cerca * 0.9, lejos), lienzo.shape[1::-1])[..., None] * fuerza
        lienzo *= 1 - m * np.float32([0.72, 0.92, 1.0])

    def estallido(self, lienzo, camara, plano, t):
        """En el golpe de cámara sale por detrás una estrella de cartulina."""
        u = self.golpe(plano, t)
        if u is None:
            return
        cx, cy = self.cara_de(camara, plano, t)
        for n, (radio, tono) in enumerate(((760, (66, 92, 240)), (610, (70, 190, 255)))):
            crece = 1 + 0.30 * math.exp(-8 * max(u - n * 0.05, 0)) * math.cos(14 * u)
            crece *= min(1, max(u - n * 0.05, 0) * 9) * self.k * (camara.zoom / self.k) ** 0.5 * 0.72
            azar = random.Random(20 + n)
            a = np.linspace(0, 2 * np.pi, 45)[:-1] + 0.05 * math.sin(int(t * 6) * 2.1 + n)
            r = np.array([radio * (azar.uniform(1.0, 1.22) if i % 2 else 0.70) for i in range(44)]) * crece
            puntos = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
            forma = np.zeros(lienzo.shape[:2], np.uint8)
            cv2.fillPoly(forma, [np.int32(puntos * 16)], 255, cv2.LINE_AA, 4)
            forma = forma.astype(np.float32) / 255
            self.sombra(lienzo, forma, 12 * self.k, 0.45)
            papel = np.float32(tono) * np.roll(self.marco[0][0][..., :1] / 150, 99 * n, 1)
            lienzo += (papel - lienzo) * forma[..., None]

    def copos_de_papel(self, lienzo, camara, t):
        alfa = np.zeros(lienzo.shape[:2], np.uint8)
        for x, y, r, i in self.copos(camara, t, min(self.datos.get("nieve", 0), 60), (3, 60, 18), (9, 230, 78)):
            azar = random.Random(i)
            giro = t * azar.uniform(-2, 2)
            a = np.linspace(0, 2 * np.pi, 8)[:-1] + giro
            radios = [r * azar.uniform(0.8, 1.15) for _ in a]
            cv2.fillPoly(alfa, [np.int32(np.stack([x + radios * np.cos(a), y + radios * np.sin(a)], 1) * 16)], 255, cv2.LINE_AA, 4)
        alfa = alfa.astype(np.float32) / 255
        self.sombra(lienzo, alfa, 6 * self.k, 0.45)
        lienzo += (np.float32([246, 251, 253]) - lienzo) * alfa[..., None]
