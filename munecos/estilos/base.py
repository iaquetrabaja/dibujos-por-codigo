"""Lo que comparten todos los estilos.

Un estilo es una Escena que dibuja de otra manera. El guion, las posturas, las voces y la cámara no cambian.
Hay dos sitios donde meter mano:
  1. hornea_muneco / hornea_capa: transforman cada dibujo UNA vez, al cargarlo (se guarda en una caché).
  2. compone: junta las capas de cada fotograma. Cada muñeco y cada trozo de decorado llega suelto,
     así que se puede tratar por separado antes de pegarlo.
"""
import hashlib
import math
import os
import random
import tempfile
from pathlib import Path

import cv2
import numpy as np

from .. import escena as _escena
from .. import personaje as _personaje
from ..camara import Camara, pega_capa
from ..escena import Escena
from ..personaje import DETALLE, Personaje
from ..util import lee_imagen

CACHE = Path(tempfile.gettempdir()) / "munecos-estilos"


_personaje.ABIERTAS = 2                                      # dibujos en memoria a la vez


def _lee(archivo):
    if archivo.exists():
        with np.load(archivo) as d:
            return d["color"], (d["alfa"] if "alfa" in d else None)


def _guarda(archivo, color, alfa):
    CACHE.mkdir(exist_ok=True)
    a_medias = archivo.with_suffix(f".{os.getpid()}.npz")
    np.savez_compressed(a_medias, color=color, **({} if alfa is None else {"alfa": alfa}))
    os.replace(a_medias, archivo)                             # con su nombre definitivo, solo si está entero
    return color, alfa


_pinta_cara = _personaje.pinta_cara


def _pinta_cara_con_acabado(lienzo, cara, escala, boca, mirada, cierre, animo):
    """Igual que la de siempre, pero deja que el estilo retoque antes y después (sombra, textura de hilo...)."""
    # Si el ánimo agranda los ojos o la boca, los retoques tienen que saberlo.
    crece, grande = animo.get("ojo", 1), animo.get("grande", 1)
    ojos = [dict(o, radio=[r * crece for r in o["radio"]]) for o in cara["ojos"]]
    if "_antes" in cara or "_despues" in cara:
        x, y = cara["boca"]["centro"]
        ancho = cara["boca"]["ancho"]
        medida = dict(cara, ojos=ojos, boca=dict(cara["boca"], ancho=ancho * grande ** 1.35, centro=[x, y + ancho * 0.12 * (grande - 1)]))
    if "_antes" in cara:
        cara["_antes"](lienzo, medida)
    cara.get("_pinta", _pinta_cara)(lienzo, cara, escala, boca, mirada, cierre, animo)
    if "_despues" in cara:
        cara["_despues"](lienzo, medida)


_personaje.pinta_cara = _pinta_cara_con_acabado


