"""El sonido de cada estilo. Todo se fabrica aquí con números, sin grabaciones: papel, tinta, tela, 8 bits, agua e hilo."""
import numpy as np

from ..sonido import SR, _ajusta, _filtra


def _t(dura):
    return np.arange(int(dura * SR)) / SR


def _ruido(azar, dura, grave, agudo):
    return _filtra(azar.normal(0, 1, int(dura * SR)), grave, agudo)


# ---------------------------------------------------------------- ruidos

def roce_papel(azar, dura=0.22):
    """Una hoja que se mueve: chasquidos muy cortos y muy juntos."""
    t, y = _t(dura), np.zeros(int(dura * SR))
    for _ in range(int(150 * dura / 0.2)):
        i, n = int(azar.random() * (len(y) - 420)), int(azar.integers(60, 400))
        y[i:i + n] += azar.normal(0, 1, n) * np.exp(-np.arange(n) / (n * 0.25)) * azar.random() ** 2
    return (_filtra(y, 900, 9000) + _ruido(azar, dura, 2500, 9000) * 0.12) * np.sin(np.pi * np.minimum(t / dura, 1)) ** 0.7


def corte_papel(azar):
    """Tijeretazo."""
    t = _t(0.26)
    return _ruido(azar, 0.26, 2600, 12000) * (np.exp(-((t - 0.09) / 0.045) ** 2) + 1.5 * np.exp(-np.abs(t - 0.17) * 160))


def golpe_carton(azar):
    t = _t(0.3)
    return np.sin(2 * np.pi * (130 * t + 3 * np.exp(-t * 40))) * np.exp(-t * 20) + _ruido(azar, 0.3, 500, 4500) * np.exp(-t * 45) * 1.2


def prensa(azar):
    """La plancha de imprenta baja y estampa."""
    t = _t(0.42)
    baja = np.sin(2 * np.pi * (74 * t + 2.4 * np.exp(-t * 34))) * np.exp(-t * 11) * 1.3
    return baja + _ruido(azar, 0.42, 300, 3200) * np.exp(-t * 38) + 0.35 * _ruido(azar, 0.42, 1500, 7000) * np.exp(-((t - 0.12) / 0.03) ** 2)


def plumilla(azar, dura=0.3):
    t = _t(dura)
    return _ruido(azar, dura, 2800, 8200) * (0.35 + 0.65 * np.abs(np.sin(2 * np.pi * (9 * t + 5 * t * t)))) * np.sin(np.pi * t / dura) ** 0.5


def bofetada(azar):
    """Golpe de tebeo: madera, metal y aire."""
    t = _t(0.6)
    chapa = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * c) for f, a, c in ((410, 1, 13), (913, 0.6, 18), (1530, 0.4, 24)))
    return chapa * 0.6 + _ruido(azar, 0.6, 200, 7000) * np.exp(-t * 24) * 1.6 + np.sin(2 * np.pi * (90 * t + 4 * np.exp(-t * 26))) * np.exp(-t * 10)


def trago(azar):
    """Glup."""
    t = _t(0.26)
    tono = np.where(t < 0.10, 250 - 900 * t, 160 + 1900 * (t - 0.10))
    return np.sin(2 * np.pi * np.cumsum(tono) / SR) * (np.exp(-((t - 0.05) / 0.035) ** 2) + np.exp(-((t - 0.17) / 0.04) ** 2))


def tela_tensa(azar, dura=0.34):
    t = _t(dura)
    return (_ruido(azar, dura, 180, 1300) + 0.25 * _ruido(azar, dura, 1800, 5200)) * np.sin(np.pi * t / dura) ** 1.6


def varilla(azar):
    """Palito de caña contra el marco del teatrillo."""
    t = _t(0.14)
    f = azar.uniform(820, 1050)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 55)


def bombo(azar):
    t = _t(0.9)
    return np.sin(2 * np.pi * (58 * t + 3.2 * np.exp(-t * 24))) * np.exp(-t * 5.5) + _ruido(azar, 0.9, 120, 900) * np.exp(-t * 32) * 0.7


def cuadrada(tono, dura, ciclo=0.5, cae=8.0):
    """Onda cuadrada, la voz de las consolas viejas. tono: hercios, o una curva de ellos."""
    t = _t(dura)
    fase = np.cumsum(np.broadcast_to(tono, len(t))) / SR
    y = np.where(fase % 1 < ciclo, 1.0, -1.0) * np.exp(-t * cae)
    y[-200:] *= np.linspace(1, 0, 200)
    return y


def alarma(azar):
    """Te han visto."""
    return np.concatenate([cuadrada(660, 0.06, 0.25, 2), cuadrada(990, 0.07, 0.25, 2), cuadrada(1320, 0.34, 0.25, 9)])


def pierde_punto(azar):
    return np.concatenate([cuadrada(f, 0.09, 0.5, 4) for f in (523, 494, 440)] + [cuadrada(np.linspace(392, 196, int(0.3 * SR)), 0.3, 0.5, 5)])


