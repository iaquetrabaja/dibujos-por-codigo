"""Decide qué boca toca en cada fotograma a partir de la voz y de su texto."""
import math
import unicodedata

import numpy as np

LETRAS = dict(a="A", e="E", i="I", y="I", o="O", u="U", m="cerrada", b="cerrada", p="cerrada",
              v="cerrada", f="F", l="L", r="L")
# Si una vocal dura mucho, la boca cambia un poco para que no se quede congelada.
PARECIDA = dict(A="E", E="A", I="E", O="U", U="O", L="E", F="E", cerrada="E")
CADA = 0.01   # se mide el volumen cada centésima de segundo


def bocas(texto, voz, frecuencia, fps):
    """Devuelve una lista con (boca, fuerza de la voz) para cada fotograma."""
    salto = int(frecuencia * CADA)
    volumen = np.sqrt((voz[:len(voz) // salto * salto].reshape(-1, salto) ** 2).mean(1))
    habla = _une_huecos(volumen > volumen.max() * 0.07, 12)
    avance = np.cumsum(habla) / max(1, habla.sum())        # parte de la frase ya dicha
    formas, hasta = _formas(texto)

    lista, seguidas = [], 0
    for fotograma in range(math.ceil(len(voz) / frecuencia * fps)):
        i = min(int(fotograma / fps / CADA), len(volumen) - 1)
        if habla[i]:
            boca = formas[min(int(np.searchsorted(hasta, avance[i])), len(formas) - 1)]
        else:
            boca = "cerrada"
        seguidas = seguidas + 1 if lista and habla[i] and boca == lista[-1][0] else 0
        if seguidas >= 3:
            boca, seguidas = PARECIDA[boca], 0
        lista.append((boca, float(volumen[i] / volumen.max())))
    return lista


def _formas(texto):
    """Letras -> bocas, y en qué parte de la frase termina cada una (las vocales duran más)."""
    limpio = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))
    formas, pesos = [], []
    for letra in limpio:
        if letra in LETRAS:
            formas.append(LETRAS[letra])
            pesos.append(2.2 if letra in "aeiou" else 0.9)
        elif letra.isalpha() and formas:                    # s, t, c, d...: sigue la boca anterior
            formas.append(formas[-1] if formas[-1] != "cerrada" else "E")
            pesos.append(0.5)
    if not formas:
        formas, pesos = ["E"], [1.0]
    hasta = np.cumsum(pesos)
    return formas, hasta / hasta[-1]


def _une_huecos(habla, maximo):
    """Los silencios cortísimos dentro de una palabra no cierran la boca."""
    habla, i = habla.copy(), 0
    while i < len(habla):
        fin = i
        while fin < len(habla) and not habla[fin]:
            fin += 1
        if fin > i and fin - i < maximo:
            habla[i:fin] = True
        i = max(fin, i + 1)
    return habla
