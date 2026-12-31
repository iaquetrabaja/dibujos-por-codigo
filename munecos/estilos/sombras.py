"""Teatro de sombras: siluetas caladas detrás de una tela con una lámpara, cada una con sus varillas."""
import math
import random

import cv2
import numpy as np

from .. import cara as _cara
from ..camara import mancha, ovalo
from ..personaje import DETALLE
from .base import EscenaConEstilo, hoja_de_papel, mueve, ruido, sin_lineas, zonas

LAMPARA = np.float32([92, 178, 255])                         # azul, verde, rojo: luz de aceite
NEGRO = np.float32([20, 14, 22])


def _suave(v, a, b):
    u = np.clip((v - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def calado(color, alfa, grosor, minimo, cuantas, sigma, viveza=1.0, muestra=None):
    """Cuánta luz deja pasar cada punto: el cuero es casi negro, lo teñido deja color y las líneas son cortes."""
    dentro = alfa > 127 if alfa is not None else np.ones(color.shape[:2], bool)
    limpio = cv2.bilateralFilter(sin_lineas(color, grosor), 9, 50, 9)
    mapa, tonos = zonas(limpio, dentro, cuantas, sigma, minimo, saturacion=1.3, muestra=muestra)
    mayor, menor = tonos.max(1), tonos.min(1)
    croma = (mayor - menor) * np.where(tonos[:, 2] > tonos[:, 1] * 1.02, 1.0, 0.62)         # lo cálido tiñe más que lo frío
    # Todo es negro menos lo rojo vivo (la bufanda), que va teñido y deja pasar algo de luz.
    paso = _suave(tonos[:, 2] - tonos[:, 1] * 1.25 - 40, 55, 105) * viveza
    tinte = tonos / np.maximum(mayor[:, None], 1)
    tinte = tinte ** 1.5 * 0.86 + 0.14
    luz = (0.022 + 0.56 * paso)[:, None] * tinte
    luz = luz[mapa].astype(np.float32)
    gris = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
    linea = cv2.morphologyEx(gris, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grosor, grosor))).astype(np.float32) - gris
    marca = ((linea > 24) & (gris < 135)).astype(np.uint8)
    _, grupos, datos, _ = cv2.connectedComponentsWithStats(marca)
    marca = np.isin(grupos, np.where(datos[1:, 4] > grosor * grosor * 1.2)[0] + 1).astype(np.float32)
    if alfa is not None:                                     # el borde no se corta: la figura quedaría suelta
        hondo = cv2.distanceTransform((cv2.GaussianBlur(alfa, (0, 0), 3) > 127).astype(np.uint8), cv2.DIST_L2, 5)
        marca *= _suave(hondo, grosor * 0.55, grosor * 0.95)
    marca = _suave(cv2.GaussianBlur(marca, (0, 0), grosor * 0.11), 0.30, 0.55)[..., None]
    oscuro = _suave(luz.max(2, keepdims=True), 0.34, 0.16)   # en lo oscuro la línea es un corte con luz; en lo claro, una raya
    luz = luz * (1 - marca) + (np.float32([0.74, 0.86, 0.95]) * oscuro + 0.02 * (1 - oscuro)) * marca
    return luz


