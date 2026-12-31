"""Tebeo de imprenta: tres tintas en puntos, algo descuadradas, línea negra gorda, viñeta, bocadillos y onomatopeyas."""
import math
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..personaje import DETALLE
from .base import EscenaConEstilo, hoja_de_papel, mueve, ruido, sin_lineas, zonas

LETRA = Path(__file__).resolve().parents[1] / "letra" / "Bangers-Regular.ttf"
PAPEL = np.float32([214, 238, 250])                          # azul, verde, rojo
TINTAS = np.float32([[196, 148, 10], [104, 60, 238], [30, 208, 255]])   # azul, rosa fuerte y amarillo
ANGULOS, NEGRO = (15, 75, 0), np.float32([34, 20, 22])
DESCUADRE = ((-2.6, 1.4), (2.4, 2.2), (0.6, -2.4))


def _aviva(tonos):
    """Los tonos oscuros suben: en este estilo lo negro es solo para la línea."""
    alto = tonos.max(1, keepdims=True)
    return np.clip(tonos * np.clip((150 + alto * 0.42) / np.maximum(alto, 1), 1, 2.4), 0, 255)


def tinta_negra(color, alfa, grosor, engorda, umbral=26):
    """Las líneas oscuras del dibujo, más gordas y sin temblores. De 0 a 1."""
    gris = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
    linea = cv2.morphologyEx(gris, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grosor, grosor))).astype(np.float32) - gris
    marca = ((linea > umbral) & (gris < 125)).astype(np.uint8)
    _, grupos, datos, _ = cv2.connectedComponentsWithStats(marca)
    marca = np.isin(grupos, [i for i in range(1, len(datos)) if datos[i, 4] > grosor * grosor * 0.9]).astype(np.float32)
    marca = cv2.GaussianBlur(marca, (0, 0), engorda)
    return np.clip((marca - 0.22) / 0.10, 0, 1) * (alfa.astype(np.float32) / 255 if alfa is not None else 1)