def _personaje_de(estilo):
    """Un Personaje cuyos dibujos pasan por el estilo al cargarse."""
    class PersonajeConEstilo(Personaje):
        def pose(self, nombre):
            if nombre not in self._poses:
                p = super().pose(nombre)
                p.abre = self._con_estilo(p, p.abre, p.cara)
            return self._poses[nombre]

        def _con_estilo(self, p, abre, cara):
            """El dibujo se transforma al abrirlo; la cara retocada se guarda, porque el dibujo puede cerrarse y abrirse más veces."""
            retocada = {}

            def abre_y_transforma():
                p.cara = dict(cara)
                # Quien sale más pequeño en el mundo necesita líneas más gordas para que se vean igual.
                alto = next(a.alto for a in estilo.actores.values() if a.dibujo is self)
                p.gordo = round(min(max(0.62 * self.alto / alto, 1), 1.6), 2)
                archivo = estilo._archivo(p.gordo, (p.carpeta / p.datos["imagen"]).read_bytes(), p.datos, p.corte, self.datos["poses"])
                hecho = _lee(archivo)
                if hecho:                                     # ya transformado: ni siquiera hace falta abrir el original
                    (p.color, p.alfa), p._fotos = hecho, {}
                else:
                    abre()
                    p.muestra = self._muestra()
                    p.color, p.alfa = _guarda(archivo, *estilo.hornea_muneco(p.color, p.alfa, p))
                if not retocada:
                    estilo.retoca_cara(p)
                    retocada.update(p.cara)
                p.cara = dict(retocada)
            return abre_y_transforma

        def _deforma(self, lienzo, dibujo, p, px, py, *resto):
            """Por franjas: el resultado es el mismo y pide mucha menos memoria."""
            self.colocado = px, py, *resto                    # para poder pegar algo a una mano (ver sitio)
            franja = 360
            for y in range(0, lienzo.shape[0], franja):
                super()._deforma(lienzo[y:y + franja], dibujo, p, px, py - y, *resto)

        def sitio(self, p, punto):
            """Dónde ha quedado en pantalla un punto del dibujo, con el cuerpo ya inclinado y estirado."""
            px, py, k, lado, _, inclina, _, estira = self.colocado[:8]
            u, v = punto[0] - p.suelo[0], punto[1] - p.suelo[1]
            return np.array([px + (u + inclina * min(max(-v / self.alto, 0), 1.3)) * k * lado / math.sqrt(estira), py + v * k * estira])

        def _muestra(self):
            """Unos miles de colores del primer dibujo del muñeco."""
            if not hasattr(self, "_colores"):
                primera = next(iter(self.datos["poses"].values()))
                dibujo = lee_imagen(self.carpeta / primera["imagen"], con_alfa=True)
                limpio = sin_lineas(dibujo[..., :3], 11)[cv2.erode(dibujo[..., 3], np.ones((9, 9), np.uint8)) > 200]
                self._colores = limpio[np.random.default_rng(1).integers(0, len(limpio), 12000)]
            return self._colores
    return PersonajeConEstilo


