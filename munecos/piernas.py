"""Andar de verdad: el pie que pisa se queda clavado en el suelo y el cuerpo pasa por encima.

El cuerpo va siempre en el punto medio entre los dos pies, así que nunca resbala.
Las piernas salen de un solo dibujo recto, que se dobla por la rodilla.
"""
import math

import numpy as np

from .camara import pega_dibujo
from .util import mezcla, suave


class Paseo:
    """Va de x_inicial a x_final entre dos momentos, con un número de pasos."""

    def __init__(self, empieza, dura, x_inicial, x_final, pasos):
        self.empieza, self.acaba = empieza, empieza + dura
        self.dura_paso = dura / pasos
        # El primer paso y el último son medios pasos: así arranca y frena sin brusquedad.
        zancada = (x_final - x_inicial) / (pasos - 1)
        self.pasos = pasos
        # Dónde está cada pie antes y después de cada paso. El último junta los pies.
        pies = [x_inicial, x_inicial]
        self.antes, self.despues = [], []
        for i in range(pasos):
            self.antes.append(tuple(pies))
            pies[i % 2] = x_inicial + zancada * min(i + 1, pasos - 1)
            self.despues.append(tuple(pies))
        self.sentido = 1 if x_final >= x_inicial else -1

    def pisadas(self):
        """(momento, pie, x) de cada vez que un pie toca el suelo: sirve para sonido y huellas."""
        return [(self.empieza + (i + 1) * self.dura_paso, i % 2, self.despues[i][i % 2]) for i in range(self.pasos)]

    def estado(self, t):
        """Devuelve x del cuerpo, cuánto sube y los dos pies: (x, altura, giro en grados)."""
        s = min(max((t - self.empieza) / self.dura_paso, 0), self.pasos - 1e-6)
        i, u = int(s), s - int(s)
        movil = i % 2
        avance = mezcla(u, suave(u), 0.35)
        pies = []
        for pie in (0, 1):
            x = mezcla(self.antes[i][pie], self.despues[i][pie], avance if pie == movil else 0)
            if pie == movil:
                # Despega de puntera, pasa en alto y aterriza de talón.
                giro = 28 * math.sin(math.pi * min(u / 0.45, 1)) if u < 0.45 else -18 * math.sin(math.pi * (u - 0.45) / 0.55)
                pies.append((x, math.sin(math.pi * u), giro))
            else:
                pies.append((x, 0.0, 0.0))
        return (pies[0][0] + pies[1][0]) / 2, math.sin(math.pi * u), pies


class PiernaDibujada:
    """Una pierna suelta (pantalón recto y bota) que se dobla siguiendo la rodilla."""

    def __init__(self, imagen, medidas):
        self.arriba, self.tobillo = np.array(medidas["arriba"], float), np.array(medidas["tobillo"], float)
        imagen = imagen.astype(np.float32)
        corte = int(self.tobillo[1])
        self.bota = imagen.copy()
        self.bota[:corte - 14] = 0
        self.tiras = []
        filas = np.linspace(self.arriba[1], corte, 33)
        for a, b in zip(filas, filas[1:]):
            tira = imagen[int(a):int(b) + 34]                # se pisan bastante para que no haya rendijas
            self.tiras.append((tira, a, b))

    def dibuja(self, lienzo, cadera, rodilla, tobillo, k, giro, sentido, luz):
        camino = _curva_suave(cadera, rodilla, tobillo, len(self.tiras) + 1)
        c, s = math.cos(giro), math.sin(giro)
        for (tira, a, b), p, q in zip(self.tiras, camino, camino[1:]):
            eje = (q - p) / max(b - a, 1e-6)
            largo = max(float(np.hypot(*eje)), 1e-6)
            de_lado = np.array([eje[1], -eje[0]]) / largo * k * sentido
            pega_dibujo(lienzo, tira, np.float32([[de_lado[0], eje[0], p[0] - de_lado[0] * self.arriba[0]],
                                                  [de_lado[1], eje[1], p[1] - de_lado[1] * self.arriba[0]]]), luz)
        x, y = self.tobillo
        pega_dibujo(lienzo, self.bota, np.float32([[c * k * sentido, -s * k, tobillo[0] - c * k * sentido * x + s * k * y],
                                                   [s * k * sentido, c * k, tobillo[1] - s * k * sentido * x - c * k * y]]), luz)


def dibuja_piernas(lienzo, camara, medidas, dibujo, escala, x, suelo, sube, pies, sentido):
    """medidas: apartado "piernas" del personaje. pies: [(x, altura 0-1, giro), ...] en el mundo."""
    k = escala * camara.zoom
    alto_bota = (medidas["suela"] - medidas["tobillo"][1]) * medidas["escala"]
    for pie in (1, 0):                                       # primero la pierna del fondo
        lejos = pie == 1
        lado = medidas["separacion"] / 2 * escala * (sentido if lejos else -sentido)
        fondo = medidas.get("fondo", 8) * escala if lejos else 0
        px, altura, giro = pies[pie]
        tobillo = np.array(camara.punto(px + lado, suelo - fondo - (altura * medidas["levanta"] + alto_bota) * escala))
        cadera = np.array(camara.punto(x + lado * 0.8, suelo - medidas["cadera"] * escala - sube))
        rodilla, tobillo = _rodilla(cadera, tobillo, medidas["largo"] * k / 2, sentido)
        dibujo.dibuja(lienzo, cadera, rodilla, tobillo, k * medidas["escala"], math.radians(giro) * sentido, sentido,
                      0.72 if lejos else 1.0)


def _rodilla(cadera, tobillo, hueso, sentido):
    """Dos huesos iguales: calcula dónde cae la rodilla para que el pie llegue a su sitio."""
    d = tobillo - cadera
    largo = max(float(np.hypot(*d)), 1e-3)
    if largo > hueso * 1.999:                                # no llega: el talón se despega un poco
        tobillo = cadera + d / largo * hueso * 1.999
        d, largo = tobillo - cadera, hueso * 1.999
    dobla = math.sqrt(max(hueso * hueso - largo * largo / 4, 0))
    normal = np.array([d[1], -d[0]]) / largo * sentido       # la rodilla va siempre hacia delante
    return cadera + d / 2 + normal * dobla, tobillo


def _curva_suave(a, b, c, n=14):
    t = np.linspace(0, 1, n)[:, None]
    control = 2 * b - (a + c) / 2
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * control + t * t * c
