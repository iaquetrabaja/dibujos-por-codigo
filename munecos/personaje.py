"""Un personaje: sus dibujos (poses), las medidas de su cara y cómo se deforma al moverse."""
import math
from pathlib import Path

import cv2
import numpy as np

from .camara import funde, pega_dibujo
from .cara import limpia_cara, pinta_cara
from .piernas import PiernaDibujada, dibuja_piernas
from .util import lee_imagen, lee_json

ABIERTAS = 6  # dibujos en memoria a la vez; cada uno ocupa unos 25 MB
DETALLE = 2   # la cara se pinta al doble de tamaño y luego se reduce: líneas más limpias


class Pose:
    def __init__(self, carpeta, datos, cara_comun, corte):
        self.cara = {**cara_comun, **datos["cara"]}
        self.suelo = datos["suelo"]                          # punto del dibujo que toca el suelo: [x, y]
        self.cuello = datos["cuello"]                        # [x, y donde empieza el cuerpo, y donde empieza la cabeza]
        self.escala = datos.get("escala", 1.0)
        self.hueco_foto = datos.get("hueco_foto")            # 4 esquinas de lo que lleva en la mano
        self.colgantes = datos.get("colgantes", {})
        self.anda = datos.get("piernas", False)
        self.carpeta, self.datos, self.corte = carpeta, datos, corte
        self.color = None                                    # el dibujo no se abre hasta que hace falta

    def abre(self):
        carpeta, datos, corte = self.carpeta, self.datos, self.corte
        dibujo = lee_imagen(carpeta / datos["imagen"], con_alfa=True)
        alto, ancho = dibujo.shape[:2]
        if self.anda:                                        # las piernas del dibujo se cambian por las que andan
            corte = np.array([[0, corte]] if isinstance(corte, (int, float)) else corte, float)
            limite = np.interp(np.arange(ancho), corte[:, 0], corte[:, 1])
            dibujo[..., 3] = dibujo[..., 3] * np.clip(limite - np.arange(alto)[:, None], 0, 1)
        # Sin esto, el color del fondo asoma por el borde al reducir.
        self.alfa = cv2.resize(dibujo[..., 3], (ancho * DETALLE, alto * DETALLE), interpolation=cv2.INTER_CUBIC)
        self.color = cv2.resize(dibujo[..., :3], (ancho * DETALLE, alto * DETALLE), interpolation=cv2.INTER_CUBIC)
        self._fotos = {}
        limpia = self.color.astype(np.float32)
        limpia_cara(limpia, self.cara, DETALLE)
        self.color = limpia.clip(0, 255).astype(np.uint8)

    def cierra(self):
        self.color = self.alfa = None

    def con_foto(self, foto):
        """El dibujo con la foto metida en la cartulina blanca. Los dedos que la sujetan quedan por delante."""
        if foto is None or not self.hueco_foto:
            return self.color
        if id(foto) not in self._fotos:
            dibujo = self.color.astype(np.float32)
            esquinas = np.float32(self.hueco_foto) * DETALLE
            alto, ancho = foto.shape[:2]
            matriz = cv2.getPerspectiveTransform(np.float32([[0, 0], [ancho, 0], [ancho, alto], [0, alto]]), esquinas)
            tamano = np.hypot(*(esquinas[1] - esquinas[0])) / ancho
            if tamano < 0.6:
                foto_util = cv2.GaussianBlur(foto, (0, 0), 0.45 / tamano)
            else:
                foto_util = foto
            medida = dibujo.shape[1::-1]
            capa = cv2.warpPerspective(foto_util, matriz, medida, borderMode=cv2.BORDER_REPLICATE)
            zona = np.zeros(medida[::-1], np.uint8)
            cv2.fillPoly(zona, [np.int32(esquinas)], 255)
            blanco = ((dibujo.min(2) > 185) & (zona > 0)).astype(np.uint8)
            blanco = cv2.morphologyEx(blanco, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            blanco = cv2.GaussianBlur(cv2.erode(blanco * 255, np.ones((5, 5), np.uint8)), (0, 0), 1.2)
            funde(dibujo, capa, blanco.astype(np.float32) / 255)
            self._fotos[id(foto)] = dibujo.clip(0, 255).astype(np.uint8)
        return self._fotos[id(foto)]


class Personaje:
    def __init__(self, archivo):
        archivo = Path(archivo)
        self.datos = lee_json(archivo)
        self.carpeta = archivo.parent
        self.alto = self.datos["alto"]                       # píxeles que mide de pie en el dibujo base
        self.piernas = self.datos.get("piernas")
        self._poses, self._piezas, self._abiertas = {}, {}, []
        if self.piernas:
            self.pierna = PiernaDibujada(lee_imagen(self.carpeta / self.piernas["imagen"], con_alfa=True), self.piernas)

    def pose(self, nombre):
        if nombre not in self._poses:
            if nombre not in self.datos["poses"]:
                raise SystemExit(f"{self.datos['nombre']} no tiene la pose '{nombre}'. Tiene: {', '.join(self.datos['poses'])}")
            datos = self._completa(self.datos["poses"][nombre])
            corte = self.piernas["corte"] if self.piernas else None
            self._poses[nombre] = Pose(self.carpeta, datos, self.datos["cara"], corte)
        return self._poses[nombre]

    def _completa(self, datos):
        """Una pose con "entre": [A, B, 0.5] saca sus medidas de las otras dos."""
        if "entre" not in datos:
            return datos
        nombre_a, nombre_b, u = datos["entre"]
        extremos = []
        for nombre in (nombre_a, nombre_b):
            pose = self.datos["poses"][nombre]
            extremos.append({**pose, "cara": {**self.datos["cara"], **pose["cara"]}})
        return {**_a_medias(*extremos, u), **{c: v for c, v in datos.items() if c != "entre"}}

    def intermedios(self, de, a):
        """Dibujos que hay que enseñar entre dos poses. Valen también al revés."""
        tabla = self.datos.get("intermedios", {})
        if f"{de}>{a}" in tabla:
            return tabla[f"{de}>{a}"]
        return list(reversed(tabla.get(f"{a}>{de}", [])))

    def ojos_en_el_mundo(self, x, suelo, alto, nombre_pose, espejo):
        """Punto medio entre los ojos: los demás lo usan para mirarle a la cara."""
        pose = self.pose(nombre_pose)
        k = alto / self.alto * pose.escala
        centros = np.array([ojo["centro"] for ojo in pose.cara["ojos"]], float).mean(0)
        return x + (centros[0] - pose.suelo[0]) * k * (-1 if espejo else 1), suelo + (centros[1] - pose.suelo[1]) * k

    def cabeza_de(self, nombre_pose):
        """Dónde queda la cabeza respecto a los pies, en píxeles de la ficha: (hacia un lado, altura)."""
        pose = self.pose(nombre_pose)
        centros = np.array([ojo["centro"] for ojo in pose.cara["ojos"]], float).mean(0)
        return (centros - pose.suelo) * pose.escala

    def boca_en_el_mundo(self, x, suelo, alto, nombre_pose, espejo):
        pose = self.pose(nombre_pose)
        k, (bx, by) = alto / self.alto * pose.escala, pose.cara["boca"]["centro"]
        return x + (bx - pose.suelo[0]) * k * (-1 if espejo else 1), suelo + (by - pose.suelo[1]) * k

    def dibuja(self, lienzo, camara, x, suelo, alto, *, pose="base", boca="cerrada", mirada=(0, 0), cierre=0.0,
               animo=None, cabeza=0.0, inclina=0.0, respira=0.0, estira=1.0, espejo=False, sube=0.0,
               pies=None, balanceo=0.0, foto=None, pelo=0.0):
        """
        x, suelo   dónde pisa, en el mundo          alto     altura en el mundo
        cabeza     giro de la cabeza en grados      inclina  cuánto se echa hacia delante la parte de arriba (píxeles)
        respira    cuánto sube el pecho (píxeles)   estira   1 = normal, menos = agachado, más = estirado
        sube       cuánto se levanta del suelo      pies     posición de cada pie, si tiene piernas por código
        """
        p = self.pose(pose)
        if p.color is None:
            p.abre()
            self._abiertas.append(p)
            if len(self._abiertas) > ABIERTAS:
                self._abiertas.pop(0).cierra()
        escala = alto / self.alto * p.escala
        lado = -1 if espejo else 1
        if p.anda:
            dibuja_piernas(lienzo, camara, self.piernas, self.pierna, escala, x, suelo, sube,
                           pies or [(x, 0, 0), (x, 0, 0)], lado)

        dibujo = p.con_foto(foto).astype(np.float32)
        pinta_cara(dibujo, p.cara, DETALLE, boca, (mirada[0] * lado, mirada[1]), cierre,
                   animo or dict(ceja=(0, 0), parpado=0))
        k = escala * camara.zoom                             # píxeles de pantalla por píxel de dibujo
        px, py = camara.punto(x, suelo - sube)
        self._deforma(lienzo, dibujo, p, px, py, k, lado, cabeza, inclina / escala, respira / escala, estira, pelo)

        def lugar(punto):
            """De un punto del dibujo a la pantalla, contando con que se inclina y se estira."""
            u, v = punto[0] - p.suelo[0], (punto[1] - p.suelo[1]) * estira
            arriba = min(max(-v / self.alto, 0), 1.3)
            return px + (u + inclina / escala * arriba) * k * lado, py + (v - respira / escala * arriba) * k

        for nombre, sitio in p.colgantes.items():
            self._cuelga(lienzo, nombre, lugar(sitio), k, lado, balanceo)

    def _deforma(self, lienzo, dibujo, p, px, py, k, lado, cabeza, inclina, respira, estira, pelo=0.0):
        """Coloca el dibujo doblándolo con suavidad: inclinar, respirar, girar la cabeza y estirar."""
        alto, ancho = p.alfa.shape[0] / DETALLE, p.alfa.shape[1] / DETALLE
        margen = 40 + abs(inclina) * k * 1.4
        izquierda = (p.suelo[0] if lado > 0 else ancho - p.suelo[0]) * k * 1.1 + margen
        derecha = (ancho - p.suelo[0] if lado > 0 else p.suelo[0]) * k * 1.1 + margen
        x0, x1 = max(0, int(px - izquierda)), min(lienzo.shape[1], int(px + derecha))
        y0 = max(0, int(py - p.suelo[1] * k * max(estira, 1) * 1.05 - margen))
        y1 = min(lienzo.shape[0], int(py + (alto - p.suelo[1]) * k + margen))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        u = (xx - px) / k * lado * math.sqrt(estira)
        v = (yy - py) / k / estira
        arriba = np.clip(-v / self.alto, 0, 1.3)             # 0 en los pies, 1 en la cabeza
        u = u - inclina * arriba
        v = v + respira * np.clip(arriba, 0, 1)
        dx, dy = u + p.suelo[0], v + p.suelo[1]

        cuello_x, cuello_y, cabeza_y = p.cuello
        peso = np.clip((cuello_y - dy) / max(cuello_y - cabeza_y, 1), 0, 1)
        giro = np.deg2rad(-cabeza) * peso * peso * (3 - 2 * peso)
        rx, ry = dx - cuello_x, dy - cuello_y
        dx = cuello_x + rx * np.cos(giro) - ry * np.sin(giro)
        dy = cuello_y + rx * np.sin(giro) + ry * np.cos(giro)

        if pelo:                                             # el gorro se va de lado y el pelo del cuerpo tiembla
            ojos_y = min(ojo["centro"][1] - ojo["radio"][1] for ojo in p.cara["ojos"])
            gorro = np.clip((ojos_y - 20 - dy) / 150, 0, 1)
            barriga = np.exp(-((arriba - 0.36) / 0.16) ** 2)
            dx = dx - pelo * 13 * gorro * gorro
            dy = dy + pelo * 5 * barriga

        fuente, alfa, detalle = dibujo, p.alfa, DETALLE
        if k < DETALLE * 0.6:                                # se ve pequeño: reducir antes evita dientes de sierra
            factor = max(k * 1.25, 0.15) / DETALLE
            medida = (max(1, round(fuente.shape[1] * factor)), max(1, round(fuente.shape[0] * factor)))
            fuente = cv2.resize(fuente, medida, interpolation=cv2.INTER_AREA)
            alfa = cv2.resize(alfa, medida, interpolation=cv2.INTER_AREA)
            detalle = DETALLE * factor
        mapa_x, mapa_y = (dx * detalle).astype(np.float32), (dy * detalle).astype(np.float32)
        capa = cv2.remap(fuente, mapa_x, mapa_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mascara = cv2.remap(alfa, mapa_x, mapa_y, cv2.INTER_LINEAR, borderValue=0).astype(np.float32) / 255
        funde(lienzo, capa, mascara, x0, y0)

    def _cuelga(self, lienzo, nombre, sitio, k, lado, angulo):
        """Objeto que se balancea desde un punto (un cazo, unas llaves...)."""
        datos = self.datos["colgantes"][nombre]
        if nombre not in self._piezas:
            self._piezas[nombre] = lee_imagen(self.carpeta / datos["imagen"], con_alfa=True).astype(np.float32)
        pieza = self._piezas[nombre]
        k = k * datos["escala"]
        c, s = math.cos(math.radians(angulo)) * k, math.sin(math.radians(angulo)) * k
        gx, gy = datos["gancho"]
        matriz = np.float32([[c * lado, -s, sitio[0] - c * lado * gx + s * gy],
                             [s * lado, c, sitio[1] - s * lado * gx - c * gy]])
        pega_dibujo(lienzo, pieza, matriz)


def _a_medias(a, b, u):
    """Mezcla los números de dos fichas iguales; lo que no sea número o falte en una, se queda como en 'a'."""
    if isinstance(a, dict) and isinstance(b, dict):
        return {c: _a_medias(a[c], b[c], u) for c in a if c in b}
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [_a_medias(x, y, u) for x, y in zip(a, b)]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * u
    return a