class EscenaConEstilo(Escena):
    nombre = ""
    por_segundo = 24          # cuántas veces por segundo cambian los muñecos (12 = "a doses")
    camara_por_segundo = 24

    def __init__(self, archivo, tamano=(1920, 1080), prepara=False):
        """prepara: transforma ya todas las posturas. Sin eso, cada una se transforma la primera vez que sale."""
        original = _escena.Personaje
        _escena.Personaje = _personaje_de(self)              # solo mientras se crean los actores
        try:
            super().__init__(archivo)
        finally:
            _escena.Personaje = original
        self.tamano = tamano
        self.k = tamano[1] / 1080                            # para que los grosores valgan a cualquier tamaño
        if prepara:
            self._hornea_munecos()
        hechas = {}
        for capas in self.decorados.values():                # varios fondos pueden compartir el mismo dibujo
            for i, capa in enumerate(capas):
                imagen = capa["imagen"]
                if id(imagen) not in hechas:
                    alfa = imagen[..., 3] if imagen.shape[2] == 4 else None
                    color, alfa = self._con_cache(self.hornea_capa, imagen[..., :3], alfa, i)
                    hechas[id(imagen)] = imagen, color if alfa is None else np.dstack([color, alfa])
                capa["imagen"] = hechas[id(imagen)][1]
        del hechas
        self.prepara_estilo()

    # ---- lo que cambia cada estilo
    def hornea_muneco(self, color, alfa, pose):
        return color, alfa

    def hornea_capa(self, color, alfa, i):
        return color, alfa

    def retoca_cara(self, pose):
        """Para cambiar grosores y colores de ojos y boca (pose.cara)."""

    def prepara_estilo(self):
        """Texturas y tablas que se calculan una vez."""

    def compone(self, camara, plano, t):
        raise NotImplementedError

    # ---- herramientas
    def _hornea_munecos(self):
        """Transforma todas las posturas que salen antes de cargar nada más: es lo que más memoria pide."""
        todas = []
        for quien, actor in self.actores.items():
            nombres = [nombre for _, nombre in actor.poses]
            nombres += [foto["pose"] for foto in self.datos.get("fotos", {}).values() if foto.get("de") == quien]
            for de, a in zip(nombres, nombres[1:]):
                nombres = nombres + actor.dibujo.intermedios(de, a)
            todas += [(actor.dibujo, nombre) for nombre in dict.fromkeys(nombres)]
        for i, (dibujo, nombre) in enumerate(todas):
            print(f"\r  preparando los dibujos {i + 1} de {len(todas)}", end="", flush=True)
            p = dibujo.pose(nombre)
            p.abre()
            p.cierra()
        print(flush=True)

    def _archivo(self, *cosas):
        """El nombre en la caché: cambia si cambia el dibujo, sus medidas o el código del estilo."""
        h = hashlib.md5()
        for modulo in type(self).__mro__:
            if modulo.__module__.startswith(__package__):
                h.update(Path(__import__(modulo.__module__, fromlist="x").__file__).read_bytes())
        for cosa in cosas:
            h.update(cosa if isinstance(cosa, bytes) else str(cosa).encode())
        return CACHE / f"{self.nombre}-{h.hexdigest()[:16]}.npz"

    def _con_cache(self, funcion, color, alfa, extra):
        archivo = self._archivo(color[::7, ::7].tobytes(), b"" if alfa is None else alfa[::7, ::7].tobytes(), extra)
        return _lee(archivo) or _guarda(archivo, *funcion(color, alfa, extra))

    def a_golpes(self, t, veces=None):
        """El mismo instante, pero redondeado: así el dibujo cambia 12 veces por segundo y no 24."""
        veces = veces or self.por_segundo
        return math.floor(t * veces + 1e-3) / veces + 1e-4

    def cuadro(self, t):
        plano = self.plano_en(t)
        self.capas = self.decorados[plano.get("fondo")]
        tc = max(self.a_golpes(t, self.camara_por_segundo), plano["inicio"] + 1e-4)
        ta = max(self.a_golpes(t), plano["inicio"] + 1e-4)
        if getattr(self, "_ultimo", (None,))[0] != (tc, ta):  # si nada ha cambiado, vale el fotograma anterior
            self._ultimo = (tc, ta), self.compone(self.camara_en(plano, tc), plano, ta).clip(0, 255).astype(np.uint8)
        return self._ultimo[1]

    def capas_sueltas(self, camara, plano, t, delante=None):
        """Da (tipo, nombre, lienzo, factor) de lejos a cerca. lienzo: color ya multiplicado por su transparencia y alfa 0-1."""
        for i, capa in enumerate(self.capas):
            if capa["factor"] <= 1:
                yield self._capa_suelta(camara, i)
        for actor in sorted(self.actores.values(), key=lambda a: a.suelo):
            x = camara.punto(actor.camina(t)[0], actor.suelo)[0]
            if abs(x - self.tamano[0] / 2) > self.tamano[0] / 2 + actor.alto * camara.zoom * 0.75:
                continue                                     # está fuera de la pantalla: ni se dibuja
            lienzo = self.vacio()
            self._actua(lienzo, camara, actor, plano, t)
            if lienzo[..., 3].any():
                yield "muneco", actor.nombre, lienzo, 1.0
            del lienzo
        for i, capa in enumerate(self.capas):
            if capa["factor"] > 1:
                yield self._capa_suelta(camara, i)

    def _capa_suelta(self, camara, i):
        capa = self.capas[i]
        matriz = camara.matriz_de_capa(capa["x"], capa["y"], capa["ancho"], capa["imagen"], capa["factor"], capa["espejo"])
        if capa["imagen"].shape[2] == 3:
            lienzo = np.zeros((self.tamano[1], self.tamano[0], 3), np.float32)
            pega_capa(lienzo, capa["imagen"], matriz, self.desenfoque(capa, camara))
            return "fondo", i, lienzo, capa["factor"]
        lienzo = self.vacio()
        pega_capa(lienzo, capa["imagen"], matriz, self.desenfoque(capa, camara))
        return "capa", i, lienzo, capa["factor"]

    def desenfoque(self, capa, camara):
        return 0

    def vacio(self):
        return np.zeros((self.tamano[1], self.tamano[0], 4), np.float32)

    def copos(self, camara, t, cuantos=None, lejos=(1.6, 60, 18), cerca=(6.6, 230, 78)):
        """(x, y, radio, número) de cada copo de nieve en pantalla."""
        ancho, alto = 1920, 1080
        azar = random.Random(7)
        for i in range(self.datos.get("nieve", 0) if cuantos is None else cuantos):
            c = azar.random() ** 2
            radio, baja, lado = (a + (b - a) * c for a, b in zip(lejos, cerca))
            x = azar.random() * ancho + lado * t + 22 * math.sin(t * (0.6 + c) + azar.random() * 6)
            y = azar.random() * alto + baja * t
            x -= camara.izquierda * camara.zoom / self.k * (0.2 + 0.5 * c)
            yield (x % ancho) * self.k, (y % alto) * self.k, radio * self.k, i

    def golpe(self, plano, t):
        """Segundos desde el golpe de cámara de este plano, o None."""
        for m in plano["toma"].movimientos:
            if m["mueve"] == "golpe" and t >= plano["toma"].inicio + m.get("t", 0):
                return t - plano["toma"].inicio - m.get("t", 0)
        return None

    def cara_de(self, camara, plano, t):
        """Dónde está en pantalla la cara de quien manda en el plano."""
        actor = self.actores[plano.get("habla") or next(iter(self.actores))]
        return camara.punto(*actor.dibujo.ojos_en_el_mundo(actor.camina(t)[0], actor.suelo, actor.alto, actor.postura(t)[0], actor.espejo))

    def voz_en(self, t):
        """(plano, segundos desde que empieza a hablar, duración) de quien habla o acaba de hablar en t."""
        plano = self.plano_en(t)
        if not plano.get("voz") or t < plano["voz_inicio"]:
            return None
        return plano, t - plano["voz_inicio"], len(plano["voz"]) / self.fps


