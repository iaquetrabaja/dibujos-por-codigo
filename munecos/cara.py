"""Ojos, párpados, cejas y boca. Todo se pinta por código encima del dibujo.

Así la cara puede mirar, parpadear y hablar sin pedir un dibujo nuevo para cada gesto.
Las medidas de cada cara están en el JSON del personaje.
"""
import math

import cv2
import numpy as np

from .camara import funde, mancha, ovalo
from .util import color

BLANCO = (250, 250, 250)
DENTRO_DE_LA_BOCA = (38, 24, 92)
LENGUA = (118, 112, 226)
DIENTES = (246, 248, 250)

# Forma de la boca para cada grupo de letras: (ancho, alto), en proporción al ancho de la boca.
FORMAS = {
    "A": (0.92, 0.46), "E": (1.05, 0.28), "I": (1.10, 0.19), "O": (0.60, 0.45),
    "U": (0.42, 0.29), "F": (0.90, 0.13), "L": (0.92, 0.28),
}
# Bocas cerradas: cuánto se curva la línea (positivo = sonrisa).
LINEAS = {"cerrada": 0.05, "sonrisa": 0.26, "pena": -0.20, "recta": 0.0}

# Cada ánimo cambia cejas, párpados y boca en reposo.
#   ceja: (lado de la nariz, lado de fuera), en radios del ojo; positivo sube.
ANIMOS = {
    "normal":   dict(ceja=(0.00, 0.00), parpado=0.08, boca="cerrada"),
    "alegre":   dict(ceja=(0.25, 0.20), parpado=0.05, boca="sonrisa"),
    "sorpresa": dict(ceja=(0.60, 0.50), parpado=0.00, boca="O"),
    "enfado":   dict(ceja=(-0.45, 0.30), parpado=0.20, boca="pena"),
    "culpa":    dict(ceja=(0.50, -0.20), parpado=0.05, boca="recta"),
    "orgullo":  dict(ceja=(0.30, 0.45), parpado=0.38, boca="sonrisa"),
    "triste":   dict(ceja=(0.60, -0.40), parpado=0.38, boca="pena"),
    "susto":    dict(ceja=(0.75, 0.55), parpado=0.00, boca="recta"),
    "furia":    dict(ceja=(-0.60, 0.45), parpado=0.12, boca="pena"),
    "sospecha": dict(ceja=(-0.20, -0.10), otra_ceja=(0.75, 0.80), parpado=0.30, boca="recta"),
    "grito":    dict(ceja=(-0.30, 0.80), parpado=0.00, boca="A", grande=1.75, ojo=1.22),
    "duda":     dict(ceja=(-0.15, 0.45), parpado=0.22, boca="recta"),
}


