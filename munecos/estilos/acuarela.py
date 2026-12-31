"""Acuarela: aguadas con el pigmento acumulado en los bordes, lápiz debajo y un papel que no se mueve."""
import math
import random

import cv2
import numpy as np

from ..personaje import DETALLE
from .base import EscenaConEstilo, pega, ruido, sin_lineas, zonas
from .tebeo import tinta_negra

LAPIZ = np.float32([0.95, 1.02, 1.0])                        # lo que oscurece el lápiz en azul, verde y rojo


def aguada(color, dentro, cuantas, suave, minimo, d, fuerza=1.0, semilla=3, muestra=None):
    """Pigmento de cada punto (0 = papel). Más pigmento = más oscuro: color = papel * exp(-pigmento)."""
    alto, ancho = color.shape[:2]
    limpio = cv2.bilateralFilter(sin_lineas(color, 11 * d | 1), 9, 60, 9)
    mapa, tonos = zonas(limpio, dentro, cuantas, suave, minimo, saturacion=1.35, muestra=muestra)
    liso = tonos[mapa] * 0.68 + cv2.GaussianBlur(limpio, (0, 0), 7 * d) * 0.32          # algo de degradado dentro de cada mancha
    pigmento = -np.log(np.clip(liso * 1.03 + 6, 9, 254) / 255)
    # El agua empuja el pigmento hacia fuera: cada mancha queda con un filo oscuro.
    borde = np.zeros((alto, ancho), np.uint8)
    borde[:, 1:] |= mapa[:, 1:] != mapa[:, :-1]
    borde[1:] |= mapa[1:] != mapa[:-1]
    lejos = cv2.distanceTransform(1 - borde, cv2.DIST_L2, 5)
    a_veces = 0.25 + 1.0 * ruido(alto, ancho, 60 * d, semilla + 4, 2)                   # unos bordes se marcan y otros se funden
    filo = np.exp(-lejos / (2.0 * d)) * 0.62 * a_veces + np.exp(-lejos / (9 * d)) * 0.16
    manchas = 0.60 + 0.80 * ruido(alto, ancho, 120 * d, semilla, 3)
    grumos = 1 + 0.30 * (ruido(alto, ancho, 3.2 * d, semilla + 1, 2) - 0.5)
    # Flores de agua: una gota limpia aparta el pigmento y deja un cerco.
    gota = ruido(alto, ancho, 150 * d, semilla + 9, 3)
    cerco = np.exp(-((gota - 0.66) / 0.012) ** 2) * 0.30 - 0.34 * (gota > 0.66)
    return pigmento * ((manchas * grumos + filo + cv2.GaussianBlur(cerco.astype(np.float32), (0, 0), 1.0 * d)) * fuerza)[..., None]


