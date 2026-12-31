"""Cámara con perspectiva de verdad. Las mismas capas, pero puestas en un espacio de tres dimensiones.

Cada dibujo es una lámina de pie, a su distancia, y la nieve es un suelo tumbado. La cámara puede
girar alrededor de los muñecos, subir, bajar y acercarse. Todo son multiplicaciones de matrices:
no hace falta tarjeta gráfica. Con más de 8 o 10 grados se nota que los muñecos son planos.

En el guion, cada plano puede llevar:
  "camara3d": {"gira": [-4, 4], "inclina": [0, -3], "sube": [0, 60], "avanza": [0, 0.1], "vertigo": [0, 0.4], "tarda": 2}
Cada pareja es [cómo empieza, cómo acaba]. Los giros van en grados.
"""
import math

import cv2
import numpy as np

from . import remate
from .camara import Camara, pega_capa
from .escena import Escena
from .luz import ilumina, recuadro, sombra_en_el_suelo
from .util import mezcla, suave

SOBRA = 1.28                 # se dibuja más ancho de lo que se ve, para tener margen al girar
FOCAL = 2100                 # como un objetivo normal: ni gran angular ni teleobjetivo
MOVIMIENTO = {"gira": [0, 0], "inclina": [0, 0], "sube": [0, 0], "avanza": [0, 0], "vertigo": [0, 0]}

# Movimientos que solo existen con perspectiva: se piden en "mueve", como los demás.
ATAJOS = {
    "subir": {"sube": [0, 150], "inclina": [0, 4.8]},
    "bajar": {"sube": [150, 0], "inclina": [4.8, 0]},
    "grua": {"sube": [170, 0], "inclina": [5.5, 0], "gira": [-5, 2]},
    "girar": {"gira": [-5, 5]},
}