def ruido_8bits(azar, dura=0.3):
    n = int(dura * SR)
    y = np.repeat(azar.choice([-1.0, 1.0], n // 14 + 1), 14)[:n]
    return y * np.floor(np.exp(-_t(dura) * 9) * 8) / 8


def gota(azar, tono=None):
    t = _t(0.16)
    f = (tono or azar.uniform(600, 1100)) * (1 + 1.3 * t / 0.16)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30) * np.minimum(t * 700, 1)


def salpicon(azar):
    y = np.zeros(int(0.9 * SR))
    t = _t(0.9)
    y += _ruido(azar, 0.9, 500, 5200) * np.exp(-t * 11) * np.minimum(t * 120, 1) * 1.1
    for _ in range(26):
        g, i = gota(azar, azar.uniform(420, 1700)) * azar.random(), int(abs(azar.normal(0.08, 0.2)) * SR)
        if i + len(g) < len(y):
            y[i:i + len(g)] += g * 0.7
    return y


def pincel(azar, dura=0.5):
    """El pincel mojado sobre papel gordo."""
    t = _t(dura)
    return _ruido(azar, dura, 500, 3600) * np.sin(np.pi * t / dura) ** 1.3 * (0.75 + 0.25 * np.sin(2 * np.pi * 13 * t))


def aguja(azar):
    """La aguja atraviesa la tela (toc) y el hilo corre detrás (fsss)."""
    t = _t(0.24)
    f = 300 * np.exp(-t * 14) + 130
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 60) * 0.9 + _ruido(azar, 0.24, 1700, 6500) * np.sin(np.pi * np.clip((t - 0.03) / 0.21, 0, 1)) ** 2 * 0.45


def maquina_de_coser(azar, dura=0.55):
    y = np.zeros(int(dura * SR) + 4000)
    for i in range(int(dura * 26)):
        n, desde = 1500, int(i / 26 * SR)
        y[desde:desde + n] += (azar.normal(0, 1, n) * np.exp(-np.arange(n) / 160) + 1.2 * np.sin(2 * np.pi * 190 * np.arange(n) / SR) * np.exp(-np.arange(n) / 380))
    return _filtra(y, 120, 5000)


# ---------------------------------------------------------------- música: cuatro compases propios, con el timbre de cada estilo

NOTAS = [57, 0, 64, 60, 0, 64, 62, 0, 56, 0, 62, 59, 0, 62, 60, 0]
BAJOS = [45, 0, 0, 0, 52, 0, 0, 0, 40, 0, 0, 0, 47, 0, 0, 0]


def _hz(nota):
    return 440 * 2 ** ((nota - 69) / 12)


def _pizzicato(nota, azar):
    t = _t(0.35)
    return sum(np.sin(2 * np.pi * _hz(nota) * k * t) / k ** 1.4 * np.exp(-t * (7 + 5 * k)) for k in range(1, 7)) * np.minimum(t * 900, 1)


def _marimba(nota, azar):
    t = _t(0.4)
    return np.sin(2 * np.pi * _hz(nota) * t) * np.exp(-t * 9) + 0.3 * np.sin(2 * np.pi * _hz(nota) * 3.93 * t) * np.exp(-t * 28)


def _trompa(nota, azar):
    t = _t(0.26)
    return np.tanh(2.2 * sum(np.sin(2 * np.pi * _hz(nota) * k * t) / k for k in range(1, 9))) * np.minimum(t * 60, 1) * np.exp(-t * 7)


def _organillo(nota, azar):
    t = _t(0.42)
    y = sum(np.sin(2 * np.pi * _hz(nota) * k * t * (1 + 0.0012 * np.sin(2 * np.pi * 6 * t))) * a for k, a in ((1, 1), (2, 0.55), (3, 0.3), (4, 0.22), (6, 0.1)))
    return y * np.minimum(t * 60, 1) * np.minimum((0.42 - t) * 14, 1)


def _consola(nota, azar):
    return cuadrada(_hz(nota), 0.2, 0.25, 9)


def _arpa(nota, azar):
    t = _t(0.9)
    return sum(np.sin(2 * np.pi * _hz(nota + 12) * k * t) / k ** 2 * np.exp(-t * (3 + 2 * k)) for k in range(1, 5)) * np.minimum(t * 300, 1)


def _caja_de_musica(nota, azar):
    t = _t(0.7)
    f = _hz(nota + 24)
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 14)


INSTRUMENTOS = dict(papel=_marimba, tebeo=_trompa, sombras=_organillo, pixel=_consola, acuarela=_arpa, bordado=_caja_de_musica)

# estilo: (gesto, golpe de cámara, letrero, cambio de plano)
RUIDOS = dict(
    papel=(roce_papel, golpe_carton, None, corte_papel),
    tebeo=(plumilla, bofetada, trago, prensa),
    sombras=(tela_tensa, bombo, None, varilla),
    pixel=(lambda azar: ruido_8bits(azar, 0.08), alarma, pierde_punto, lambda azar: cuadrada(np.linspace(220, 660, int(0.09 * SR)), 0.09)),
    acuarela=(pincel, salpicon, None, lambda azar: pincel(azar, 0.8)),
    bordado=(aguja, maquina_de_coser, None, aguja),
)