def _cala_cara(lienzo, cara, escala, boca, mirada, cierre, animo):
    """En una silueta la cara son agujeros: los ojos, las cejas y la boca dejan pasar la luz."""
    ojos = [dict(o, radio=[r * animo.get("ojo", 1) for r in o["radio"]]) for o in sorted(cara["ojos"], key=lambda ojo: ojo["centro"][0])]
    centro = sum(ojo["centro"][0] for ojo in ojos) / len(ojos)
    negro, luz, linea = _cara.color(cara["tinta"]), (190, 224, 246), cara["linea"] * escala
    for ojo in ojos:
        lado = 1 if ojo["centro"][0] > centro else -1
        (x, y), (rx, ry) = ojo["centro"], ojo["radio"]
        gafas = 1.30 if cara.get("gafas") else 1.18
        mancha(lienzo, ovalo(x * escala, y * escala, rx * gafas * escala, ry * gafas * escala), negro)
        if cara.get("gafas"):                                # el aro de las gafas, un corte fino
            _cara._curva(lienzo, ovalo(x * escala, y * escala, rx * 1.24 * escala, ry * 1.24 * escala), luz, linea * 0.55, cerrada=True)
        parpado = max(cierre, animo["parpado"])
        _cara._pinta_ojo(lienzo, ojo, dict(cara, gafas=None), escala, luz if parpado >= 0.93 else negro, linea, mirada, parpado, lado,
                         animo.get("otra_ceja", animo["ceja"]) if lado < 0 else animo["ceja"])
    callada = boca in _cara.LINEAS                          # cerrada es solo una rendija: más ancha parece una sonrisa siniestra
    # La boca se pinta aparte y todo lo que ocupa se convierte en hueco.
    grande = animo.get("grande", 1)
    (bx, by), ancho = cara["boca"]["centro"], cara["boca"]["ancho"] * max(grande, 1) ** 1.35
    x0, y0 = max(int((bx - ancho) * escala), 0), max(int((by - ancho) * escala), 0)
    lienzo = lienzo[y0:int((by + ancho) * escala), x0:int((bx + ancho) * escala)]
    antes = lienzo.copy()
    _cara._pinta_boca(lienzo, dict(cara["boca"], centro=(bx - x0 / escala, by - y0 / escala)), escala, (255, 255, 255),
                      linea * (0.45 if callada else 1), "recta" if boca == "cerrada" else boca, grande)
    forma = (np.abs(lienzo.astype(np.int16) - antes).max(2) > 12).astype(np.uint8)
    lienzo[:] = antes
    contornos, _ = cv2.findContours(forma, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(lienzo, contornos, -1, luz, -1)


class Sombras(EscenaConEstilo):
    nombre = "sombras"

    def hornea_muneco(self, color, alfa, pose):
        d = DETALLE
        luz = calado(color, alfa, 11 * d | 1, 420 * d * d, 11, 2.2 * d, muestra=getattr(pose, "muestra", None))
        blanco = _suave(color.min(2).astype(np.float32), 226, 240)[..., None]            # papeles y ojos: luz entera
        luz = np.maximum(luz, cv2.GaussianBlur(blanco, (0, 0), 1.5)[..., None] * np.float32([0.80, 0.93, 1.0]))
        return (luz * 255).clip(0, 255).astype(np.uint8), cv2.GaussianBlur(alfa, (0, 0), 1.4 * d)

    def hornea_capa(self, color, alfa, i):
        if alfa is None:                                     # cielo y montañas: siluetas de papel fino, según lo oscuras que sean
            lab = cv2.cvtColor(color, cv2.COLOR_BGR2LAB)
            calor = cv2.GaussianBlur(sin_lineas(color, 9), (0, 0), 4).astype(np.float32)
            frio = _suave(calor[..., 0] - calor[..., 2], -30, 70)
            yy = np.linspace(0, 1, color.shape[0], dtype=np.float32)[:, None]
            cielo = _suave(yy, 0.40, 0.16)                   # arriba del todo no hay montañas, solo nubes
            oscuro = cv2.GaussianBlur((frio > 0.5).astype(np.float32), (0, 0), 5)
            # Solo lo que está unido al suelo es montaña; lo que flota son nubes y se quita.
            _, grupos = cv2.connectedComponents(((oscuro > 0.45) & (cielo < 0.9)).astype(np.uint8))
            unido = np.isin(grupos, [g for g in np.unique(grupos[-1]) if g]).astype(np.float32)
            oscuro = _suave(oscuro, 0.42, 0.58) * cv2.dilate(unido, np.ones((9, 9), np.uint8))
            luz = 1 - 0.50 * oscuro - 0.10 * _suave(255 - lab[..., 0].astype(np.float32), 60, 130)
            return (np.dstack([luz * 0.94, luz * 0.98, luz]) * 255).clip(0, 255).astype(np.uint8), None
        luz = calado(color, alfa, 11, 500, 5, 3, 0.16)
        if color.shape[1] > color.shape[0] * 1.6 and alfa[-1].mean() > 200:           # el suelo, más claro: las figuras tienen que destacar
            luz = luz * 0.5 + np.float32([0.13, 0.20, 0.27])
        nieve = _suave(cv2.GaussianBlur(cv2.cvtColor(color, cv2.COLOR_BGR2GRAY), (0, 0), 3).astype(np.float32), 178, 215)
        luz += nieve[..., None] * np.float32([0.10, 0.17, 0.24])
        return (luz * 255).clip(0, 255).astype(np.uint8), cv2.GaussianBlur(alfa, (0, 0), 1.5)

    def retoca_cara(self, p):
        c = p.cara
        c["tinta"], c["parpado"], c["piel"], c["sombra_ojo"] = "#060404", "#060404", "#060404", "#FFFFFF"
        c["linea"] = c.get("linea", 4) * 1.5
        c["ojos"] = [dict(o, pupila=o["pupila"] * 1.2) for o in c["ojos"]]
        if c.get("cejas"):
            c["cejas"] = dict(c["cejas"], color="#F3DDBE", grosor=c["cejas"]["grosor"] * 0.8)
        c["_pinta"] = _cala_cara
        # Las varillas van a la mano que más sobresale y al cuerpo.
        silueta = p.alfa[::8, ::8] > 127
        paso = 8 / DETALLE
        filas, columnas = np.arange(silueta.shape[0]) * paso, np.arange(silueta.shape[1]) * paso
        ojos = np.mean([o["centro"] for o in c["ojos"]], 0)
        silueta &= (filas < p.suelo[1] * 0.80)[:, None]
        silueta &= ~((filas < ojos[1] + 260)[:, None] & (np.abs(columnas - ojos[0]) < 280)[None])      # la cabeza, no
        ys, xs = np.where(silueta)
        izquierda, derecha = xs.argmin(), xs.argmax()
        p.manos = [(xs[q] * 8 / DETALLE + signo * 40, ys[q] * 8 / DETALLE + 8) for q, signo in ((izquierda, 1), (derecha, -1))]

    def prepara_estilo(self):
        ancho, alto = self.tamano
        k = self.k
        azar = np.random.default_rng(8)
        yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32) / k
        # Tela: trama de hilos finos, hilos sueltos más gordos y pliegues muy suaves.
        trama = 0.5 * np.sin(xx * 2 * np.pi / 5.0) + 0.5 * np.sin(yy * 2 * np.pi / 5.0)
        hilos = (cv2.GaussianBlur(azar.normal(0, 1, (1, ancho)).astype(np.float32), (0, 0), 1.2) +
                 cv2.GaussianBlur(azar.normal(0, 1, (alto, 1)).astype(np.float32), (0, 0), 1.2))
        pliegues = np.sin(xx / 170 + 0.6 * np.sin(yy / 420)) * 0.5 + np.sin(xx / 67 + yy / 900) * 0.25
        self.tela = (1 + 0.022 * trama + 0.045 * hilos + 0.035 * pliegues + (hoja_de_papel(alto, ancho, 3, 0.2) - 1) * 0.6)[..., None]
        self.xx, self.yy = xx, yy
        self.boca = self._embocadura(xx, yy)

    def _embocadura(self, xx, yy):
        """El marco del teatrillo: 0 fuera, 1 en la tela, con un filo de luz."""
        onda = 1000 - 0
        borde_x = 74 + 10 * np.cos(yy / 46)
        arriba = 66 + 34 * np.abs(np.sin(xx / 1920 * np.pi * 9)) ** 0.7 + 26 * np.abs(xx / 960 - 1) ** 3
        dentro = np.minimum(np.minimum(xx - borde_x, 1920 - borde_x - xx), np.minimum(yy - arriba, 1030 - yy))
        hueco = np.clip(dentro / 7 + 0.5, 0, 1)
        filo = np.exp(-np.abs(dentro + 6) / 7) * 0.30
        return hueco[..., None], filo[..., None]

    def compone(self, camara, plano, t):
        ancho, alto = self.tamano
        k = self.k
        # La llama tiembla: sube y baja un poco y se mueve de sitio.
        llama = 1 + 0.030 * math.sin(t * 9.1) + 0.022 * math.sin(t * 15.7 + 1) + 0.015 * math.sin(t * 27 + 2)
        golpe = self.golpe(plano, t)
        if golpe is not None:
            llama += 0.42 * math.exp(-4 * golpe) * abs(math.cos(golpe * 17))
        cx, cy = 960 + 9 * math.sin(t * 2.3), 560 + 7 * math.sin(t * 3.1 + 1)
        r2 = ((self.xx - cx) / 1060) ** 2 + ((self.yy - cy) / 700) ** 2
        foco = (1.42 / (1 + 1.05 * r2 + 0.55 * r2 * r2))[..., None]
        rojo = np.float32([0.80, 0.90, 1.0]) ** (r2[..., None] * 1.5)
        luz = LAMPARA * foco * rojo * llama
        luz += np.float32([110, 50, 0]) * np.exp(-r2 * 6)[..., None]                 # el centro, casi blanco
        lampara = luz.copy()
        for tipo, nombre, capa, factor in self.capas_sueltas(camara, plano, t):
            if tipo == "fondo":
                luz *= cv2.GaussianBlur(capa, (0, 0), 3.2 * k) / 255
                continue
            if tipo == "muneco":
                self.varillas(capa, camara, self.actores[nombre], t)
                borroso = self.separada(self.actores[nombre], t)
            else:
                borroso = 1.6 + 3.4 * (1 - factor) if factor <= 1 else 12
            a, c = capa[..., 3:], capa[..., :3] / 255
            if borroso * k > 0.35:
                a, c = cv2.GaussianBlur(a, (0, 0), borroso * k)[..., None], cv2.GaussianBlur(c, (0, 0), borroso * k)
            if tipo == "muneco":                             # penumbra: la llama no es un punto
                ancha = cv2.GaussianBlur(cv2.resize(1 - a[..., 0], (ancho // 4, alto // 4), interpolation=cv2.INTER_AREA), (0, 0), (5 + borroso * 1.5) * k)
                luz *= 0.80 + 0.20 * cv2.resize(ancha, (ancho, alto))[..., None]
            luz *= 1 - a                                     # cada figura tapa lo de detrás y tiñe la luz de la lámpara
            luz += lampara * c
        self.nieve(luz, camara, t)
        hueco, filo = self.boca
        salida = luz * self.tela + NEGRO * 0.35
        salida *= hueco
        salida += np.float32([40, 92, 150]) * filo * llama
        self.publico(salida, t, golpe)
        return salida

    def separada(self, actor, t):
        """Al cambiar de postura la figura se despega de la tela y se ve borrosa un momento."""
        cerca = min((abs(t - cuando - 0.02) for cuando, _ in actor.poses[1:]), default=9)
        return 0.9 + 6 * max(0, 1 - cerca / 0.10) ** 1.5

    def varillas(self, capa, camara, actor, t):
        p = actor.dibujo.pose(actor.postura(t)[0])
        k_pantalla = (camara.zoom / self.k) ** 0.4 * self.k
        abajo, grueso = self.tamano[1] + 80 * self.k, 8.5 * k_pantalla
        # Al cambiar de postura la varilla da el tirón y se queda vibrando un momento.
        tiron = sum(math.exp(-6 * (t - c)) * math.sin(24 * (t - c)) for c, _ in actor.poses[1:] if t >= c)
        for lado_, q in zip((-1, 1), p.manos):
            mano = actor.dibujo.sitio(p, q)
            if mano[1] > self.tamano[1] or not 0 < mano[0] < self.tamano[0]:
                continue
            fin = np.array([mano[0] + (lado_ * 190 + 12 * math.sin(t * 1.7 + actor.fase + lado_) + 46 * tiron) * self.k, abajo])
            palo, filo = np.zeros(capa.shape[:2], np.float32), np.zeros(capa.shape[:2], np.float32)
            a, b = tuple(np.int32(mano * 8)), tuple(np.int32(fin * 8))
            cv2.line(filo, a, b, 1.0, max(3, round(grueso * 1.9)), cv2.LINE_AA, 3)
            cv2.circle(filo, a, int(grueso * 2.3 * 8), 1.0, -1, cv2.LINE_AA, 3)
            cv2.line(palo, a, b, 1.0, max(2, round(grueso)), cv2.LINE_AA, 3)
            cv2.circle(palo, a, int(grueso * 1.7 * 8), 1.0, -1, cv2.LINE_AA, 3)
            filo = np.clip(filo - palo, 0, 1) * capa[..., 3]                          # sobre el cuerpo se ve por su corte de luz
            capa[..., :3] += (np.float32([110, 150, 190]) - capa[..., :3]) * filo[..., None] * 0.55
            capa[..., :3] *= 1 - palo[..., None]
            capa[..., 3] = np.maximum(capa[..., 3], palo)
            cv2.circle(capa, a, int(grueso * 0.6 * 8), (190.0, 224.0, 246.0, 1.0), -1, cv2.LINE_AA, 3)             # el remache

    def nieve(self, luz, camara, t):
        """Agujeritos por los que pasa la luz."""
        capa = np.zeros(luz.shape[:2], np.uint8)
        for x, y, r, i in self.copos(camara, t, None, (2.0, 60, 18), (6, 230, 78)):
            cv2.circle(capa, (int(x * 8), int(y * 8)), int(r * 8), 255, -1, cv2.LINE_AA, 3)
        capa = cv2.GaussianBlur(capa, (0, 0), 1.6 * self.k).astype(np.float32)[..., None] / 255
        luz += (np.float32([170, 222, 255]) - luz).clip(0) * capa * 0.8

    def publico(self, salida, t, golpe):
        """Dos niños mirando desde la primera fila. Con el grito, botan."""
        k = self.k
        capa = np.zeros((salida.shape[0] // 2, salida.shape[1] // 2), np.uint8)
        q = k / 2
        bote = 0 if golpe is None else 34 * math.exp(-5 * golpe) * abs(math.sin(golpe * 11))
        for n, (x, y, r, pelo) in enumerate(((250, 1075, 84, "monos"), (430, 1100, 74, "corto"), (1655, 1085, 88, "rizo"))):
            y = y - bote * (1 + 0.3 * n) + 4 * math.sin(t * 1.3 + n * 2)
            x = x + 7 * math.sin(t * 0.8 + n)
            elipse = lambda cx, cy, a, b: cv2.ellipse(capa, (int(cx * q * 8), int(cy * q * 8)), (int(a * q * 8), int(b * q * 8)), 0, 0, 360, 255, -1, cv2.LINE_AA, 3)
            elipse(x, y, r, r * 1.08)
            elipse(x, y + r * 1.9, r * 1.6, r)
            elipse(x - r, y + 6, r * 0.2, r * 0.26)
            elipse(x + r, y + 6, r * 0.2, r * 0.26)
            if pelo == "monos":
                elipse(x - r * 0.72, y - r * 0.95, r * 0.42, r * 0.42)
                elipse(x + r * 0.72, y - r * 0.95, r * 0.42, r * 0.42)
            elif pelo == "rizo":
                for j in range(9):
                    a = math.pi * (1 + j / 8)
                    elipse(x + r * 0.95 * math.cos(a), y + r * 1.0 * math.sin(a), r * 0.30, r * 0.30)
            else:
                elipse(x + r * 0.2, y - r * 1.02, r * 0.16, r * 0.3)
        forma = cv2.resize(cv2.GaussianBlur(capa, (0, 0), 2.2 * k), salida.shape[1::-1]).astype(np.float32)[..., None] / 255
        halo = cv2.resize(cv2.GaussianBlur(capa, (0, 0), 7 * k), salida.shape[1::-1]).astype(np.float32)[..., None] / 255
        salida *= 1 - forma
        salida += np.float32([10, 7, 9]) * forma + np.float32([20, 62, 110]) * np.clip(forma - halo, 0, 1) * 0.55