class Acuarela(EscenaConEstilo):
    nombre = "acuarela"
    por_segundo = 12

    def hornea_muneco(self, color, alfa, pose):
        d = DETALLE
        alto, ancho = alfa.shape
        silueta = cv2.GaussianBlur(alfa, (0, 0), 2.6 * d).astype(np.float32) / 255
        ondas = (ruido(alto, ancho, 26 * d, 12, 2) - 0.5) * 0.42                      # la mancha no respeta del todo el dibujo
        dentro = silueta + ondas > 0.5
        pigmento = aguada(color, dentro, 12, 2.6 * d, 420 * d * d, d, 0.95, muestra=getattr(pose, "muestra", None))
        hondo = cv2.distanceTransform(dentro.astype(np.uint8), cv2.DIST_L2, 5)
        pigmento *= (1 + 0.75 * np.exp(-hondo / (2.2 * d)) + 0.18 * np.exp(-hondo / (10 * d)))[..., None]
        pigmento *= np.clip(hondo / (1.3 * d), 0, 1)[..., None]
        lapiz = tinta_negra(color, None, 9 * d | 1, 0.75 * d, 24)
        lapiz = cv2.warpAffine(lapiz, np.float32([[1, 0, 1.6 * d], [0, 1, -1.2 * d]]), (ancho, alto))
        lapiz *= (alfa > 20) * (0.62 + 0.55 * ruido(alto, ancho, 2.2 * d, 6))
        pigmento += (lapiz * 1.0)[..., None] * LAPIZ
        fuera = cv2.distanceTransform((~dentro).astype(np.uint8), cv2.DIST_L2, 5)
        margen = (4.5 + 7 * ruido(alto, ancho, 40 * d, 15, 2)) * d                     # papel en blanco alrededor del muñeco
        return (255 * np.exp(-pigmento)).clip(0, 255).astype(np.uint8), (np.clip((margen - fuera) / (1.5 * d), 0, 1) * 255).astype(np.uint8)

    def hornea_capa(self, color, alfa, i):
        color = cv2.resize(color, None, fx=1.4, fy=1.4, interpolation=cv2.INTER_CUBIC)
        dentro = np.ones(color.shape[:2], bool)
        if alfa is not None:
            alfa = cv2.resize(alfa, color.shape[1::-1], interpolation=cv2.INTER_LINEAR)
            dentro = alfa > 127
        pigmento = aguada(color, dentro, 9 if alfa is None else 6, 5, 2600, 2, 0.80, 30 + i)
        lapiz = tinta_negra(color, None, 11, 1.0, 26) * (0.4 + 0.6 * ruido(*color.shape[:2], 5, 6))
        pigmento += (lapiz * (0.55 if alfa is None else 0.7))[..., None] * LAPIZ
        if alfa is not None:
            hondo = cv2.distanceTransform(dentro.astype(np.uint8), cv2.DIST_L2, 5)
            pigmento *= (1 + 0.7 * np.exp(-hondo / 4))[..., None]
            alfa = cv2.GaussianBlur((dentro * 255).astype(np.uint8), (0, 0), 1.4)
        return (255 * np.exp(-pigmento)).clip(0, 255).astype(np.uint8), alfa

    def retoca_cara(self, p):
        c = p.cara
        c["tinta"], c["sombra_ojo"] = "#3A2F38", "#9FB2D8"
        c["linea"] = c.get("linea", 4) * 0.85

    def prepara_estilo(self):
        ancho, alto = self.tamano
        k = self.k
        bultos = ruido(alto, ancho, 7 * k, 1, 2) * 0.6 + ruido(alto, ancho, 3.4 * k, 2) * 0.4
        relieve = cv2.GaussianBlur(bultos, (0, 0), 0.8 * k)
        luz = relieve - cv2.warpAffine(relieve, np.float32([[1, 0, 1.6 * k], [0, 1, 1.6 * k]]), (ancho, alto), borderMode=cv2.BORDER_REFLECT)
        self.papel = (np.float32([236, 246, 252]) * (1 + 0.16 * luz + 0.03 * (ruido(alto, ancho, 300 * k, 3) - 0.5))[..., None])
        self.valles = (1 + 0.50 * (0.5 - relieve))[..., None]                         # en los hoyos del papel se queda más color
        # Dos campos de viento: mezclados en círculo dan un vaivén sin principio ni fin.
        pequeno = (alto // 8, ancho // 8)
        self.viento = [ruido(*pequeno, 24 * k, 60 + i, 2) * 2 - 1 for i in range(4)]
        yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
        self.xx, self.yy = xx, yy
        cerca = np.minimum(np.minimum(xx, ancho - xx), np.minimum(yy, alto - yy)) / k
        self.hoja = cerca + 120 * (ruido(alto, ancho, 150 * k, 70, 4) - 0.5) + 16 * (ruido(alto, ancho, 9 * k, 71, 2) - 0.5)
        self.brocha = ruido(alto, ancho, 210 * k, 72, 4)

    def compone(self, camara, plano, t):
        ancho, alto = self.tamano
        k = self.k
        u = t - plano["inicio"]
        lento = math.floor(t * 8 + 1e-3) / 8                 # el agua se mueve a saltitos, como en papel mojado
        a = lento * 2.1
        c, s = math.cos(a), math.sin(a)
        grande = lambda v: cv2.resize(v, (ancho, alto), interpolation=cv2.INTER_CUBIC)
        dx, dy = grande(self.viento[0] * c + self.viento[1] * s), grande(self.viento[2] * c - self.viento[3] * s)
        fondo, aire = None, np.ones((alto, ancho, 1), np.float32)
        golpe = self.golpe(plano, t)
        for tipo, nombre, capa, factor in self.capas_sueltas(camara, plano, t):
            if tipo != "muneco":                             # el muñeco no tiembla: su borde blanco parpadearía
                capa = cv2.remap(capa, self.xx + dx * 5 * k, self.yy + dy * 5 * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if tipo == "fondo":
                fondo = capa
                continue
            if tipo == "muneco" and aire is not None:
                self.moja(fondo, u, golpe, camara, plano, t, dx)
                self.nieve(fondo, camara, t)
                aire = None
            if tipo == "capa" and factor > 1:                # lo de delante, solo dentro de la mancha
                capa *= self.pintado[..., None]
            pega(fondo, capa)
        if aire is not None:
            self.moja(fondo, u, golpe, camara, plano, t, dx)
        for f in self.franjas():                             # por franjas: a pantalla entera se iría la memoria
            pigmento = -np.log(np.clip(fondo[f], 4, 255) / 255)
            pigmento *= self.valles[f] * (1 + 0.10 * dy[f][..., None])
            fondo[f] = self.papel[f] * np.exp(-pigmento)
        return fondo

    def franjas(self, filas=120):
        return [slice(y, min(y + filas, self.tamano[1])) for y in range(0, self.tamano[1], filas)]

    def moja(self, fondo, u, golpe, camara, plano, t, dx):
        """La aguada del fondo no llega al borde del papel. Al empezar el plano se extiende desde el centro."""
        ancho, alto = self.tamano
        k = self.k
        cx, cy = self.cara_de(camara, plano, t)
        llega = 260 + 2300 * min(u / 0.8, 1) ** 1.6
        self.pintado = np.empty((alto, ancho), np.float32)
        gotas = None if golpe is None else self.gotas(golpe, cx, cy)
        for f in self.franjas():
            r = np.hypot((self.xx[f] - cx) / 1.25, self.yy[f] - cy) / k
            campo = np.minimum((self.hoja[f] - 74) / 1.0, (llega - r + 420 * (self.brocha[f] - 0.5)) * 0.35) + dx[f] * 2
            self.pintado[f] = np.clip(campo / 3 + 0.5, 0, 1)
            filo = np.exp(-np.abs(campo - 5) / 4.5) * 0.50 * (campo > -3)
            if golpe is not None:
                self.salpica(fondo[f], golpe, f, r, cx, cy, dx[f], gotas[f])
            pigmento = -np.log(np.clip(fondo[f], 4, 255) / 255)
            pigmento *= (self.pintado[f] * (1 + filo * 1.6))[..., None]
            fondo[f] = 255 * np.exp(-pigmento)

    def gotas(self, u, cx, cy):
        """Las salpicaduras sueltas alrededor de la mancha."""
        k, radio = self.k, self.radio(u)
        gotas = np.zeros(self.tamano[::-1], np.uint8)
        azar = random.Random(4)
        for _ in range(46):
            a, lejos, g = azar.random() * 6.28, azar.uniform(0.95, 1.5) * radio * k, azar.uniform(3, 15) ** 1.1 * k
            cv2.circle(gotas, (int((cx + 1.2 * lejos * math.cos(a)) * 8), int((cy + lejos * math.sin(a)) * 8)), int(g * 8), 255, -1, cv2.LINE_AA, 3)
        return gotas

    @staticmethod
    def radio(u):
        return 760 * (1 - math.exp(-9 * u)) + 40 * u

    def salpica(self, fondo, u, f, r, cx, cy, dx, gotas):
        """El grito: una mancha roja que revienta por detrás y se corre."""
        angulo = np.arctan2(self.yy[f] - cy, self.xx[f] - cx)
        picos = 120 * np.sin(angulo * 9 + 1.3) * np.sin(angulo * 4 + 0.4) + 70 * np.sin(angulo * 23)
        campo = self.radio(u) - r + picos * min(u * 6, 1) + 300 * (self.brocha[f] - 0.5) + dx * 5
        dentro = np.clip(campo / 5 + 0.5, 0, 1)
        filo = np.exp(-np.abs(campo - 7) / 7) * 0.85 * (campo > -3)
        nubes = 0.45 + 0.75 * self.brocha[::-1, ::-1][f]
        calor = np.clip(campo / 620, 0, 1)[..., None]
        tinte = np.float32([1.05, 0.95, 0.10]) * (1 - calor) + np.float32([1.10, 0.30, 0.02]) * calor         # rojo fuera, amarillo dentro
        dentro = np.maximum(dentro, gotas.astype(np.float32) / 255)
        fondo *= 1 - 0.85 * dentro[..., None]
        fondo += 0.85 * dentro[..., None] * 255 * np.exp(-tinte * (nubes + filo)[..., None])

    def nieve(self, fondo, camara, t):
        """Gotas de témpera blanca."""
        capa = np.zeros(fondo.shape[:2], np.uint8)
        for x, y, r, i in self.copos(camara, t, min(self.datos.get("nieve", 0), 70), (2.6, 60, 18), (9, 230, 78)):
            cv2.ellipse(capa, (int(x * 8), int(y * 8)), (int(r * 8), int(r * 6.6)), i * 37, 0, 360, 235, -1, cv2.LINE_AA, 3)
        capa = cv2.GaussianBlur(capa, (0, 0), 0.9 * self.k).astype(np.float32)[..., None] / 255
        fondo += (254 - fondo) * capa