def limpia_cara(lienzo, cara, escala):
    """Borra del dibujo los ojos y la boca originales, rellenando con la piel de alrededor."""
    if not cara.get("tapar"):
        return
    alto, ancho = lienzo.shape[:2]
    mascara = np.zeros((alto, ancho), np.uint8)
    for x, y, radio_x, radio_y in cara["tapar"]:
        cv2.fillPoly(mascara, [np.int32(ovalo(x * escala, y * escala, radio_x * escala, radio_y * escala))], 255)
    for x, y, radio_x, radio_y in cara.get("borra_tinta", []):   # aquí solo se quitan los trazos oscuros
        zona = np.zeros((alto, ancho), np.uint8)
        cv2.fillPoly(zona, [np.int32(ovalo(x * escala, y * escala, radio_x * escala, radio_y * escala))], 255)
        oscuro = (lienzo.max(2) < min(color(cara["piel"])[2] - 45, 175)).astype(np.uint8) * zona
        mascara |= cv2.dilate(oscuro, np.ones((5, 5), np.uint8), iterations=escala)
    filas, columnas = np.where(mascara)
    margen = 24 * escala
    zona = (slice(max(filas.min() - margen, 0), filas.max() + margen), slice(max(columnas.min() - margen, 0), columnas.max() + margen))
    trozo, hueco = lienzo[zona].astype(np.uint8), mascara[zona]
    # Solo se copia piel: ni el cristal de las gafas ni la bufanda deben manchar el parche.
    cerca = (cv2.dilate(hueco, np.ones((9, 9), np.uint8), iterations=escala * 2) > 0) & (hueco == 0)
    claro = trozo[cerca]
    piel = np.float32(color(cara["piel"]))
    piel = np.median(claro[np.abs(claro - piel).max(1) < 60], 0) if (np.abs(claro - piel).max(1) < 60).sum() > 50 else piel
    es_piel = ((np.abs(trozo.astype(np.float32) - piel).max(2) < 42) & (hueco == 0)).astype(np.float32)
    es_piel = cv2.erode(es_piel, np.ones((5, 5), np.uint8))
    menos = [cv2.resize(a, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA) for a in (trozo * es_piel[..., None], es_piel)]
    suma, peso = [cv2.GaussianBlur(a, (0, 0), 5 * escala / 2) for a in menos]
    relleno = (suma + piel * 1e-3) / (peso[..., None] + 1e-3)
    relleno = cv2.resize(relleno, trozo.shape[1::-1], interpolation=cv2.INTER_CUBIC).astype(np.float32)
    # Un poco de grano, para que el parche no parezca plástico al lado de un dibujo con textura.
    relleno += np.random.default_rng(1).normal(0, 1.6, relleno.shape[:2])[..., None]
    suave = cv2.GaussianBlur(hueco, (0, 0), 1.5 * escala).astype(np.float32)[..., None] / 255
    lienzo[zona] = lienzo[zona] * (1 - suave) + relleno * suave


def pinta_cara(lienzo, cara, escala, boca, mirada, cierre, animo):
    """
    boca     una letra de FORMAS o un nombre de LINEAS
    mirada   (x, y) entre -1 y 1; las dos pupilas se mueven igual para que no salga bizco
    cierre   0 = ojo abierto, 1 = ojo cerrado
    animo    dict(ceja, parpado), como los de ANIMOS
    """
    tinta = color(cara.get("tinta", "#17131A"))
    linea = cara.get("linea", 4) * escala
    ojos = sorted(cara["ojos"], key=lambda ojo: ojo["centro"][0])
    tapan = []                                       # la nariz, si tapa un trozo de ojo: se guarda solo su recorte
    for trozo in cara.get("delante", []):
        puntos = np.float32(trozo) * escala
        x0, y0 = np.maximum(np.floor(puntos.min(0)).astype(int) - 2, 0)
        x1, y1 = np.ceil(puntos.max(0)).astype(int) + 3
        tapan.append((puntos - (x0, y0), int(x0), int(y0), lienzo[y0:y1, x0:x1].copy()))
    centro_cara = sum(ojo["centro"][0] for ojo in ojos) / len(ojos)
    crece = animo.get("ojo", 1)                      # ojos como platos
    for ojo in ojos:
        ojo = dict(ojo, radio=[r * crece for r in ojo["radio"]])
        lado = 1 if ojo["centro"][0] > centro_cara else -1
        _pinta_ojo(lienzo, ojo, cara, escala, tinta, linea, mirada, max(cierre, animo["parpado"]), lado,
                   animo.get("otra_ceja", animo["ceja"]) if lado < 0 else animo["ceja"])
    for puntos, x0, y0, recorte in tapan:
        forma = np.zeros(recorte.shape[:2], np.uint8)
        cv2.fillPoly(forma, [np.int32(puntos * 16)], 255, cv2.LINE_AA, 4)
        funde(lienzo, recorte[..., :3], forma.astype(np.float32) / 255, x0, y0)
    _pinta_boca(lienzo, cara["boca"], escala, tinta, linea, boca, animo.get("grande", 1))


