"""Bordado: cada zona de color se rellena con puntadas en su dirección y brilla como el hilo."""
import math
import random

import cv2
import numpy as np

from ..personaje import DETALLE
from .base import EscenaConEstilo, mueve, pega, ruido, sin_lineas, zonas
from .tebeo import tinta_negra


def puntadas(alto, ancho, angulo, grueso, largo, semilla, zona=None):
    """Hilos paralelos con luz de arriba a la izquierda. Devuelve cuánto brilla cada punto (media cercana a 1)."""
    y0, x0 = zona if zona else (0, 0)
    yy, xx = np.mgrid[y0:y0 + alto, x0:x0 + ancho].astype(np.float32)
    c, s = math.cos(angulo), math.sin(angulo)
    a_lo_largo, de_lado = xx * c + yy * s, -xx * s + yy * c
    de_lado = de_lado + np.sin(a_lo_largo / (largo * 1.3) + semilla) * grueso * 0.22      # nadie borda recto del todo
    fila = np.floor(de_lado / grueso).astype(np.int32)
    v = de_lado / grueso - fila
    tabla = np.random.default_rng(semilla).random(4096).astype(np.float32)
    corre = a_lo_largo / largo + tabla[fila & 4095] * 3
    puntada = np.floor(corre).astype(np.int32)
    w = corre - puntada
    suerte = tabla[(fila * 57 + puntada * 131) & 4095]
    redondo = 1 - (2 * v - 1) ** 2
    lado = (2 * v - 1) * (s * 0.55 - c * 0.85)               # la cara del hilo que mira a la luz
    punta = np.clip(np.minimum(w, 1 - w) * largo / (grueso * 0.75), 0, 1)
    hebra = np.sin((a_lo_largo * 0.9 + v * grueso * 1.6) * 2 * np.pi / (grueso * 1.15))    # el hilo está retorcido
    brillo = np.exp(-((w - 0.5) / 0.23) ** 2) * redondo ** 3
    luz = 0.50 + 0.46 * redondo ** 0.7 + 0.20 * lado * redondo + 0.035 * hebra
    return luz * (0.60 + 0.40 * punta) * (0.91 + 0.18 * suerte) + 0.20 * brillo


def borda(color, dentro, cuantas, suave, minimo, linea, grueso, largo, inclina=None, saturacion=1.3, muestra=None):
    """Rellena de puntadas cada zona, siguiendo hacia dónde van los trazos del dibujo."""
    limpio = cv2.bilateralFilter(sin_lineas(color, linea), 9, 50, 9)
    mapa, tonos = zonas(limpio, dentro, cuantas, suave, minimo, saturacion=saturacion, muestra=muestra)
    gris = cv2.GaussianBlur(cv2.cvtColor(color, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), linea * 0.25)
    gx, gy = cv2.Sobel(gris, cv2.CV_32F, 1, 0), cv2.Sobel(gris, cv2.CV_32F, 0, 1)
    salida = np.zeros(color.shape, np.float32)
    n = 0
    for i in range(cuantas):
        _, grupos, datos, _ = cv2.connectedComponentsWithStats(((mapa == i) & dentro).astype(np.uint8), connectivity=4)
        for g in range(1, len(datos)):
            x, y, w, h, area = datos[g]
            caja = (slice(y, y + h), slice(x, x + w))
            m = grupos[caja] == g
            a, b = gx[caja][m], gy[caja][m]
            angulo = 0.5 * math.atan2(2 * float((a * b).sum()), float((a * a - b * b).sum())) + math.pi / 2
            if inclina is not None:                          # en los fondos, casi todo tumbado
                angulo = inclina + 0.30 * math.sin(angulo * 2 + n)
            n += 1
            hilo = puntadas(h, w, angulo + 0.1 * math.sin(n * 1.7), grueso, largo, 11 + n, (y, x))
            salida[caja][m] = (tonos[i] * hilo[..., None])[m]
    borde = np.zeros(mapa.shape, np.uint8)
    borde[:, 1:] |= mapa[:, 1:] != mapa[:, :-1]
    borde[1:] |= mapa[1:] != mapa[:-1]
    lejos = cv2.distanceTransform(1 - borde, cv2.DIST_L2, 5)
    return salida * (1 - 0.34 * np.exp(-lejos / (grueso * 0.38)))[..., None]              # donde acaba un color, la aguja hunde el hilo


