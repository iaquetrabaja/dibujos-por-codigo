"""Videojuego antiguo: 320 x 180 píxeles de verdad, paleta corta, tramado y caja de diálogo."""
import math
import random

import cv2
import numpy as np

from ..personaje import DETALLE
from .base import EscenaConEstilo, sin_lineas, zonas
from .tebeo import _parte, tinta_negra

ANCHO, ALTO = 320, 180
TINTA = np.uint8([44, 20, 26])                               # azul, verde, rojo
CAJA, CAJA_LUZ, CREMA, AMARILLO = (92, 36, 30), (206, 150, 96), (226, 244, 255), (70, 214, 255)
TRAMA = (np.uint8([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16 - 0.5

# Letra de 5 x 7 puntos. Cada letra son 5 columnas en hexadecimal; el bit más bajo es el punto de arriba.
_LETRA = ("0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649552250 0005030000 001C224100 0041221C00 "
          "082A1C2A08 08083E0808 0050300000 0808080808 0060600000 2010080402 3E5149453E 00427F4000 4261514946 2141454B31 "
          "1814127F10 2745454539 3C4A494930 0171090503 3649494936 064949291E 0036360000 0056360000 0008142241 1414141414 "
          "4122140800 0201510906 324979413E 7E1111117E 7F49494936 3E41414122 7F4141221C 7F49494941 7F09090101 3E41415132 "
          "7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F0204027F 7F0408107F 3E4141413E 7F09090906 3E4151215E "
          "7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 7F2018207F 6314081463 0304780403 6151494543 007F414100 "
          "0204081020 0041417F00 0402010204 4040404040 0001020400 2054545478 7F48444438 3844444420 384444487F 3854545418 "
          "087E090102 18A4A4A47C 7F08040478 00447D4000 2040443D00 007F102844 00417F4000 7C04180478 7C08040478 3844444438 "
          "FC24242418 182424FC80 7C08040408 4854545420 043F444020 3C4040207C 1C2040201C 3C4030403C 4428102844 1CA0A0A07C "
          "4464544C44").split()
LETRA = {chr(32 + i): [int(c[j:j + 2], 16) for j in range(0, 10, 2)] for i, c in enumerate(_LETRA)}
LETRA["¡"], LETRA["¿"] = [0, 0, 0xF4, 0, 0], [0x60, 0x90, 0x8A, 0x80, 0x40]
ACENTOS = {"á": "a'", "é": "e'", "í": "i'", "ó": "o'", "ú": "u'", "ñ": "n~", "ü": "u:", "Á": "A'", "É": "E'", "Í": "I'", "Ó": "O'", "Ú": "U'", "Ñ": "N~", "Ü": "U:"}
MARCAS = {"'": [(3, 0), (2, 1)], "~": [(0, 1), (1, 0), (2, 1), (3, 0)], ":": [(1, 0), (3, 0)]}


def escribe(lienzo, texto, x, y, tono, sombra=None, doble=1):
    """Pone letras de píxel. Devuelve dónde acaba."""
    for letra in texto:
        base, marca = (ACENTOS[letra][0], ACENTOS[letra][1]) if letra in ACENTOS else (letra, None)
        puntos = [(i, j) for i, col in enumerate(LETRA.get(base, LETRA["?"])) for j in range(8) if col >> j & 1]
        if base == "i" and marca:
            puntos = [p for p in puntos if p[1] > 1]
        if marca:
            puntos += [(i, j - (0 if base.islower() else 3)) for i, j in MARCAS[marca]]
        for dx, dy, color in (((1, 1, sombra),) if sombra is not None else ()) + ((0, 0, tono),):
            for i, j in puntos:
                px, py = x + i * doble + dx * doble, y + j * doble + dy * doble
                if 0 <= px < ANCHO and 0 <= py < ALTO:
                    lienzo[max(py, 0):py + doble, max(px, 0):px + doble] = color
        x += (4 if letra in ".,:;!¡'" else 6) * doble
    return x


def largo(texto, doble=1):
    return sum(4 if c in ".,:;!¡'" else 6 for c in texto) * doble


class Pixel(EscenaConEstilo):
    nombre = "pixel"
    por_segundo, camara_por_segundo = 8, 12

    def __init__(self, archivo, tamano=(1920, 1080), prepara=False):
        super().__init__(archivo, (ANCHO * 3, ALTO * 3), prepara)      # se dibuja al triple y se reduce
        self.salida = tamano

    def hornea_muneco(self, color, alfa, pose):
        d = DETALLE
        limpio = cv2.bilateralFilter(sin_lineas(color, 11 * d | 1), 9, 50, 9)
        mapa, tonos = zonas(limpio, alfa > 127, 9, 4.6 * d, 1500 * d * d, saturacion=1.3, muestra=getattr(pose, "muestra", None))
        tonos = np.clip((tonos - 128) * 1.12 + 132, 0, 255)
        liso = tonos[mapa]
        linea = tinta_negra(color, alfa, 11 * d | 1, 2.2 * d, 58)[..., None]            # solo las líneas importantes
        liso = liso * (1 - linea) + (liso * 0.30 + np.float32([30, 8, 14])) * linea
        return liso.clip(0, 255).astype(np.uint8), alfa

    def hornea_capa(self, color, alfa, i):
        claro = cv2.GaussianBlur(cv2.bilateralFilter(sin_lineas(color, 5), 9, 40, 9), (0, 0), 2).astype(np.float32)
        gris = claro.mean(2, keepdims=True)
        claro = (gris + (claro - gris) * 1.35 - 128) * 1.1 + 124
        return claro.clip(0, 255).astype(np.uint8), alfa

    def retoca_cara(self, p):
        c = p.cara
        c["linea"] = c.get("linea", 4) * 1.5
        c["tinta"], c["sombra_ojo"] = "#1A142C", "#FFFFFF"
        c["ojos"] = [dict(o, pupila=o["pupila"] * 1.25, radio=[r * 1.06 for r in o["radio"]]) for o in c["ojos"]]
        c["boca"] = dict(c["boca"], ancho=c["boca"]["ancho"] * 1.15)

    def prepara_estilo(self):
        """La paleta sale de los propios dibujos."""
        def resume(trozos, cuantos):
            puntos = np.concatenate(trozos).astype(np.float32)
            cv2.setRNGSeed(4)
            _, _, centros = cv2.kmeans(puntos, cuantos, None, (3, 60, 0.3), 4, cv2.KMEANS_PP_CENTERS)
            return centros
        fondo, muneco = [], []
        for capa in self.capas:
            im = capa["imagen"][::12, ::12]
            fondo.append(im.reshape(-1, 3) if im.shape[2] == 3 else im[im[..., 3] > 200][:, :3])
        for actor in self.actores.values():
            for _, nombre in actor.poses:
                p = actor.dibujo.pose(nombre)
                p.abre()
                tonos, veces = np.unique(p.color[::4, ::4][p.alfa[::4, ::4] > 200] >> 2, axis=0, return_counts=True)
                sirve = veces > veces.sum() * 0.003              # los tonos lisos cuentan casi igual, ocupen lo que ocupen
                muneco.append(np.repeat(tonos[sirve] * 4.0 + 2, np.sqrt(veces[sirve]).astype(int), 0))
                p.cierra()
        fijos = np.float32([TINTA, (250, 250, 250), (92, 24, 58), (118, 112, 226), (205, 205, 222)])
        # Una sola paleta de 32 colores para todo: 11 salen del decorado, 16 de los muñecos y 5 son fijos.
        comun = np.vstack([resume(fondo, 11), resume(muneco, 16), fijos])
        self.paletas = {"fondo": comun, "muneco": comun}
        self.trama = np.tile(TRAMA, (ALTO // 4 + 1, ANCHO // 4))[:ALTO].astype(np.float32)[..., None]
        self.tablas = {n: _tabla(p) for n, p in self.paletas.items()}

    def a_paleta(self, color, cual, tramado):
        v = (color + self.trama * tramado).clip(0, 255).astype(np.uint8) >> 3
        return self.paletas[cual][self.tablas[cual][v[..., 0], v[..., 1], v[..., 2]]]

    def compone(self, camara, plano, t):
        lienzo, nevado, golpe = None, False, self.golpe(plano, t)
        for tipo, nombre, capa, factor in self.capas_sueltas(camara, plano, t):
            chica = cv2.resize(capa, (ANCHO, ALTO), interpolation=cv2.INTER_AREA)
            if tipo == "fondo":
                lienzo = self.a_paleta(chica, "fondo", 46)
                if golpe is not None and golpe < 0.42 and int(golpe * 12) % 2 == 0:       # el fondo parpadea en rojo
                    gris = lienzo.mean(2, keepdims=True)
                    lienzo = np.where(gris > 170, np.float32([60, 90, 255]), np.where(gris > 120, np.float32([40, 40, 214]), np.float32([60, 20, 120])))
                continue
            a = chica[..., 3] > 0.5
            if tipo == "muneco" and not nevado:
                nevado = True
                for x, y, r, i in self.copos(camara, t):
                    x, y, r = int(x / 3), int(y / 3), 2 if r > 2.6 else 1
                    lienzo[y:y + r, x:x + r] = (255, 250, 244)
            color = chica[..., :3] / np.maximum(chica[..., 3:], 1e-3)
            if tipo == "muneco":
                fuera = cv2.dilate(a.astype(np.uint8), np.uint8([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) > 0
                lienzo[fuera & ~a] = TINTA
            lienzo[a] = self.a_paleta(color, "muneco" if tipo == "muneco" else "fondo", 0 if tipo == "muneco" else 40)[a]
        if golpe is not None and golpe < 0.5:                # temblor de píxeles enteros
            azar = random.Random(int(golpe * 12))
            fuerza = 4 if golpe < 0.25 else 2
            lienzo = np.roll(lienzo, (azar.randint(-fuerza, fuerza), azar.randint(-fuerza, fuerza)), (0, 1))
        self.letreros(lienzo, camara, plano, t, golpe)
        return cv2.resize(lienzo, self.salida, interpolation=cv2.INTER_NEAREST)

    # ---- letras

    def letras_vistas(self, plano, t):
        """Cuántas letras del diálogo se ven ya: la primera sale cuando arranca la voz y la última cuando calla."""
        suena = [i for i, (boca, _) in enumerate(plano["voz"]) if boca != "cerrada"] or [0]
        desde, hasta = suena[0] / self.fps, max(suena[-1] / self.fps - 0.05, 0.1)
        return int(len(plano["texto"]) * min(max((t - plano["voz_inicio"] - desde) / max(hasta - desde, 0.01), 0), 1) + 0.5)

    def letreros(self, lienzo, camara, plano, t, golpe):
        actor = self.actores[plano.get("habla") or next(iter(self.actores))]
        susto = max((c for c, a in actor.animos if a in ("sorpresa", "susto") and plano["inicio"] <= c <= t), default=None)
        if susto is not None and t - susto < 0.9 and t < plano.get("voz_inicio", 1e9) - 0.17 and golpe is None and not plano.get("avisos"):
            x, y = self.cara_de(camara, plano, t)
            u = t - susto
            _exclamacion(lienzo, int(x / 3) - 66, max(int(y / 3) - 58, 8) - int(9 * abs(math.sin(min(u, 0.3) / 0.3 * math.pi))))
        for aviso in plano.get("avisos", []):
            u = t - plano["inicio"] - aviso["t"]
            if 0 <= u < aviso.get("dura", 1.5):              # cartel de puntos: salta y se queda quieto para que dé tiempo a leerlo
                filas = aviso["texto"].split("\n")
                ancho, alto = max(largo(f, 2) for f in filas) + 10, 20 * len(filas) + 12
                x = min(max(aviso.get("x", 960) // 6 - ancho // 2, 3), ANCHO - ancho - 3)
                y = aviso.get("y", 400) // 6 - alto // 2 + (6, -3, 0)[min(int(u * 12), 2)]
                for margen, tono in ((0, TINTA), (1, AMARILLO), (3, TINTA)):
                    lienzo[max(y + margen, 0):y + alto - margen, x + margen:x + ancho - margen] = tono
                for n, fila in enumerate(filas):
                    escribe(lienzo, fila, x + (ancho - largo(fila, 2)) // 2 + 1, y + 12 + 19 * n, CREMA if n == 0 else AMARILLO, doble=2)
        if not plano.get("voz"):
            return
        espera = plano["voz_inicio"] - t
        if espera > 0 and plano["voz_inicio"] - plano["inicio"] < 1.2 and espera > 0.17:
            return
        sube = 0 if espera <= 0 or plano["voz_inicio"] - plano["inicio"] >= 1.2 else int(espera * 12) * 14
        self.caja(lienzo, plano, t, sube)

    def caja(self, lienzo, plano, t, baja):
        x0, y0, x1, y1 = 14, 120 + baja, 306, 174 + baja
        for margen, tono in ((0, TINTA), (1, CREMA), (2, CREMA), (3, TINTA), (4, CAJA)):
            lienzo[y0 + margen:min(y1 - margen, ALTO), x0 + margen:x1 - margen] = tono
        for x in (x0, x1 - 1):                               # esquinas redondas
            for y in (y0, y1 - 1):
                if y < ALTO:
                    lienzo[y, x] = lienzo[max(y0 - 1, 0), x]
        for y in range(y0 + 6, min(y1 - 5, ALTO), 2):        # tramado en la caja, muy suave
            lienzo[y, x0 + 5 + (y // 2 % 2):x1 - 5:4] = (104, 46, 38)
        nombre = plano["habla"].upper()
        ancho = largo(nombre) + 9
        for margen, tono in ((0, TINTA), (1, CREMA), (2, (70, 60, 190) if nombre == "TILA" else (120, 110, 30))):
            lienzo[y0 - 8 + margen:y0 + 5 - margen, x0 + 8 + margen:x0 + 8 + ancho - margen] = tono
        escribe(lienzo, nombre, x0 + 13, y0 - 5, CREMA)
        if baja:
            return
        if t < plano["voz_inicio"]:                          # silencio largo: puntos suspensivos
            escribe(lienzo, "." * (1 + int((t - plano["inicio"]) * 2.6) % 4), x0 + 12, y0 + 20, CREMA, TINTA, 2)
            return
        filas, vistas = _parte(plano["texto"], 22).split("\n"), self.letras_vistas(plano, t)
        for i, fila in enumerate(filas):
            escribe(lienzo, fila[:max(vistas, 0)], x0 + (8 if fila[0] == "¡" else 12), y0 + (20 if len(filas) == 1 else 11 + 19 * i), CREMA, TINTA, 2)
            vistas -= len(fila) + 1
        if vistas >= -1 and int(t * 4) % 2:
            for i in range(4):
                lienzo[y1 - 11 + i, x1 - 16 + i:x1 - 9 - i] = AMARILLO


def _exclamacion(lienzo, x, y):
    """Globo con una exclamación: ¡te han pillado!"""
    dibujo = ["  #########  ", " #ooooooooo# ", "#oooo***oooo#", "#oooo***oooo#", "#oooo***oooo#", "#oooo***oooo#", "#ooooo*ooooo#",
              "#ooooo*ooooo#", "#ooooooooooo#", "#oooo***oooo#", "#oooo***oooo#", " #ooooooooo# ", "  #####oo##  ", "       #o#   ", "        ##   "]
    tonos = {"#": TINTA, "o": (244, 252, 255), "*": (48, 44, 232)}
    for j, fila in enumerate(dibujo):
        for i, c in enumerate(fila):
            for a in range(2):
                for b in range(2):
                    px, py = x + i * 2 + a, y + j * 2 + b
                    if c != " " and 0 <= px < ANCHO and 0 <= py < ALTO:
                        lienzo[py, px] = tonos[c]


def _tabla(paleta):
    """Para cada color (a 32 niveles por canal), qué color de la paleta es el más parecido."""
    v = np.arange(32, dtype=np.float32) * 8 + 4
    b, g, r = np.meshgrid(v, v, v, indexing="ij")
    todos = np.stack([b, g, r], -1).reshape(-1, 3).astype(np.uint8)
    lab = cv2.cvtColor(todos[None], cv2.COLOR_BGR2LAB)[0].astype(np.float32)
    suyo = cv2.cvtColor(paleta.clip(0, 255).astype(np.uint8)[None], cv2.COLOR_BGR2LAB)[0].astype(np.float32)
    d = ((lab[:, None] - suyo[None]) ** 2 * (1.0, 1.3, 1.3)).sum(2)
    return d.argmin(1).reshape(32, 32, 32)