# ---------------------------------------------------------------- texturas

def ruido(alto, ancho, escala, semilla, octavas=1):
    """Manchas suaves entre 0 y 1. escala: tamaño de la mancha en píxeles."""
    azar, total, peso = np.random.default_rng(semilla), np.zeros((alto, ancho), np.float32), 0.0
    for o in range(octavas):
        e = max(escala / 2 ** o, 1)
        base = azar.random((int(alto / e) + 3, int(ancho / e) + 3), np.float32)
        total += cv2.resize(base, (ancho, alto), interpolation=cv2.INTER_CUBIC) / 2 ** o
        peso += 1 / 2 ** o
    total /= peso
    return np.clip((total - 0.5) * (1.6 + 0.2 * octavas) + 0.5, 0, 1)


def hoja_de_papel(alto, ancho, semilla=1, fibras=1.0, grano=1.0):
    """Relieve de un papel: grano a tres tamaños y fibras cortas. Media 1, para multiplicar.

    La receta (ruido fijo a tres escalas más fibras) es la de "teded-editorial-cutout",
    de doorlessai/explainer-video (MIT): https://github.com/doorlessai/explainer-video
    """
    azar = np.random.default_rng(semilla)
    fino = cv2.GaussianBlur(azar.normal(0, 1, (alto, ancho)).astype(np.float32), (0, 0), 0.8)
    medio = cv2.GaussianBlur(azar.normal(0, 1, (alto, ancho)).astype(np.float32), (0, 0), 2.4)
    papel = fino / fino.std() * 0.020 + medio / medio.std() * 0.014 + (ruido(alto, ancho, 90, semilla + 1, 2) - 0.5) * 0.05
    papel *= grano
    capa = np.zeros((alto, ancho), np.float32)
    for _ in range(int(alto * ancho / 2600 * fibras)):
        x, y, a = azar.random() * ancho, azar.random() * alto, azar.random() * 6.28
        curva, largo = azar.normal(0, 0.5), 8 + azar.random() * 22
        puntos = [(x + math.cos(a + curva * u) * largo * u, y + math.sin(a + curva * u) * largo * u) for u in (0, .33, .66, 1)]
        cv2.polylines(capa, [np.int32(np.array(puntos) * 8)], False, float(azar.choice([-1, 1]) * (0.3 + azar.random() * 0.7)), 1, cv2.LINE_AA, 3)
    return 1 + papel + cv2.GaussianBlur(capa, (0, 0), 0.6) * 0.075