def _pinta_ojo(lienzo, ojo, cara, escala, tinta, linea, mirada, cierre, lado, ceja):
    x, y = (v * escala for v in ojo["centro"])
    radio_x, radio_y = (v * escala for v in ojo["radio"])
    pupila = ojo["pupila"] * escala
    margen = int(linea) + 3
    x0, y0 = int(x - radio_x) - margen, int(y - radio_y) - margen
    ancho, alto = int(radio_x * 2) + margen * 2, int(radio_y * 2) + margen * 2
    cx, cy = x - x0, y - y0
    piel = cara.get("parpado", cara["piel"])

    # Se pinta en un recuadro y luego se recorta con la forma del ojo.
    ojo_pintado = np.full((alto, ancho, 3), BLANCO, np.float32)
    px = cx + mirada[0] * (radio_x - pupila) * 0.8
    py = cy + mirada[1] * (radio_y - pupila) * 0.8
    mancha(ojo_pintado, ovalo(px, py, pupila, pupila), tinta)
    mancha(ojo_pintado, ovalo(px - pupila * 0.35, py - pupila * 0.38, pupila * 0.27, pupila * 0.27, 20), BLANCO)

    cerrado = cierre >= 0.93
    if cerrado:
        ojo_pintado[:] = color(piel)
    elif cierre > 0.02:
        borde = cy - radio_y + 2 * radio_y * cierre
        inclina = (ceja[1] - ceja[0]) * radio_y * 0.35 * lado   # el párpado acompaña a la ceja
        izquierda, derecha = borde + inclina, borde - inclina
        mancha(ojo_pintado, [(-9, -9), (ancho + 9, -9), (ancho + 9, derecha), (-9, izquierda)], color(piel))
        cv2.line(ojo_pintado, (0, round(izquierda)), (ancho, round(derecha)), tinta, max(1, round(linea * 0.9)), cv2.LINE_AA)

    forma = np.zeros((alto, ancho), np.uint8)
    cv2.fillPoly(forma, [np.int32(ovalo(cx, cy, radio_x, radio_y) * 16)], 255, cv2.LINE_AA, 4)
    funde(lienzo, ojo_pintado, forma.astype(np.float32) / 255, x0, y0)

    # Un poco de sombra bajo el párpado de arriba: el ojo deja de parecer una pegatina.
    sombra = np.linspace(1, 0, alto, dtype=np.float32) ** 2
    funde(lienzo, color(cara.get("sombra_ojo", "#6E5A9A")), forma.astype(np.float32) / 255 * sombra[:, None] * 0.38, x0, y0)

    gafas = cara.get("gafas")
    if gafas:
        _brillo_de_cristal(lienzo, x, y, radio_x, radio_y)
        if gafas.get("grosor"):                              # si la montura ya está en el dibujo, no se repinta
            _curva(lienzo, ovalo(x, y, radio_x, radio_y), color(gafas["color"]), gafas["grosor"] * escala, cerrada=True)
    elif not cerrado:
        _curva(lienzo, ovalo(x, y, radio_x, radio_y), tinta, linea, cerrada=True)
    if cerrado:
        t = np.linspace(-1, 1, 15)
        arco = np.stack([x + t * radio_x * 0.72, y + (1 - t * t) * radio_y * 0.34], 1)
        _curva(lienzo, arco, tinta, linea * 1.15)

    if cara.get("cejas"):
        c = cara["cejas"]
        t = np.linspace(-1, 1, 11)                              # -1 = lado de la nariz
        sube = ceja[0] + (ceja[1] - ceja[0]) * (t + 1) / 2 + 0.16 * (1 - t * t)
        arco = np.stack([x + lado * t * radio_x * 0.85,
                         y - radio_y - c["separacion"] * escala - sube * radio_y * 0.7], 1)
        # Más gruesa en el centro que en las puntas, como un trazo de pincel.
        grosor = c["grosor"] * escala / 2 * (0.35 + 0.65 * np.sqrt(1 - t * t))
        normal = np.gradient(arco, axis=0)
        normal = np.stack([-normal[:, 1], normal[:, 0]], 1) / np.hypot(*normal.T)[:, None]
        contorno = np.vstack([arco + normal * grosor[:, None], (arco - normal * grosor[:, None])[::-1]])
        mancha(lienzo, contorno, color(c["color"]))
        if "borde" in c:
            _curva(lienzo, contorno, color(c["borde"]), c.get("linea", 3) * escala, cerrada=True)