def _musica(estilo, duracion, paso=0.25):
    y, azar = np.zeros(int((duracion + 2) * SR)), np.random.default_rng(1)
    toca = INSTRUMENTOS[estilo]
    for i in range(int(duracion / paso)):
        for notas, fuerza in ((NOTAS, 1.0), (BAJOS, 0.9)):
            nota = notas[i % len(notas)]
            if nota:
                s, j = toca(nota, azar) * fuerza, int(i * paso * SR)
                y[j:j + len(s)] += s
    return y[:int(duracion * SR)]


def pitidos(escena, n):
    """En vez de voz, un pitido por letra: agudo para unos, grave para otros."""
    y = np.zeros(n)
    nombres = list(escena.actores)
    for plano in escena.planos:
        if not plano.get("voz"):
            continue
        antes, base = 0, 190 if nombres.index(plano["habla"]) % 2 else 430
        grita = 1.18 if "!" in plano["texto"] else 1.0
        for i in range(int(len(plano["voz"]) / escena.fps * 60) + 1):
            t = plano["voz_inicio"] + i / 60
            vistas = escena.letras_vistas(plano, t)
            if vistas > antes:
                letra = plano["texto"][vistas - 1]
                if letra.isalpha() and (vistas % 2 or len(plano["texto"]) < 9):
                    sube = 1.25 if plano["texto"].endswith("?") and vistas > len(plano["texto"]) - 3 else 1
                    s = cuadrada(base * grita * sube * (1 + 0.05 * (ord(letra) % 7 - 3)), 0.052, 0.5, 14)
                    j = int(t * SR)
                    y[j:j + len(s)] += s[:n - j]
                antes = vistas
    return y / max(np.sqrt(np.mean(y[np.abs(y) > 0] ** 2)) if y.any() else 1, 1e-9) * 0.1


def mezcla(escena):
    """Voz (o pitidos), ruidos del estilo y su música 20 dB por debajo."""
    nombre, azar = escena.nombre, np.random.default_rng(5)
    n = int(escena.duracion * SR)
    pista, voz = np.zeros((n, 2)), np.zeros(n)

    def pon(y, t, db, lado=0.0):
        y, i = _ajusta(y, db), int(max(t, 0) * SR)
        y = y[:max(n - i, 0)]
        pista[i:i + len(y), 0] += y * (1 - max(lado, 0) * 0.5)
        pista[i:i + len(y), 1] += y * (1 + min(lado, 0) * 0.5)

    if nombre == "pixel":
        voz = pitidos(escena, n)
    else:
        for t, y in escena.voces:
            i = int(t * SR)
            voz[i:i + len(y)] += y[:n - i]
    gesto, golpe, letrero, corte = RUIDOS[nombre]
    for i, plano in enumerate(escena.planos):
        if i:
            pon(corte(azar), plano["inicio"] - 0.03, -15)
        for m in plano["toma"].movimientos:
            if m["mueve"] == "golpe" and plano["toma"].inicio == plano["inicio"]:
                pon(golpe(azar), plano["inicio"] + m.get("t", 0), -10 if nombre != "pixel" else -14)
        if letrero:
            for r in plano.get("avisos" if nombre == "pixel" else "rotulos", [])[0 if nombre == "pixel" or not i else 0:]:
                if nombre == "pixel" or i:
                    pon(letrero(azar), plano["inicio"] + r["t"], -13 if nombre != "pixel" else -17)
    for actor in escena.actores.values():
        for t, _ in actor.poses:
            if 0 < t < escena.duracion:
                pon(gesto(azar), t - 0.04, -15 if nombre != "pixel" else -20)
        for t, _ in actor.animos:
            if 0 < t < escena.duracion and nombre in ("papel", "bordado", "sombras"):
                pon({"papel": lambda a: roce_papel(a, 0.1), "bordado": aguja, "sombras": varilla}[nombre](azar), t, -23)
    ambiente = {"acuarela": lambda: sum((np.pad(gota(azar), (int(q * SR), n))[:n] for q in np.arange(0.4, escena.duracion - 0.2, 0.85)), np.zeros(n)),
                "tebeo": None, "sombras": lambda: _filtra(azar.normal(0, 1, n), 60, 500) * (1 + 0.5 * np.sin(np.arange(n) / SR * 19))}.get(nombre)
    if ambiente:
        pon(ambiente(), 0, {"acuarela": -26, "sombras": -34}[nombre])
    m = _musica(nombre, escena.duracion)[:n]
    fuerte = np.sqrt(np.mean(voz[np.abs(voz) > 1e-3] ** 2))
    hablan = np.convolve(np.pad((np.abs(voz) > 1e-3).astype(np.float32)[::480], 20), np.ones(41) / 14, "valid").clip(0, 1)
    baja = np.interp(np.arange(n), np.arange(len(hablan)) * 480, hablan)
    pista += (m / m.std() * fuerte * 10 ** ((-13 - 7 * baja) / 20))[:, None]            # 20 dB menos mientras hablan
    pista += voz[:, None]
    final = int(0.35 * SR)
    pista[-final:] *= np.linspace(1, 0, final)[:, None] ** 0.5
    return pista