def sin_lineas(color, grosor):
    """Quita las líneas oscuras finas: cada una se tapa con el color de al lado."""
    nucleo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grosor, grosor))
    return cv2.morphologyEx(color, cv2.MORPH_CLOSE, nucleo)


def zonas(color, dentro, cuantas, suave, minimo, semilla=3, saturacion=1.0, muestra=None):
    """Reparte el dibujo en pocas zonas de color liso y contornos limpios.

    muestra: colores de otro dibujo del mismo muñeco; así todas sus posturas salen con los mismos tonos.
    Devuelve (mapa de zonas, color de cada zona, ordenadas de oscura a clara)."""
    def a_lab(imagen):
        v = cv2.cvtColor(imagen, cv2.COLOR_BGR2LAB).astype(np.float32)
        v[..., 1:] = (v[..., 1:] - 128) * 1.5
        return v
    lab = a_lab(color)
    puntos = lab[dentro] if muestra is None else a_lab(muestra[None])[0]
    azar = np.random.default_rng(semilla)
    prueba = puntos[azar.integers(0, len(puntos), min(24000, len(puntos)))]
    cv2.setRNGSeed(semilla)
    _, _, centros = cv2.kmeans(prueba, cuantas, None, (3, 40, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    centros = centros[np.argsort(centros[:, 0])]
    mejor, mapa = np.full(color.shape[:2], -1, np.float32), np.zeros(color.shape[:2], np.uint8)
    cerca = np.full(color.shape[:2], 1e9, np.float32)
    duro = np.zeros(color.shape[:2], np.uint8)
    for i, c in enumerate(centros):
        d = ((lab - c) ** 2).sum(2)
        m = d < cerca
        duro[m], cerca[m] = i, d[m]
    duro = _sin_migas(duro, dentro, minimo)
    for i in range(cuantas):
        peso = cv2.GaussianBlur((duro == i).astype(np.float32), (0, 0), suave)
        m = peso > mejor
        mapa[m], mejor[m] = i, peso[m]
    mapa = _sin_migas(mapa, dentro, minimo)
    tonos = np.zeros((cuantas, 3), np.float32)
    if muestra is None:
        for i in range(cuantas):
            m = (mapa == i) & dentro
            tonos[i] = color[m].mean(0) if m.any() else 0
    else:
        suyo = ((puntos[:, None] - centros[None]) ** 2).sum(2).argmin(1)
        for i in range(cuantas):
            tonos[i] = muestra[suyo == i].mean(0) if (suyo == i).any() else 0
    if saturacion != 1:
        gris = tonos.mean(1, keepdims=True)
        tonos = np.clip(gris + (tonos - gris) * saturacion, 0, 255)
    return mapa, tonos


def _sin_migas(mapa, dentro, minimo):
    """Los trocitos pequeños pasan a ser de la zona vecina."""
    fuera = np.zeros(mapa.shape, np.uint8)
    mapa = np.where(dentro, mapa, 255).astype(np.uint8)
    for i in np.unique(mapa[dentro]):
        _, grupos, datos, _ = cv2.connectedComponentsWithStats((mapa == i).astype(np.uint8), connectivity=4)
        malos = np.where(datos[:, 4] < minimo)[0]
        fuera[np.isin(grupos, malos[malos > 0])] = 1
    fuera[~dentro] = 1
    if not fuera.any() or fuera.all():
        return mapa
    _, cerca = cv2.distanceTransformWithLabels(fuera, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    tabla = np.zeros(cerca.max() + 1, np.uint8)
    tabla[cerca[fuera == 0]] = mapa[fuera == 0]
    return tabla[cerca]


def mueve(imagen, dx, dy, relleno=0.0):
    return cv2.warpAffine(imagen, np.float32([[1, 0, dx], [0, 1, dy]]), imagen.shape[1::-1], borderMode=cv2.BORDER_CONSTANT, borderValue=relleno)


def pega(lienzo, capa):
    """Pone encima una capa que ya viene multiplicada por su transparencia."""
    lienzo *= 1 - capa[..., 3:]
    lienzo += capa[..., :3]
    return lienzo