def cordon(distancia, ancho, tono, paso):
    """Un cordón que sigue un contorno. distancia: 0 en un lado y 'ancho' en el otro."""
    v = np.clip(distancia / ancho, 0, 1)
    gx, gy = cv2.Sobel(cv2.GaussianBlur(distancia, (0, 0), ancho * 0.5), cv2.CV_32F, 1, 0), cv2.Sobel(cv2.GaussianBlur(distancia, (0, 0), ancho * 0.5), cv2.CV_32F, 0, 1)
    largo = np.maximum(np.hypot(gx, gy), 1e-3)
    nx, ny = gx / largo, gy / largo
    yy, xx = np.mgrid[0:distancia.shape[0], 0:distancia.shape[1]].astype(np.float32)
    vuelta = 0.5 + 0.5 * np.sin(((-ny + 0.0) * xx + nx * yy) * 0 + (xx * 0.8 + yy * 0.6) * 2 * np.pi / paso + v * 2.4)
    luz = 0.52 + 0.50 * (1 - (2 * v - 1) ** 2) + 0.24 * (vuelta - 0.5) - 0.16 * (2 * v - 1) * (nx * 0.6 + ny * 0.8)
    return np.float32(tono) * luz[..., None]


class Bordado(EscenaConEstilo):
    nombre = "bordado"
    por_segundo = 12

    def hornea_muneco(self, color, alfa, pose):
        d = DETALLE
        silueta = (cv2.GaussianBlur(alfa, (0, 0), 3.0 * d) > 127).astype(np.uint8)
        adentro = cv2.erode(silueta, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (6 * d + 1, 6 * d + 1))) > 0
        salida = borda(color, adentro, 12, 2.4 * d, 460 * d * d, 11 * d | 1, 5.2 * d, 30 * d, muestra=getattr(pose, "muestra", None))
        # Las líneas del dibujo, a punto atrás con hilo oscuro.
        linea = tinta_negra(color, alfa, 11 * d | 1, 1.7 * d, 34)
        yy, xx = np.mgrid[0:alfa.shape[0], 0:alfa.shape[1]].astype(np.float32)
        pespunte = 0.80 + 0.35 * np.sin((xx * 0.86 + yy * 0.62) * 2 * np.pi / (4.4 * d))
        alto_hilo = cv2.GaussianBlur(linea, (0, 0), 1.6 * d)
        luz = np.clip(0.75 + 2.4 * (alto_hilo - mueve(alto_hilo, 1.5 * d, 1.5 * d)), 0.45, 2.0) * pespunte
        sombra = cv2.GaussianBlur(mueve(linea, 2 * d, 2.5 * d), (0, 0), 1.6 * d) * 0.40
        salida *= 1 - sombra[..., None]
        salida = salida * (1 - linea[..., None]) + (np.float32([62, 44, 58]) * luz[..., None]) * linea[..., None]
        fuera = cv2.distanceTransform(1 - adentro.astype(np.uint8), cv2.DIST_L2, 5)
        ancho = 9.0 * d
        borde = np.clip(fuera / 1.5, 0, 1)[..., None]
        salida = salida * (1 - borde) + cordon(fuera, ancho, (206, 226, 240), 5.4 * d) * borde
        return salida.clip(0, 255).astype(np.uint8), (cv2.GaussianBlur(np.clip(ancho - fuera, 0, 1), (0, 0), 0.8) * 255).astype(np.uint8)

    def hornea_capa(self, color, alfa, i):
        color = cv2.resize(color, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        if alfa is None:
            salida = borda(color, np.ones(color.shape[:2], bool), 11, 6, 3000, 11, 11, 86, 0.0, 1.1)
            salida += (np.float32([226, 208, 214]) - salida) * 0.22                # lo de lejos, con hilo más pálido
            return salida.clip(0, 255).astype(np.uint8), None
        alfa = cv2.resize(alfa, color.shape[1::-1], interpolation=cv2.INTER_LINEAR)
        dentro = cv2.GaussianBlur(alfa, (0, 0), 4) > 127
        ancha = color.shape[1] > color.shape[0] * 1.6
        salida = borda(color, dentro, 6, 5, 1500, 9, 10, 74 if ancha else 44, 0.05 if ancha else None, 1.15)
        fuera = cv2.distanceTransform((~dentro).astype(np.uint8), cv2.DIST_L2, 5)
        borde = np.clip(fuera / 1.5, 0, 1)[..., None]
        salida = salida * (1 - borde) + cordon(fuera, 12, (214, 222, 236), 11) * borde
        return salida.clip(0, 255).astype(np.uint8), (cv2.GaussianBlur(np.clip(12 - fuera, 0, 1), (0, 0), 0.9) * 255).astype(np.uint8)

    def retoca_cara(self, p):
        c = p.cara
        c["linea"] = c.get("linea", 4) * 1.5
        c["tinta"], c["sombra_ojo"] = "#140E18", "#D5D2E2"
        c["ojos"] = [dict(o, pupila=o["pupila"] * 1.2) for o in c["ojos"]]
        c["_antes"], c["_despues"] = self.hunde_ojos, self.cose_cara

    def hunde_ojos(self, dibujo, cara):
        self._antes = {}
        for nombre, (x0, y0, x1, y1) in _zonas_de_cara(cara, dibujo.shape).items():
            self._antes[nombre] = dibujo[y0:y1, x0:x1].copy()

    def cose_cara(self, dibujo, cara):
        """Lo que se acaba de pintar (ojos, cejas, boca) también se convierte en hilo."""
        d = DETALLE
        for nombre, (x0, y0, x1, y1) in _zonas_de_cara(cara, dibujo.shape).items():
            nuevo = dibujo[y0:y1, x0:x1].astype(np.float32)
            cambia = np.clip((np.abs(nuevo - self._antes[nombre]).max(2) - 10) / 14, 0, 1)
            cambia = cv2.GaussianBlur(cambia, (0, 0), 0.8)
            if nombre[0] == "o":                             # todo el ojo cuenta como cosido, aunque su blanco se parezca al hilo de debajo
                (x, y), (rx, ry) = (np.array(cara["ojos"][int(nombre[3:])][q]) * d for q in ("centro", "radio"))
                entero = np.zeros(cambia.shape, np.uint8)
                cv2.ellipse(entero, (round(x - x0), round(y - y0)), (round(rx), round(ry)), 0, 0, 360, 255, -1, cv2.LINE_AA)
                cambia = np.maximum(cambia, entero.astype(np.float32) / 255)
            alto_, ancho_ = -(-(y1 - y0) // 128) * 128, -(-(x1 - x0) // 128) * 128
            clave = nombre[0], alto_, ancho_
            if clave not in self.hilos:
                self.hilos[clave] = puntadas(alto_, ancho_, math.pi / 2 + 0.06 if nombre[0] == "o" else 0.05, 3.6 * d, 46 * d, 5)
            hilo = 1 + (self.hilos[clave][:y1 - y0, :x1 - x0] - 0.92) * 0.62
            if nombre[0] == "o":                             # los ojos, lisos como un botón: la mirada tiene que verse limpia
                (_, y), (_, ry) = cara["ojos"][int(nombre[3:])]["centro"], cara["ojos"][int(nombre[3:])]["radio"]
                hilo = hilo.copy()
                hilo[max(int((y - ry * 1.12) * d) - y0, 0):] = 1
            alto = cv2.GaussianBlur(cambia, (0, 0), 2.0 * d)
            relieve = np.clip(1 + 0.75 * (alto - mueve(alto, 2 * d, 2.4 * d)), 0.7, 1.35)
            sombra = cv2.GaussianBlur(mueve(cambia, 2.5 * d, 3.5 * d), (0, 0), 2.2 * d) * (1 - cambia) * 0.38
            nuevo *= ((1 + (hilo * relieve - 1) * cambia) * (1 - sombra))[..., None]
            dibujo[y0:y1, x0:x1] = nuevo.clip(0, 255)

    def prepara_estilo(self):
        ancho, alto = self.tamano
        k = self.k
        self.hilos = {}
        yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32) / k
        # Lino: hilos que pasan por encima y por debajo.
        p = 7.0
        fx, fy = np.floor(xx / p), np.floor(yy / p)
        encima = (fx + fy) % 2
        cx, cy = 1 - (2 * (xx / p - fx) - 1) ** 2, 1 - (2 * (yy / p - fy) - 1) ** 2
        tono = np.where(encima > 0, cx, cy) ** 0.6
        nudos = 1 + 0.10 * (ruido(alto, ancho, 40 * k, 3, 3) - 0.5)
        self.lino = np.float32([196, 216, 226]) * ((0.70 + 0.33 * tono) * nudos)[..., None]
        borde = np.minimum(np.minimum(xx, 1920 - xx), np.minimum(yy, 1080 - yy))
        self.marco = np.clip((58 - borde) * k + 0.5, 0, 1)
        # Pespunte rojo alrededor.
        self.pespunte = np.zeros((alto, ancho), np.float32)
        lados = [((34, 34), (1886, 34)), ((1886, 34), (1886, 1046)), ((1886, 1046), (34, 1046)), ((34, 1046), (34, 34))]
        for (x0, y0), (x1, y1) in lados:
            n = round(math.hypot(x1 - x0, y1 - y0) / 46)
            for i in range(n):
                a, b = (i + 0.14) / n, (i + 0.80) / n
                q = [(int((x0 + (x1 - x0) * w) * k * 8), int((y0 + (y1 - y0) * w) * k * 8)) for w in (a, b)]
                cv2.line(self.pespunte, q[0], q[1], 1.0, max(2, round(11 * k)), cv2.LINE_AA, 3)

    def compone(self, camara, plano, t):
        lienzo, k = None, self.k
        golpe = self.golpe(plano, t)
        for tipo, nombre, capa, factor in self.capas_sueltas(camara, plano, t):
            if tipo == "fondo":
                lienzo = capa
                if golpe is not None:
                    self.rayos(lienzo, camara, plano, t, golpe)
                self.nieve(lienzo, camara, t)
                continue
            self.sombra(lienzo, capa[..., 3], (11 if tipo == "muneco" else 7) * k)
            pega(lienzo, capa)
        self.sombra(lienzo, self.marco, 9 * k)
        lienzo += (self.lino - lienzo) * self.marco[..., None]
        self.sombra(lienzo, self.pespunte, 4 * k)
        alto = cv2.GaussianBlur(self.pespunte, (0, 0), 2.6 * k)
        luz = np.clip(0.86 + 1.3 * (alto - mueve(alto, 2 * k, 2.4 * k)), 0.5, 1.6)
        lienzo += (np.float32([58, 52, 206]) * luz[..., None] - lienzo) * self.pespunte[..., None]
        return lienzo

    def sombra(self, lienzo, alfa, hueco):
        pequena = cv2.resize(alfa, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        m = cv2.GaussianBlur(mueve(pequena, hueco * 0.45, hueco * 0.6), (0, 0), hueco * 0.32 + 0.3)
        lienzo *= 1 - cv2.resize(m, lienzo.shape[1::-1])[..., None] * np.float32([0.42, 0.52, 0.55])

    def rayos(self, lienzo, camara, plano, t, u):
        """El grito: puntadas largas de colores que salen de la cabeza, una detrás de otra."""
        k = self.k
        cx, cy = self.cara_de(camara, plano, t)
        azar = random.Random(6)
        forma, tono = np.zeros(lienzo.shape[:2], np.float32), np.zeros_like(lienzo)
        for i in range(64):
            a = i / 64 * 2 * math.pi + azar.uniform(-0.02, 0.02)
            color = [(52, 60, 226), (60, 190, 250), (236, 244, 250)][i % 3]
            for j in range(4):
                sale = u * 13 - j * 1.0 - azar.random() * 0.8
                if sale <= 0:
                    continue
                d0 = 330 + j * 215 + (i % 2) * 70
                d1 = d0 + 176 * min(sale, 1)
                q = [(int((cx + 1.25 * d * k * math.cos(a)) * 8), int((cy + d * k * math.sin(a)) * 8)) for d in (d0, d1)]
                cv2.line(forma, q[0], q[1], 1.0, max(2, round(15 * k)), cv2.LINE_AA, 3)
                cv2.line(tono, q[0], q[1], tuple(map(float, color)), max(2, round(19 * k)), cv2.LINE_8, 3)
        self.sombra(lienzo, forma, 6 * k)
        alto = cv2.GaussianBlur(forma, (0, 0), 3.4 * k)
        luz = np.clip(0.86 + 1.2 * (alto - mueve(alto, 2.4 * k, 3 * k)), 0.5, 1.7)
        lienzo += (tono * luz[..., None] - lienzo) * forma[..., None]

    def nieve(self, lienzo, camara, t):
        """Copos a punto de cruz."""
        forma = np.zeros(lienzo.shape[:2], np.float32)
        for x, y, r, i in self.copos(camara, t, min(self.datos.get("nieve", 0), 54), (5, 60, 18), (12, 230, 78)):
            for sx in (1, -1):
                cv2.line(forma, (int((x - r) * 8), int((y - r * sx) * 8)), (int((x + r) * 8), int((y + r * sx) * 8)), 1.0, max(1, round(5 * self.k)), cv2.LINE_AA, 3)
        self.sombra(lienzo, forma, 3.5 * self.k)
        lienzo += (np.float32([246, 250, 252]) - lienzo) * forma[..., None]


def _zonas_de_cara(cara, medida):
    """Recuadros (en píxeles del dibujo) de cada ojo con su ceja y de la boca."""
    d, zonas_ = DETALLE, {}
    for i, ojo in enumerate(cara["ojos"]):
        (x, y), (rx, ry) = ojo["centro"], ojo["radio"]
        zonas_[f"ojo{i}"] = x - rx - 14, y - ry * 2.3 - 26, x + rx + 14, y + ry + 16
    (x, y), w = cara["boca"]["centro"], cara["boca"]["ancho"]
    zonas_["boca"] = x - w * 0.75, y - w * 0.4, x + w * 0.75, y + w * 0.7
    return {n: (max(int(a * d), 0), max(int(b * d), 0), min(int(c * d), medida[1]), min(int(e * d), medida[0])) for n, (a, b, c, e) in zonas_.items()}
