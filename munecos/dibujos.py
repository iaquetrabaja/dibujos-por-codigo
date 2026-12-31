"""Preparar dibujos: quitarles el fondo y ponerles una rejilla para leer medidas."""
import cv2
import numpy as np

from .util import guarda_imagen, lee_imagen


def recorta(entrada, salida, tolerancia=60):
    """Quita el fondo liso (magenta, verde, gris...). Busca desde los bordes hacia dentro,
    así no se come las partes del muñeco que se parezcan al fondo."""
    dibujo = lee_imagen(entrada)
    alto, ancho = dibujo.shape[:2]
    borde = np.concatenate([dibujo[:6].reshape(-1, 3), dibujo[:, :6].reshape(-1, 3), dibujo[:, -6:].reshape(-1, 3)])
    fondo = np.median(borde, 0)
    distancia = np.abs(cv2.GaussianBlur(dibujo, (3, 3), 0).astype(np.float32) - fondo).max(2)
    parecido = (distancia < tolerancia).astype(np.uint8)
    _, grupos, datos, _ = cv2.connectedComponentsWithStats(parecido, connectivity=4)
    fuera = set(np.unique(np.concatenate([grupos[0], grupos[-1], grupos[:, 0], grupos[:, -1]]))) - {0}
    # Huecos cerrados (entre el brazo y el cuerpo): solo si son casi exactos al fondo.
    for i in range(1, len(datos)):
        if i not in fuera and datos[i, 4] > 60 and np.median(distancia[grupos == i]) < tolerancia * 0.65:
            fuera.add(i)
    dentro = (~np.isin(grupos, list(fuera))).astype(np.uint8)
    _, grupos, datos, _ = cv2.connectedComponentsWithStats(dentro)
    dentro = np.isin(grupos, [i for i in range(1, len(datos)) if datos[i, 4] > 600]).astype(np.uint8)
    dentro = cv2.erode(dentro, np.ones((3, 3), np.uint8), iterations=2)    # quita el filo del fondo
    # Extiende el color del borde hacia fuera para que no asome el fondo al reducir.
    _, cerca = cv2.distanceTransformWithLabels(1 - dentro, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    tabla = np.zeros((cerca.max() + 1, 3), np.uint8)
    tabla[cerca[dentro > 0]] = dibujo[dentro > 0]
    relleno = np.where(dentro[..., None] > 0, dibujo, tabla[cerca])
    alfa = cv2.GaussianBlur(dentro * 255, (0, 0), 0.8)
    guarda_imagen(salida, np.dstack([relleno, alfa]))
    print(f"{salida}: {ancho}x{alto}, el muñeco ocupa el {dentro.mean() * 100:.0f} % del dibujo")


def rejilla(entrada, salida, cada=50):
    """El mismo dibujo con coordenadas encima, para copiar los números al JSON."""
    dibujo = cv2.imdecode(np.frombuffer(open(entrada, "rb").read(), np.uint8), cv2.IMREAD_UNCHANGED)
    if dibujo.ndim == 3 and dibujo.shape[2] == 4:
        a = dibujo[..., 3:] / 255
        dibujo = (dibujo[..., :3] * a + 225 * (1 - a)).astype(np.uint8)
    for x in range(0, dibujo.shape[1], cada):
        cv2.line(dibujo, (x, 0), (x, dibujo.shape[0]), (255, 90, 0) if x % 100 == 0 else (220, 190, 160), 1)
        if x % 100 == 0:
            cv2.putText(dibujo, str(x), (x + 3, 14), 0, 0.45, (0, 0, 220), 1, cv2.LINE_AA)
    for y in range(0, dibujo.shape[0], cada):
        cv2.line(dibujo, (0, y), (dibujo.shape[1], y), (255, 90, 0) if y % 100 == 0 else (220, 190, 160), 1)
        if y % 100 == 0:
            cv2.putText(dibujo, str(y), (3, y - 3), 0, 0.45, (0, 0, 220), 1, cv2.LINE_AA)
    guarda_imagen(salida, dibujo)
    print(f"Rejilla guardada en {salida}")