class Escena3D(Escena):
    def _vista(self, plano, t):
        """Valores del movimiento en el instante t."""
        mueve = plano.get("mueve", [])
        pedido = dict(MOVIMIENTO)
        for m in mueve if isinstance(mueve, list) else [mueve]:
            m = {"mueve": m} if isinstance(m, str) else m
            if m["mueve"] in ATAJOS:
                pedido.update(ATAJOS[m["mueve"]], **{c: m[c] for c in ("t", "tarda") if c in m})
        pedido.update(plano.get("camara3d", {}))
        dura = pedido.get("tarda", plano["fin"] - plano["inicio"])
        u = suave((t - plano["inicio"] - pedido.get("t", 0)) / dura)
        return {nombre: mezcla(*pedido[nombre], u) for nombre in MOVIMIENTO}

    def cuadro(self, t):
        plano = self.plano_en(t)
        if "foto_fija" in plano or "portada" in plano:
            return super().cuadro(t)
        self.capas = self.decorados[plano.get("fondo")]
        vista = self._vista(plano, t)
        real = self.camara_en(plano, t)
        ancho, alto = (int(v * SOBRA) // 2 * 2 for v in self.tamano)
        camara = Camara(real.x, real.y, real.ancho * ancho / self.tamano[0], (ancho, alto))
        camara.mundo = self.mundo

        horizonte = camara.punto(0, self.datos.get("horizonte", 550))[1]
        delante = max(a.suelo for a in self.actores.values())
        pies = camara.punto(0, delante)[1] - horizonte       # altura de la cámara sobre la nieve
        lente = Lente(vista, (ancho / 2, horizonte), pies, camara, self.tamano)

        lienzo = np.zeros((self.tamano[1], self.tamano[0], 3), np.float32)
        vacio = lambda: np.zeros((alto, ancho, 4), np.float32)
        actores, suelo = sorted(self.actores.values(), key=lambda a: a.suelo), None
        munecos = []
        for actor in actores:
            muneco = vacio()
            self._actua(muneco, camara, actor, plano, t)
            if recuadro(muneco) is not None:
                munecos.append((actor, muneco))
        for capa in self.capas:
            if capa["factor"] > 1:
                continue
            hoja = np.zeros((alto, ancho, 3), np.float32) if capa["imagen"].shape[2] == 3 else vacio()
            borroso = capa["desenfoque"] + max(0, camara.zoom - 1.3) * 3.2 * (1.15 - capa["factor"])
            pega_capa(hoja, capa["imagen"], camara.matriz_de_capa(capa["x"], capa["y"], capa["ancho"], capa["imagen"],
                                                                 capa["factor"], capa["espejo"]), min(borroso, 9))
            if capa["suelo"]:
                self._sombras_de_arboles(hoja, camara)
                self._huellas(hoja, camara, t)
                for actor, muneco in munecos:
                    sombra_en_el_suelo(hoja, muneco, self.luz, camara, actor.camina(t)[0], actor.suelo,
                                       actor.dibujo.datos.get("ancho_pies", 0.22) * actor.alto)
                hoja[:max(int(horizonte) + 3, 0)] = 0        # por encima del horizonte no hay suelo
                lente.pega_suelo(lienzo, hoja)
            else:
                lente.pega(lienzo, hoja, lente.lamina(capa["factor"]))
        for actor, muneco in munecos:
            ilumina(muneco, self.luz, camara.zoom)
            cerca = (camara.punto(0, actor.suelo)[1] - horizonte) / pies
            lente.pega(lienzo, muneco, lente.lamina(cerca))
        aire = vacio()
        self._polvo_de_pasos(aire, camara, t)
        self._nieve_que_cae(aire, camara, t)
        self._vaho(aire, camara, t)
        if recuadro(aire) is not None:
            lente.pega(lienzo, aire, lente.lamina(1.0))
        for capa in self.capas:
            if capa["factor"] > 1:
                hoja = vacio()
                pega_capa(hoja, capa["imagen"], camara.matriz_de_capa(capa["x"], capa["y"], capa["ancho"], capa["imagen"],
                                                                     capa["factor"], capa["espejo"]), capa["desenfoque"])
                if recuadro(hoja) is not None:
                    lente.pega(lienzo, hoja, lente.lamina(capa["factor"]))
        self._nieva(lienzo, real, t)
        self._barrido(lienzo, real, plano, t)
        lienzo *= self.vineta
        if plano.get("visor"):
            remate.visor(lienzo, t)
        self._destellos(lienzo, t)
        return lienzo.clip(0, 255).astype(np.uint8)


class Lente:
    """Calcula en qué forma se ve cada lámina desde la posición de la cámara."""

    def __init__(self, vista, centro, pies, camara, salida):
        self.centro, self.pies, self.salida = centro, pies, salida
        gira, inclina = math.radians(vista["gira"]), math.radians(vista["inclina"])
        c, s = math.cos(gira), math.sin(gira)
        de_lado = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        c, s = math.cos(inclina), math.sin(inclina)
        arriba = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        self.giro = arriba @ de_lado
        # Gira alrededor del centro del encuadre, a la distancia de los muñecos.
        medio = camara.salida_alto / 2 - centro[1]
        self.eje = np.array([0, medio, FOCAL])
        self.lejos = FOCAL * (1 - vista["avanza"]) * (1 - vista["vertigo"])
        self.focal = FOCAL * (1 - vista["vertigo"])          # si se acerca y abre a la vez: vértigo de verdad
        self.sitio = np.array([0, medio + vista["sube"] * camara.zoom, self.lejos])
        self.medio = medio

    def _matriz(self, columnas):
        """De la hoja dibujada a la pantalla."""
        quita = np.array([[1, 0, -self.centro[0]], [0, 1, -self.centro[1]], [0, 0, 1]])
        lente = np.array([[self.focal, 0, self.salida[0] / 2], [0, self.focal, self.salida[1] / 2 - self.medio], [0, 0, 1]])
        return lente @ columnas @ quita

    def lamina(self, factor):
        """Una lámina de pie. factor 1 = a la altura de los muñecos, 0.5 = el doble de lejos."""
        z = FOCAL / factor
        fijo = self.giro @ (np.array([0, 0, z]) - self.eje) + self.sitio
        return self._matriz(np.column_stack([self.giro[:, 0] / factor, self.giro[:, 1] / factor, fijo]))

    def suelo(self):
        """El suelo, tumbado: cuanto más abajo en el dibujo, más cerca."""
        punto = self.giro * self.pies
        columnas = np.column_stack([punto[:, 0], punto[:, 1] - self.giro @ self.eje + self.sitio, punto[:, 2] * FOCAL])
        return self._matriz(columnas)

    def pega_suelo(self, lienzo, hoja):
        """Como pega, pero el suelo sigue más allá del borde de la hoja y se corta en el horizonte."""
        matriz = self.suelo()
        ancho, alto = self.salida
        capa = cv2.warpPerspective(hoja, matriz, self.salida, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        linea = [matriz @ (x, self.centro[1] + 3, 1) for x in (0, hoja.shape[1])]
        (xa, ya), (xb, yb) = [(p[0] / p[2], p[1] / p[2]) for p in linea]
        x = np.arange(ancho, dtype=np.float32)
        corte = ya + (x - xa) * (yb - ya) / (xb - xa)
        capa *= np.clip(np.arange(alto, dtype=np.float32)[:, None] - corte + 0.5, 0, 1)[..., None]
        lienzo *= 1 - capa[..., 3:]
        lienzo += capa[..., :3]

    def pega(self, lienzo, hoja, matriz):
        if hoja.shape[2] == 3:
            lienzo[:] = cv2.warpPerspective(hoja, matriz, self.salida, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            return
        capa = cv2.warpPerspective(hoja, matriz, self.salida, flags=cv2.INTER_LINEAR)
        lienzo *= 1 - capa[..., 3:]
        lienzo += capa[..., :3]