def _brillo_de_cristal(lienzo, x, y, radio_x, radio_y):
    for desde, hasta in ((-0.62, -0.46), (-0.38, -0.32)):
        a = np.array([[desde, 0.30], [hasta, 0.38], [hasta + 0.42, -0.62], [desde + 0.42, -0.70]])
        mancha(lienzo, a * (radio_x, radio_y) + (x, y), (255, 252, 246), 0.5, 1.5)


def _pinta_boca(lienzo, boca, escala, tinta, linea, forma, grande=1):
    x, y = (v * escala for v in boca["centro"])
    ancho = boca["ancho"] * escala
    c, s = math.cos(math.radians(boca.get("giro", 0))), math.sin(math.radians(boca.get("giro", 0)))

    def gira(puntos):
        """La boca acompaña la inclinación de la cara."""
        p = np.asarray(puntos, float) - (x, y)
        return np.stack([x + p[:, 0] * c - p[:, 1] * s, y + p[:, 0] * s + p[:, 1] * c], 1)

    if forma in LINEAS:
        t = np.linspace(-1, 1, 21)
        _curva(lienzo, gira(np.stack([x + t * ancho / 2, y + (0.5 - t * t) * ancho * LINEAS[forma]], 1)), tinta, linea)
        return
    proporcion_x, proporcion_y = FORMAS[forma]
    radio_x, radio_y = ancho / 2 * proporcion_x * grande, ancho * proporcion_y * grande ** 1.35
    y += 0.45 * (radio_y - ancho * proporcion_y)     # si es enorme crece hacia abajo, que es donde está la mandíbula
    a = np.linspace(0, 2 * math.pi, 56, endpoint=False)
    # El labio de arriba baja poco y el de abajo mucho, como una mandíbula.
    contorno = gira(np.stack([x + radio_x * np.cos(a), y + radio_y * np.sin(a) * np.where(np.sin(a) < 0, 0.45, 1)], 1))

    margen = int(linea) + 4
    x0, y0 = np.floor(contorno.min(0)).astype(int) - margen
    x1, y1 = np.ceil(contorno.max(0)).astype(int) + margen
    caja = np.full((y1 - y0, x1 - x0, 3), DENTRO_DE_LA_BOCA, np.float32)
    if forma in "AOL":
        mancha(caja, gira(ovalo(x, y + radio_y, radio_x * 0.75, radio_y * 0.5)) - (x0, y0), LENGUA)
    if forma in "AEIFL":
        mancha(caja, gira(ovalo(x, y - radio_y * 0.45, radio_x * 0.95, radio_y * (0.38 if forma == "A" else 0.6))) - (x0, y0), DIENTES)
    recorte = np.zeros(caja.shape[:2], np.uint8)
    cv2.fillPoly(recorte, [np.int32((contorno - (x0, y0)) * 16)], 255, cv2.LINE_AA, 4)
    funde(lienzo, caja, recorte.astype(np.float32) / 255, x0, y0)
    _curva(lienzo, contorno, tinta, linea, cerrada=True)


def _curva(lienzo, puntos, tono, grosor, cerrada=False):
    """Línea con las puntas redondas."""
    cv2.polylines(lienzo, [np.int32(np.asarray(puntos) * 16)], cerrada, tono, max(1, round(grosor)), cv2.LINE_AA, 4)