class Tebeo(EscenaConEstilo):
    nombre = "tebeo"
    por_segundo = 12

    def hornea_muneco(self, color, alfa, pose):
        d = DETALLE
        linea = tinta_negra(color, alfa, 11 * d | 1, 1.5 * d * pose.gordo ** 1.5)
        silueta = cv2.GaussianBlur(alfa, (0, 0), 1.6 * d).astype(np.float32) / 255
        fuera = cv2.distanceTransform((silueta < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        limpio = cv2.bilateralFilter(sin_lineas(color, 11 * d | 1), 9, 50, 9)
        mapa, tonos = zonas(limpio, alfa > 127, 11, 2.0 * d, 420 * d * d, saturacion=1.5, muestra=getattr(pose, "muestra", None))
        liso = _aviva(tonos)[mapa]
        contorno = np.clip((5.0 * d * pose.gordo - fuera) / 1.5, 0, 1) * np.clip(fuera / 1.5, 0, 1)
        dentro = cv2.distanceTransform((silueta >= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        contorno = np.maximum(contorno, np.clip((2.0 * d - dentro) / 1.5, 0, 1) * (fuera == 0))
        negro = np.maximum(linea, contorno)[..., None]
        blanco = np.clip((fuera - 5.0 * d * pose.gordo) / 1.5, 0, 1)[..., None]                    # filo de papel alrededor
        salida = liso * (1 - negro) + NEGRO * negro
        salida = salida * (1 - blanco) + 255 * blanco
        borde = np.clip((10.5 * d * pose.gordo - fuera) / 1.5, 0, 1)
        return salida.clip(0, 255).astype(np.uint8), (borde * 255).astype(np.uint8)

    def hornea_capa(self, color, alfa, i):
        dentro = np.ones(color.shape[:2], bool) if alfa is None else alfa > 127
        mapa, tonos = zonas(cv2.bilateralFilter(sin_lineas(color, 7), 9, 50, 9), dentro, 9 if alfa is None else 6, 3.0, 700, saturacion=1.35)
        liso = np.clip(tonos * 1.06 + 22, 0, 255)[mapa]
        linea = tinta_negra(color, alfa, 9, 1.1, 34)[..., None] * 0.9
        liso = liso * (1 - linea) + NEGRO * linea
        if alfa is not None:
            silueta = cv2.GaussianBlur(alfa, (0, 0), 1.5)
            cerca = cv2.distanceTransform((silueta > 127).astype(np.uint8), cv2.DIST_L2, 5)
            filo = np.clip((5 - cerca) / 1.5, 0, 1)[..., None]
            liso, alfa = liso * (1 - filo) + NEGRO * filo, silueta
        return liso.clip(0, 255).astype(np.uint8), alfa

    def retoca_cara(self, p):
        p.cara["linea"] = p.cara.get("linea", 4) * 1.6
        p.cara["tinta"] = "#16141F"
        p.cara["sombra_ojo"] = "#FFFFFF"

    def prepara_estilo(self):
        ancho, alto = self.tamano
        k = self.k
        yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
        self.tramas = {}
        for nombre, celda in (("muneco", 8.0 * k), ("fondo", 12.0 * k)):
            lista = []
            for angulo in ANGULOS:
                a = math.radians(angulo)
                u, v = (xx * math.cos(a) + yy * math.sin(a)) / celda, (-xx * math.sin(a) + yy * math.cos(a)) / celda
                lista.append(((np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v)) / 4 + 0.5).astype(np.float32))
            self.tramas[nombre] = lista
        # La trama va de 0 a 1 pero no reparte por igual: se corrige para que un 30 % de tinta tape un 30 %.
        muestra = np.sort(self.tramas["fondo"][0][::3, ::3].ravel())
        self.reparto = np.interp(np.linspace(0, 1, 256), np.linspace(0, 1, len(muestra)), muestra).astype(np.float32)
        self.papel = hoja_de_papel(alto, ancho, 4, 0.7, 0.8)[..., None]
        self.falta = np.clip(ruido(alto, ancho, 7 * k, 5) * 1.4 + 0.42, 0.72, 1)          # la tinta no cubre perfecta
        self.letras = {}

    def compone(self, camara, plano, t):
        ancho, alto = self.tamano
        golpe = self.golpe(plano, t)
        color = np.full((alto, ancho, 3), 255, np.float32)
        es_muneco = np.zeros((alto, ancho), np.float32)
        for tipo, nombre, capa, factor in self.capas_sueltas(camara, plano, t):
            if tipo == "fondo":
                color[:] = capa if golpe is None else self.rayos(camara, plano, golpe, capa)
                continue
            if tipo == "capa" and golpe is not None:
                continue
            if tipo == "muneco" and not es_muneco.any():
                if plano.get("frio") and golpe is None:      # fondo más oscuro y azulado, para que destaque quien va de colores cálidos
                    gris = color.mean(2, keepdims=True) * np.float32([0.92, 0.72, 0.60])
                    color += (gris - color) * plano["frio"]
                self.nieve(color, camara, t)                 # la nieve, por detrás: no tapa las caras
            a = capa[..., 3:]
            color *= 1 - a
            color += capa[..., :3]
            es_muneco = es_muneco * (1 - a[..., 0]) + (a[..., 0] if tipo == "muneco" else 0)
        impreso = self.imprime(color, es_muneco)
        return self.monta(impreso, camara, plano, t)

    def rayos(self, camara, plano, u, fondo):
        """Fondo de sorpresa: rayos que salen de la cara."""
        alto, ancho = fondo.shape[:2]
        cx, cy = self.cara_de(camara, plano, plano["inicio"] + u)
        yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
        r = np.hypot(xx - cx, yy - cy) / self.k
        salida = np.zeros_like(fondo)
        w = np.clip(r / 1150, 0, 1)[..., None]
        salida[:] = np.float32([120, 235, 255]) * (1 - w) + np.float32([70, 120, 255]) * w
        azar = random.Random(int(u * 12) // 2)                # los rayos cambian 6 veces por segundo
        for i in range(46):
            a = (i + azar.uniform(-0.35, 0.35)) / 46 * 2 * math.pi
            grueso, desde = azar.uniform(0.008, 0.034), azar.uniform(520, 760) * self.k
            lejos = 2600 * self.k
            puntos = [(cx + desde * math.cos(a), cy + desde * math.sin(a)),
                      (cx + lejos * math.cos(a - grueso), cy + lejos * math.sin(a - grueso)),
                      (cx + lejos * math.cos(a + grueso), cy + lejos * math.sin(a + grueso))]
            tono = tuple(map(float, NEGRO)) if i % 3 else (255.0, 255.0, 255.0)
            cv2.fillPoly(salida, [np.int32(np.array(puntos) * 16)], tono, cv2.LINE_AA, 4)
        return salida

    def nieve(self, color, camara, t):
        for x, y, r, i in self.copos(camara, t, min(self.datos.get("nieve", 0), 46), (3, 60, 18), (11, 230, 78)):
            cv2.circle(color, (int(x * 8), int(y * 8)), int((r + 2.2 * self.k) * 8), tuple(map(float, NEGRO)), -1, cv2.LINE_AA, 3)
            cv2.circle(color, (int(x * 8), int(y * 8)), int(r * 8), (255, 255, 255), -1, cv2.LINE_AA, 3)

    def imprime(self, color, es_muneco):
        """Separa el color en tres tintas, las pasa a puntos y las estampa una encima de otra."""
        k = self.k
        negro = np.clip((116 - color.max(2)) / 22, 0, 1)
        claro = color / 255
        densidad = 1 - claro[..., ::-1]                      # rojo que falta -> azul; verde -> rosa; azul -> amarillo
        densidad -= densidad.min(2, keepdims=True) * 0.75
        densidad = np.clip(densidad * 1.32 - 0.05, 0, 1) * (1 - negro[..., None])
        salida = np.broadcast_to(PAPEL / 255, color.shape).copy()
        borde = 0.055 / k
        for i in range(3):
            dx, dy = (v * k for v in DESCUADRE[i])
            plana = mueve(densidad[..., i], dx, dy)
            for nombre, peso in (("fondo", 1 - es_muneco), ("muneco", es_muneco)):
                if nombre == "muneco":
                    niveles = np.round(plana * 5) / 5         # pocos tonos: zonas lisas y zonas de puntos
                    niveles = np.where(plana > 0.78, 1, niveles)
                else:
                    niveles = plana * 0.92
                corte = 1 - cv2.LUT((niveles * 255).astype(np.uint8), np.linspace(0, 1, 256, dtype=np.float32))
                corte = cv2.LUT((corte * 255).astype(np.uint8), self.reparto)
                ancho_borde = borde * (1.0 if nombre == "fondo" else 1.5)
                punto = np.clip((self.tramas[nombre][i] - corte) / (2 * ancho_borde) + 0.5, 0, 1)
                punto = np.where(niveles < 0.045, 0, np.where(niveles > 0.97, 1, punto)) * peso * self.falta
                salida *= 1 - punto[..., None] * (1 - TINTAS[i] / 255)
        salida = salida * (1 - negro[..., None] * 0.97) + NEGRO / 255 * negro[..., None] * 0.97
        return salida * 255

    # ---- la página

    def monta(self, impreso, camara, plano, t):
        """Viñeta con marco, página de papel alrededor y letreros por encima de todo."""
        ancho, alto = self.tamano
        k, n = self.k, self.planos.index(plano)
        azar = random.Random(n + 3)
        m = 40
        esquinas = np.array([(m, m), (1920 - m, m), (1920 - m, 1080 - m), (m, 1080 - m)], float)
        esquinas += [(azar.uniform(-14, 14), azar.uniform(-14, 14)) for _ in range(4)]
        forma = np.zeros((alto, ancho), np.uint8)
        cv2.fillPoly(forma, [np.int32(esquinas * k * 16)], 255, cv2.LINE_AA, 4)
        dentro = forma.astype(np.float32)[..., None] / 255
        pagina = impreso * dentro + PAPEL * (1 - dentro)
        cv2.polylines(pagina, [np.int32(esquinas * k * 16)], True, tuple(map(float, NEGRO)), max(1, round(9 * k)), cv2.LINE_AA, 4)
        for rotulo in plano.get("rotulos", []):
            u = t - plano["inicio"] - rotulo["t"]
            if 0 <= u < rotulo.get("dura", 9):
                self.onomatopeya(pagina, rotulo, u)
        if plano.get("voz") and t >= plano["voz_inicio"] + plano.get("bocadillo", {}).get("trozos", [[0]])[0][0] - 0.05:
            self.bocadillo(pagina, camara, plano, t)
        return pagina * self.papel

    def _texto(self, texto, tamano, relleno, borde=0, tono_borde=(0, 0, 0)):
        """Letras recortadas: imagen con color y transparencia, multiplicadas."""
        clave = texto, tamano, relleno, borde
        if clave not in self.letras:
            letra = ImageFont.truetype(str(LETRA), tamano)
            caja = ImageDraw.Draw(Image.new("RGBA", (8, 8))).multiline_textbbox((0, 0), texto, font=letra, stroke_width=borde, align="center", spacing=tamano * 0.12)
            img = Image.new("RGBA", (int(caja[2] - caja[0]) + 8, int(caja[3] - caja[1]) + 8), tono_borde + (0,))
            ImageDraw.Draw(img).multiline_text((4 - caja[0], 4 - caja[1]), texto, font=letra, fill=relleno, stroke_width=borde,
                                               stroke_fill=tono_borde, align="center", spacing=tamano * 0.12)
            a = np.asarray(img).astype(np.float32)
            a = np.dstack([a[..., 2::-1] * a[..., 3:] / 255, a[..., 3] / 255])
            self.letras[clave] = a
        return self.letras[clave]

    def _planta(self, lienzo, dibujo, x, y, escala=1.0, giro=0.0):
        alto, ancho = dibujo.shape[:2]
        matriz = cv2.getRotationMatrix2D((ancho / 2, alto / 2), giro, escala)
        matriz[:, 2] += (x - ancho / 2, y - alto / 2)
        capa = cv2.warpAffine(dibujo, matriz, lienzo.shape[1::-1], flags=cv2.INTER_LINEAR)
        lienzo *= 1 - capa[..., 3:]
        lienzo += capa[..., :3]

    def onomatopeya(self, lienzo, rotulo, u):
        k = self.k
        tamano = int(rotulo.get("tamano", 210) * k)
        sombra = self._texto(rotulo["texto"], tamano, (34, 22, 34), int(17 * k), (34, 22, 34))
        letras = self._texto(rotulo["texto"], tamano, tuple(rotulo.get("color", (255, 214, 40))), int(11 * k), (34, 22, 34))
        crece = 1 + 0.55 * math.exp(-13 * u) * math.cos(17 * u) + 0.02 * u
        crece *= min(1, 0.45 + u * 9)
        x, y = rotulo["x"] * k, rotulo["y"] * k
        tiembla = random.Random(int(u * 12)).uniform(-1.1, 1.1) if u < 0.6 else 0
        giro = rotulo.get("giro", 8) + tiembla
        self._planta(lienzo, sombra, x + 12 * k, y + 14 * k, crece, giro)
        self._planta(lienzo, letras, x, y, crece, giro)

    def _hueco(self, plano, momento, x, y, mx, my):
        """El sitio más cercano al de siempre donde el bocadillo no tapa la cara de nadie."""
        k, camara, caras = self.k, self.camara_en(plano, momento), []
        for actor in self.actores.values():
            cx, cy = camara.punto(*actor.dibujo.ojos_en_el_mundo(actor.camina(momento)[0], actor.suelo, actor.alto, actor.postura(momento)[0], actor.espejo))
            caras.append((cx, cy, 0.15 * actor.alto * camara.zoom))
        def tapa(v):
            return sum(max(0, mx * 1.06 + r - abs(v - cx)) * max(0, my * 1.06 + r - abs(y - cy)) for cx, cy, r in caras)
        sitios = np.linspace(mx + 90 * k, 1920 * k - mx - 90 * k, 41)
        return x if tapa(x) == 0 else min(sitios, key=lambda v: (tapa(v) > 0, tapa(v), abs(v - x)))

    def bocadillo(self, lienzo, camara, plano, t):
        k = self.k
        actor = self.actores[plano["habla"]]
        momento = plano["voz_inicio"] + 0.1                   # el bocadillo no persigue a la boca
        bx, by = camara.punto(*actor.dibujo.boca_en_el_mundo(actor.camina(momento)[0], actor.suelo, actor.alto, actor.postura(t)[0], actor.espejo))
        datos, todo, empieza = plano.get("bocadillo", {}), plano["texto"], plano["voz_inicio"]
        for cuando, trozo in datos.get("trozos", []):         # la frase, partida en varios bocadillos: [segundo de la voz, texto]
            if t >= plano["voz_inicio"] + cuando - 0.05:
                todo, empieza = trozo, plano["voz_inicio"] + cuando
        lado = datos.get("lado", 1 if bx < 960 * k else -1)
        grita = "!" in plano["texto"]
        texto = _parte(todo.upper(), datos.get("columnas", 14))
        letras = self._texto(texto, int(datos.get("tamano", 88 if len(todo) > 12 else 112) * k), (30, 20, 30))
        mx, my = letras.shape[1] / 2 + (62 if grita else 52) * k, letras.shape[0] / 2 + (50 if grita else 40) * k
        x = datos["x"] * k if "x" in datos else (1920 * k - mx - (130 if grita else 90) * k if lado > 0 else mx + (130 if grita else 90) * k)
        y = datos["y"] * k if "y" in datos else my + 90 * k
        if "x" not in datos and "y" not in datos:
            x = self._hueco(plano, momento, x, y, mx, my)
            lado = 1 if x > bx else -1
        u = max(t - empieza + 0.05, 0)
        crece = 1 + 0.18 * math.exp(-12 * u) * math.cos(16 * u) if u > 0.04 else 0.7
        a = np.linspace(0, 2 * np.pi, 121)[:-1]
        azar = random.Random(5 + int(t * 6) if grita else 5)
        if grita:                                            # bocadillo de pinchos
            radio = np.array([(1.0 if i % 2 else 1.26 + azar.uniform(-0.05, 0.10)) for i in range(40)])
            a = np.linspace(0, 2 * np.pi, 41)[:-1]
        else:
            radio = np.full(120, 1.06)
        # Un óvalo algo cuadrado: aprovecha mejor el sitio para las letras.
        forma = lambda v: np.sign(v) * np.abs(v) ** 0.72
        globo = np.stack([x + mx * crece * radio * forma(np.cos(a)), y + my * crece * radio * forma(np.sin(a))], 1)
        # El rabillo sale curvo y se para antes de llegar a la cara.
        centro, boca = np.array([x, y]), np.array([bx + lado * 95 * k, by - 10 * k])
        d = boca - centro
        punta = centro + d * min(1, 320 * k / max(np.hypot(*d), 1))
        base = np.array([x - lado * mx * 0.35, y + my * 0.55])
        codo = np.array([base[0], (base[1] + punta[1]) / 2 + 30 * k])
        s = np.linspace(0, 1, 14)[:, None]
        orilla = lambda b: (1 - s) ** 2 * b + 2 * s * (1 - s) * codo + s * s * punta
        grueso = np.array([56 * k, 0])
        rabo = np.concatenate([orilla(base - grueso), orilla(base + grueso)[::-1]])
        capa = np.zeros((*lienzo.shape[:2],), np.uint8)
        for q in (globo, rabo):
            cv2.fillPoly(capa, [np.int32(q * 16)], 255, cv2.LINE_AA, 4)
        fuera = cv2.dilate(capa, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(9 * k) * 2 + 1,) * 2)).astype(np.float32)[..., None] / 255
        capa = capa.astype(np.float32)[..., None] / 255
        lienzo += (NEGRO - lienzo) * fuera
        lienzo += (np.float32([250, 254, 255]) - lienzo) * capa
        self._planta(lienzo, letras, x, y, crece)


def _parte(texto, columnas):
    lineas = [""]
    for palabra in texto.split():
        if lineas[-1] and len(lineas[-1]) + len(palabra) + 1 > columnas:
            lineas.append(palabra)
        else:
            lineas[-1] = (lineas[-1] + " " + palabra).strip()
    return "\n".join(lineas)
