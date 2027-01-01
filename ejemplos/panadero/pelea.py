"""Un panadero contra un monstruo de cajas. Ocho segundos de anime en vertical, todo con código.

    python pelea.py video                  hace salida/pelea.mp4 (1080x1920)
    python pelea.py hoja                   una lámina con doce momentos
    python pelea.py foto 3.5               un solo fotograma, el del segundo 3,5

No hay imágenes, ni modelos de IA, ni tarjeta gráfica: el procesador dibuja cada fotograma con curvas.
El código lo escribió Claude.
Cada plano es una función (p1, p2...) que recibe el lienzo y el número de fotograma.
"""

import argparse
import os
import subprocess
from multiprocessing import Pool

from actores import *

AQUI = Path(__file__).parent
SALIDA = AQUI / "salida"
FPS = 24
FW, FH, OY = 2400, 2400, 500  # el decorado: ancho, alto y cuánto cielo hay por encima del cero


# --- el decorado ---
def calle(c):
    c.save()
    c.translate(0, OY)
    c.drawPaint(
        skia.Paint(
            Shader=skia.GradientShader.MakeLinear([skia.Point(0, -OY), skia.Point(0, 760)], [col("#070d2c"), col("#24508a")])
        )
    )
    r = np.random.default_rng(4)
    for cx, cy, R in (
        (900, 260, 150),
        (1100, 210, 190),
        (1330, 270, 150),
        (1550, 330, 110),
        (600, 120, 120),
        (1900, 130, 150),
        (2120, 180, 120),
        (1180, -120, 170),
        (820, -60, 130),
        (1560, -40, 150),
    ):
        for i in range(12):
            a = r.uniform(0, 6.28)
            x, y = cx + math.cos(a) * R * 1.2, cy + math.sin(a) * R * 0.4
            c.drawCircle(x, y, R * r.uniform(0.25, 0.5), P("#27477f"))
        for i in range(10):
            a = r.uniform(3.3, 6.1)
            x, y = cx + math.cos(a) * R * 1.1, cy + math.sin(a) * R * 0.4 - 14
            c.drawCircle(x, y, R * r.uniform(0.12, 0.3), P("#6f9fcb"))
    for x, w, h, k in (
        (980, 170, 250, "#1c3266"),
        (1130, 150, 330, "#182b5c"),
        (1260, 190, 220, "#1c3266"),
        (1420, 160, 300, "#162754"),
    ):
        c.drawRect(skia.Rect.MakeXYWH(x, 800 - h, w, h), P(k))
        c.drawPath(pth([(x - 10, 800 - h), (x + w / 2, 745 - h), (x + w + 10, 800 - h)]), P("#101d44"))
        for i in range(5):
            c.drawRect(
                skia.Rect.MakeXYWH(x + 20 + i % 3 * 45, 830 - h + i // 3 * 70, 22, 34),
                P("#ffc56a" if r.random() < 0.35 else "#0d1838"),
            )

    def fach(x0, x1, t0, t1, b0, b1, k):
        c.drawPath(pth([(x0, t0), (x1, t1), (x1, b1), (x0, b0)]), P(k))

    fach(0, 980, -80, 430, 1010, 812, "#2a2f5e")
    fach(2400, 1600, -60, 410, 1010, 815, "#1a2350")
    for lado in (0, 1):
        X = (lambda u: u * 980) if not lado else (lambda u: 2400 - u * 800)
        T = (lambda u: -80 + 510 * u) if not lado else (lambda u: -60 + 470 * u)
        B = (lambda u: 1010 - 198 * u) if not lado else (lambda u: 1010 - 195 * u)
        Y = lambda u, v: T(u) + (B(u) - T(u)) * v
        for v in (0.06, 0.34):
            for u in (0.1, 0.32, 0.52, 0.7, 0.85):
                q = [(X(a), Y(a, b)) for a, b in ((u, v), (u + 0.09, v), (u + 0.09, v + 0.17), (u, v + 0.17))]
                c.drawPath(pth(q), P("#ffb65c" if (lado, v, u) in ((1, 0.34, 0.32), (0, 0.06, 0.52)) else "#0e1638"))
                c.drawPath(pth([q[0], q[1], A(q[1]) + [0, 12], A(q[0]) + [0, 12]]), P("#4a5590"))
        for v in (0.3, 0.58):
            c.drawPath(pth([(X(0), Y(0, v)), (X(1), Y(1, v)), (X(1), Y(1, v + 0.02)), (X(0), Y(0, v + 0.02))]), P("#46508a"))
        if not lado:  # la panadería
            Q = lambda a, b, e, f, k: c.drawPath(pth([(X(a), Y(a, b)), (X(e), Y(e, b)), (X(e), Y(e, f)), (X(a), Y(a, f))]), P(k))
            Q(0.36, 0.57, 0.985, 1, "#123a36")
            Q(0.36, 0.57, 0.985, 0.7, "#0c2a2a")
            Q(0.4, 0.72, 0.7, 0.94, "#ffb450")
            Q(0.41, 0.73, 0.69, 0.81, "#ffe09a")
            Q(0.75, 0.72, 0.86, 1, "#ffc466")
            Q(0.89, 0.72, 0.96, 0.94, "#ffae48")
            for i in range(7):  # los panes del escaparate
                u = 0.42 + i * 0.037
                c.drawOval(skia.Rect.MakeXYWH(X(u), Y(u, 0.885), 32, 18), P("#a85a24"))
                c.drawOval(skia.Rect.MakeXYWH(X(u), Y(u, 0.81), 28, 15), P("#b86a2c"))
    c.drawPath(pth([(0, 1010), (980, 812), (1600, 815), (2400, 1010), (2400, 1900), (0, 1900)]), P("#1b2a5c"))
    for i in range(26):  # adoquines: más grandes cuanto más cerca
        y = 815 + (i / 16) ** 1.7 * 385
        h = 3 + i * 0.9
        c.drawRect(skia.Rect.MakeXYWH(0 if y > 1010 else max(0, 980 - (y - 812) * 4.9), y, 2400, h), P("#101a42"))
        for j in range(30):
            x = 1290 + (j - 15) * (60 + i * 16) + (i % 2) * (30 + i * 8)
            c.drawRect(skia.Rect.MakeXYWH(x, y, h, 16 + i * 2.4), P("#101a42"))
    c.drawPath(pth([(380, 940), (800, 850), (1090, 960), (900, 1230), (420, 1260)]), P("#ff9a3c", 70))
    c.drawPath(pth([(480, 935), (760, 872), (930, 960), (700, 1120)]), P("#ffc46a", 80))
    c.drawPath(pth([(1140, 815), (1290, 815), (1620, 1900), (700, 1900)]), P("#5f95cc", 50))
    c.restore()


def fondo():
    """se pinta una vez y se guarda; para cambiar la calle, borra salida/calle.png"""
    f = SALIDA / "calle.png"
    if f.exists():
        return skia.Image.open(str(f))
    SALIDA.mkdir(exist_ok=True)
    im = pinta(calle, FW, FH, 3)
    s = skia.Surface(FW, FH)
    c = s.getCanvas()
    c.drawImage(im, 0, 0)
    c.translate(0, OY)
    Y = lambda x, v: (-80 + 510 * x / 980) + ((1010 - 198 * x / 980) - (-80 + 510 * x / 980)) * v
    c.save()
    m = skia.Matrix()
    m.setPolyToPoly(
        [skia.Point(0, 0), skia.Point(260, 0), skia.Point(260, 100), skia.Point(0, 100)],
        [
            skia.Point(395, Y(395, 0.58)),
            skia.Point(640, Y(640, 0.58)),
            skia.Point(640, Y(640, 0.69)),
            skia.Point(395, Y(395, 0.69)),
        ],
    )
    c.concat(m)
    texto(c, "PAN", 130, 90, 98, "#ffdc8c", True)
    c.restore()
    s.makeImageSnapshot().save(str(f))
    return s.makeImageSnapshot()


FON = None
_v = {}


def bg(c, x, y, z, mov=0, osc=0, des=0):
    """la cámara: centro (x, y) y zoom. mov = barrido horizontal en píxeles, osc = oscurecer, des = desenfoque"""
    global FON
    if FON is None:
        FON = fondo()
    im = FON
    if mov or des:
        if (mov, des) not in _v:
            a = FON.toarray(colorType=skia.kRGBA_8888_ColorType)
            if mov:
                e = cv2.resize(a, (max(FW // mov, 6), FH // 3), interpolation=cv2.INTER_AREA)
                a = cv2.resize(e, (FW, FH), interpolation=cv2.INTER_CUBIC)
                n = cv2.resize(np.random.default_rng(1).normal(0, 16, (FH // 5, 3)).astype(np.float32), (FW, FH))
                a[..., :3] = np.clip(a[..., :3] + n[..., None], 0, 255)
            else:
                a = cv2.GaussianBlur(a, (0, 0), des)
            _v[mov, des] = skia.Image.fromarray(a.copy(), colorType=skia.kRGBA_8888_ColorType, copy=True)
        im = _v[mov, des]
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-x, -y - OY)
    c.drawPaint(
        skia.Paint(
            Shader=im.makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, skia.SamplingOptions(skia.FilterMode.kLinear))
        )
    )
    c.restore()
    if osc:
        c.drawPaint(P("#070b26", osc))


def capa(c, f, mul=(0.74, 0.78, 1.02)):
    """dibuja f con un tinte encima: así los personajes cogen la luz de la noche"""
    m = [mul[0], 0, 0, 0, 0, 0, mul[1], 0, 0, 0, 0, 0, mul[2], 0, 0, 0, 0, 0, 1, 0]
    c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Matrix(m)))
    f(c)
    c.restore()


def suave(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def sal(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3


def mez(a, b, t):
    """postura intermedia entre a y b"""
    return {
        k: (
            tuple(np.array(a[k], float) + (np.array(b[k], float) - np.array(a[k], float)) * t)
            if isinstance(a[k], tuple)
            else a[k] + (b[k] - a[k]) * t
        )
        for k in a
    }


def giro(c, x, y, a, s, cx, cy, f):
    """dibuja f girada a grados y a escala s, llevando su punto (cx, cy) a la pantalla en (x, y)"""
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.scale(s, s)
    c.translate(-cx, -cy)
    f(c)
    c.restore()


# --- las posturas: en guardia, cargando, corriendo, golpeando y de pie ---
GUA = dict(
    cad=(0, 0),
    pec=(34, -170),
    cab=(84, -280),
    cabg=6,
    cob=(150, -120),
    mab=(200, -210),
    cof=(-60, -60),
    maf=(50, -60),
    rob=(110, 90),
    pib=(90, 240),
    rof=(-90, 110),
    pif=(-190, 240),
    pifa=0,
)
CAR = dict(
    cad=(-40, 30),
    pec=(20, -130),
    cab=(90, -224),
    cabg=12,
    cob=(150, -70),
    mab=(170, -170),
    cof=(-150, -100),
    maf=(-210, 10),
    rob=(110, 90),
    pib=(100, 240),
    rof=(-140, 120),
    pif=(-250, 232),
    pifa=8,
)
COR = dict(
    cad=(-60, 40),
    pec=(100, -60),
    cab=(200, -120),
    cabg=16,
    cob=(190, 40),
    mab=(270, -10),
    cof=(-60, -120),
    maf=(-190, -60),
    rob=(80, 110),
    pib=(-20, 210),
    rof=(-210, 120),
    pif=(-370, 60),
    pifa=60,
)
GOL = dict(
    cad=(-60, 20),
    pec=(90, -110),
    cab=(150, -214),
    cabg=10,
    cob=(-10, -20),
    mab=(60, 40),
    cof=(230, -130),
    maf=(380, -140),
    rob=(100, 110),
    pib=(130, 240),
    rof=(-180, 100),
    pif=(-330, 220),
    pifa=20,
)
FIN = dict(
    cad=(0, 0),
    pec=(4, -176),
    cab=(20, -300),
    cabg=4,
    cob=(70, -80),
    mab=(76, 20),
    cof=(-70, -80),
    maf=(-64, 30),
    rob=(34, 120),
    pib=(46, 250),
    rof=(-34, 120),
    pif=(-54, 250),
    pifa=0,
)
SOPLA = dict(FIN, cab=(26, -298), cabg=8, cof=(40, -74), maf=(112, -206))  # de pie, con el puño delante de la boca
MON = lambda t=0, ab=0.3: dict(
    tor=-4 - 6 * t,
    cab=(-60 - 30 * t, -370 + 10 * t, -6 - 10 * t),
    abre=ab,
    atras=[(330, -160 - 60 * t, 150, 190, -30 - 40 * t, 2), (430 + 20 * t, -320 - 60 * t, 190, 150, -50 - 20 * t, 3)],
    delante=[(-330 - 20 * t, -110 - 60 * t, 150, 200, 24 + 40 * t, 1), (-420 - 40 * t, 70 - 190 * t, 200, 160, 8 + 36 * t, 2)],
)


# --- los puños de cerca ---
def puno_frente(c, x, y, r, k, rim=RIM):
    """puño visto de frente, el que viene a cámara"""
    c.save()
    c.translate(x, y)
    c.rotate(-10)
    c.scale(r / 100, r / 100)
    w = 800 / r + 1.2
    cel(
        c,
        spl([(-104, -50), (-70, -92), (60, -96), (108, -54), (112, 40), (80, 92), (-60, 98), (-108, 50)]),
        PIEL,
        PIELS,
        (-10, -20),
        rim,
        (-7, -3),
        w,
        k,
    )
    for i in range(4):
        a = -84 + i * 43
        cel(
            c,
            spl([(a - 20, -64), (a, -78), (a + 20, -66), (a + 23, -10), (a + 17, 22), (a - 16, 22), (a - 22, -10)]),
            PIEL,
            PIELS,
            (-6, -14),
            rim,
            (-4, -2),
            w,
            k + i,
        )
        tinta(c, spl([(a - 12, -36), (a, -30), (a + 13, -37)], False), w * 0.8)
        tinta(c, spl([(a - 9, -52), (a, -58), (a + 8, -53)], False), w * 0.6)
    cel(
        c,
        spl([(-96, 30), (-50, 20), (20, 26), (58, 44), (50, 76), (0, 84), (-70, 80), (-104, 60)]),
        PIEL,
        PIELS,
        (-8, -12),
        rim,
        (-6, -3),
        w,
        k,
    )
    cel(c, spl([(22, 36), (50, 42), (50, 66), (26, 68)]), "#ffd2ae", "#c98a80", (-3, -4), None, w=w * 0.7)
    tinta(c, spl([(-46, 34), (-40, 52), (-46, 70)], False), w * 0.8)
    c.restore()


def puno_lado(c, x, y, r, k, rim=RIM):
    """puño de lado, con los cuatro dedos doblados hacia nosotros y el pulgar por encima"""
    c.save()
    c.translate(x, y)
    c.scale(r / 100, r / 100)
    w = 800 / r + 1.2
    cel(
        c,
        spl([(-110, -66), (-40, -92), (50, -94), (96, -70), (104, 0), (96, 70), (40, 94), (-50, 88), (-112, 62)]),
        PIEL,
        PIELS,
        (-10, -18),
        rim,
        (-7, -3),
        w,
        k,
    )
    for i in range(4):
        b = -66 + i * 43
        d = (0, 8, 6, -6)[i]
        cel(
            c,
            spl(
                [
                    (-6, b - 17),
                    (50, b - 20),
                    (92 + d, b - 16),
                    (106 + d, b),
                    (92 + d, b + 17),
                    (50, b + 20),
                    (-6, b + 17),
                    (-20, b),
                ]
            ),
            PIEL,
            PIELS,
            (-7, -9),
            rim,
            (-4, -2),
            w,
            k + i,
        )
        tinta(c, spl([(58, b - 15), (64, b), (58, b + 14)], False), w * 0.7)
    cel(
        c,
        spl([(-92, 34), (-60, -6), (-20, -34), (22, -52), (44, -40), (40, -16), (6, 8), (-24, 40), (-60, 70)]),
        PIEL,
        PIELS,
        (-7, -10),
        rim,
        (-5, -3),
        w,
        k,
    )
    cel(c, spl([(14, -46), (36, -44), (36, -24), (16, -16), (8, -30)]), "#ffd2ae", "#c98a80", (-3, -4), None, w=w * 0.7)
    tinta(c, spl([(-34, -22), (-24, -8), (-26, 6)], False), w * 0.8)
    c.restore()


# --- los planos ---
def p1(c, k):
    """el panadero y el monstruo, frente a frente"""
    t = k / 36
    s = suave((k - 12) / 12)
    bg(c, 905 + 20 * t, 960, 0.98 + 0.05 * t)
    y = 8 * math.sin(k * 0.5)
    capa(
        c,
        lambda c: monstruo(c, 690 - 14 * t, 640 + y + (10 if k in (24, 26) else 0), 0.9 + 0.03 * t, MON(s, 0.2 + 0.8 * s), k, 4),
    )
    humo(
        c,
        [(390 + i * 62, 1105 + 14 * math.sin(i * 2), 44 + 15 * ((i * 7) % 3) - k * 0.5) for i in range(11)],
        "#7fa3cf",
        "#3c5590",
        "#1a2654",
        w=4,
    )
    if s > 0.4:
        radiales(c, 640, 330, k, 34, 520, "#9fe4ff", 110, 0.012)
    capa(c, lambda c: panadero(c, 330, 1090, 1.06, mez(GUA, CAR, s * 0.5), k), (0.9, 0.84, 0.97))


def p2(c, k):
    """los ojos: sube la luz del fuego y frunce el ceño"""
    t = k / 20
    l = suave((k - 6) / 8)
    bg(c, 800, 700, 1.5, 0, 120, 14)
    c.save()
    c.translate(W / 2 - 10 * t, 820)
    z = 1.07 + 0.05 * t
    c.scale(z, z)
    c.translate(-962, -560)
    rim = RIM if l > 0.3 else "#7fc0ee"

    def f(c):
        cel(
            c,
            spl([(200, 1900), (260, 1500), (640, 1290), (1300, 1290), (1660, 1480), (1760, 1900)]),
            CAM,
            CAMS,
            (-30, -40),
            rim,
            (-14, -6),
            8,
            k,
        )
        cel(
            c,
            spl(
                [
                    (330, -80),
                    (300, 520),
                    (400, 900),
                    (620, 1290),
                    (960, 1400),
                    (1290, 1280),
                    (1500, 900),
                    (1590, 560),
                    (1600, -80),
                ]
            ),
            PIEL,
            PIELS,
            (-60, -40 + l * 110),
            rim,
            (-16, -6),
            7,
            k,
        )
        for s, cx in ((-1, 690), (1, 1240)):
            w = 230 if s < 0 else 190
            ap = 34 - 14 * l
            c.drawPath(
                pth(
                    spl(
                        [
                            (cx - w * 0.62, 500),
                            (cx, 430 - 20 * l),
                            (cx + w * 0.62, 500),
                            (cx + w * 0.5, 590),
                            (cx, 625),
                            (cx - w * 0.5, 590),
                        ]
                    )
                ),
                P(PIELS, 150),
            )
            o = spl(
                [
                    (cx - w / 2, 528),
                    (cx - w * 0.1, 528 - ap * 1.5),
                    (cx + w / 2, 528 + s * -6 - 6),
                    (cx + w * 0.3, 570),
                    (cx - w * 0.2, 574),
                ]
            )
            c.save()
            c.clipPath(pth(o), skia.ClipOp.kIntersect, True)
            c.drawPaint(P("#fff4e2"))
            c.drawRect(skia.Rect(cx - w, 470, cx + w, 526), P("#b99fb8"))
            ix = cx + 26
            c.drawCircle(ix, 540, 46, P("#2a1424"))
            c.drawCircle(ix, 540, 40, P("#8a4a22"))
            c.drawCircle(ix, 552, 29, P("#ffae3a" if l > 0.3 else "#c8803a"))
            c.drawCircle(ix, 540, 17, P("#140a18"))
            c.drawCircle(ix - 15, 524, 10, P("#ffffff"))
            c.drawCircle(ix + 14, 560, 6, P("#ffe9b0"))
            c.restore()
            tinta(c, spl([(cx - w * 0.56, 536), (cx - w * 0.1, 526 - ap * 1.55), (cx + w * 0.54, 524)], False), 17, sem=k)
            tinta(c, spl([(cx - w * 0.3, 578), (cx + w * 0.05, 586), (cx + w * 0.36, 572)], False), 6)
            b = [
                (cx - s * w * 0.72, 372 - l * 6),
                (cx - s * w * 0.1, 372 + l * 22),
                (cx + s * w * -0.0, 390 + l * 26),
                (cx - s * -w * 0.0, 440 + l * 26),
                (cx - s * w * 0.3, 430 + l * 12),
                (cx - s * w * 0.75, 412),
            ]
            x0, x1 = (cx - w * 0.75, cx + w * 0.62) if s < 0 else (cx + w * 0.75, cx - w * 0.62)
            cel(
                c,
                spl(
                    [
                        (x0, 400 - l * 26),
                        ((x0 + x1) / 2, 362 + l * 4),
                        (x1, 436 + l * 34),
                        (x1, 484 + l * 30),
                        ((x0 + x1) / 2, 424 + l * 12),
                        (x0, 430 - l * 16),
                    ]
                ),
                "#4a3442",
                PELO,
                (-6, -12),
                None,
                w=6,
                sem=k,
            )
            for i in range(4):
                u = x0 + (x1 - x0) * (0.2 + i * 0.19)
                tinta(c, [(u, 392 + i * 12 + l * i * 8), (u + (x1 - x0) * 0.05, 418 + i * 14 + l * i * 8)], 5)
        for a in ([(940, 440), (952, 500), (944, 540)], [(1010, 440), (1002, 492), (1008, 530)]):
            tinta(c, spl(a, False), 9 * l + 3)
        cel(
            c,
            spl([(925, 560), (1010, 540), (1085, 700), (1100, 790), (1010, 820), (900, 800), (890, 740)]),
            PIEL,
            PIELS,
            (-26, -20 + l * 44),
            None,
            w=6,
            sem=k,
        )
        for a in (
            [(520, 660), (600, 690), (690, 690)],
            [(1310, 650), (1370, 650), (1430, 620)],
            [(420, 560), (450, 600), (500, 620)],
        ):
            tinta(c, spl(a, False), 6)
        cel(
            c,
            spl(
                [
                    (960, 850),
                    (1080, 850),
                    (1280, 900),
                    (1520, 870),
                    (1420, 1010),
                    (1180, 1010),
                    (1010, 960),
                    (830, 1020),
                    (560, 1030),
                    (420, 900),
                    (700, 900),
                ]
            ),
            "#5a4252",
            PELO,
            (-10, -22),
            rim,
            (-9, -6),
            7,
            k,
        )
        cel(
            c,
            spl([(820, 1085), (960, 1070), (1110, 1085), (1060, 1120), (960, 1130), (870, 1120)]),
            "#8a4a55",
            "#5d2c42",
            (-4, -10),
            None,
            w=6,
            sem=k,
        )
        tinta(c, spl([(850, 1215), (960, 1235), (1070, 1212)], False), 6)
        for i in range(9):
            x = 560 + i * 105
            tinta(c, spl([(980 + (x - 980) * 0.35, 900), (980 + (x - 980) * 0.7, 930), (x, 985 - abs(i - 4) * 6)], False), 5)
        cel(
            c,
            spl(
                [
                    (150, -500),
                    (240, -60),
                    (260, 210),
                    (620, 270),
                    (1000, 290),
                    (1400, 260),
                    (1680, 180),
                    (1700, -60),
                    (1800, -500),
                    (1000, -800),
                ]
            ),
            GOR,
            GORS,
            (-30, -50 + l * 70),
            rim,
            (-12, -4),
            8,
            k,
        )
        tinta(c, spl([(270, 130), (700, 190), (1100, 200), (1660, 110)], False), 6, "#5b5f92")

    capa(c, f, (0.72 + 0.24 * l, 0.72 + 0.12 * l, 1.02 - 0.16 * l))
    c.restore()
    if l > 0:
        chispas(c, 540, 1750, int(40 * l), 1300, k, 5, ang=(3.5, 5.9), w=9)
        c.drawPaint(
            skia.Paint(
                Shader=skia.GradientShader.MakeLinear(
                    [skia.Point(0, 1920), skia.Point(0, 800)], [col("#ff7a1e", int(60 * l)), col("#ff7a1e", 0)]
                ),
                BlendMode=skia.BlendMode.kPlus,
            )
        )


def p3(c, k):
    """el puño se cierra y se enciende"""
    bg(c, 760, 800, 1.55, 0, 150, 9)
    X, Y = 590, 720
    gl = suave((k - 6) / 6)
    te = gl * (1 if k < 14 else 0.5)
    r = 250
    x = y = 0
    X += ((k * 7) % 5 - 2) * 7 * te
    Y += ((k * 3) % 5 - 2) * 6 * te
    G = lambda c, f: giro(c, X, Y, -56, 1.02, 0, 0, f)
    if k >= 10:
        energia(
            c,
            lambda c, p: G(
                c,
                lambda c: (
                    c.drawCircle(0, 0, r * 1.02, p),
                    c.drawPath(pth(miembro([(-1100, 190), (-560, 110), (-200, 20)], [120, 150, 190])), p),
                ),
            ),
            k,
            (-0.25, -1),
            2.1,
            largo=300,
        )

    def f(c):
        b = [(x - 1300, y + 240), (x - 760, y + 150), (x - 250, y + 26)]
        filo = RIM if gl > 0.4 else "#7fc0ee"
        cel(c, miembro(b, [330, 300, 250], 12), PIEL, PIELS, (-20, -46), filo, (-12, -8), 8, k)
        tinta(c, spl([(-1000, 150), (-700, 90), (-420, 60)], False), 6)
        tinta(c, spl([(-820, 230), (-620, 190), (-440, 150)], False), 6)
        cel(c, miembro([(-1700, 310), (-760, 160)], [450, 370], 12), CAM, CAMS, (-20, -60), filo, (-12, -8), 8, k)
        for i in range(3):
            tinta(c, spl([(-800 - i * 110, -10 + i * 24), (-780 - i * 110, 110), (-820 - i * 110, 290)], False), 7)
        c.rotate(98)
        sq = 1 - 0.1 * max(0, 1 - abs(k - 10) / 4) + 0.1 * max(0, 1 - k / 5)
        c.scale(sq, 2 - sq)
        puno_frente(c, 0, -30, r * 0.98, k, filo)

    capa(c, lambda c: G(c, f), (0.74 + 0.26 * gl, 0.76 + 0.18 * gl, 1.02 - 0.1 * gl))
    if k >= 10:
        energia(
            c,
            lambda c, p: G(
                c,
                lambda c: [
                    c.drawPath(pth(miembro([(-120 + a, 230 - b), (-10 + a, 120 - b), (170 + a, 150 - b)], [8, 44, 8])), p)
                    for a, b in ((-330, -60), (-250, 240))
                ],
            ),
            k + 7,
            (-0.3, -1),
            1.2,
            largo=150,
            halo=0.2,
        )
        chispas(c, X, Y, 60, 900, k, 3, w=10)


def p4(c, k):
    """la carrera: fondo barrido y dibujo estirado"""
    e = k / 14
    c.save()
    c.translate(W / 2, H / 2)
    c.rotate(-14)
    c.scale(1.25, 1.25)
    c.translate(-W / 2, -H / 2)
    bg(c, 900 + k * 40, 760, 1.25, 120, 40)
    g = np.random.default_rng(k)
    for i in range(52):
        yy = g.uniform(-100, 2000)
        l = g.uniform(400, 1200)
        xx = g.uniform(-500, 1000)
        c.drawPath(
            pth([(xx, yy), (xx + l, yy - g.uniform(1, 7)), (xx + l, yy + g.uniform(1, 7))]),
            P("#bfe0ff" if i % 3 else "#ffcf70", 150),
        )
    x, y = 430 + 250 * e * e, 880 + 14 * (k % 4)
    st = 1 + 0.3 * suave(e * 1.3)
    q = 0.88

    def f(c):
        c.save()
        c.translate(x, y)
        c.scale(st, 1 / st**0.45)
        c.skew(-0.12, 0)
        panadero(c, 0, 0, q, mez(COR, CAR, 0.25 * (k % 4) / 2), k, grito=True)
        c.restore()

    mx, my = x - 190 * q * st - 20, y - 60 * q / st**0.45
    M = lambda c: (c.translate(W / 2, H / 2), c.rotate(-14), c.scale(1.25, 1.25), c.translate(-W / 2, -H / 2))
    c.restore()
    energia(
        c,
        lambda c, p: (
            c.save(),
            M(c),
            c.drawCircle(mx, my, 50, p),
            c.drawPath(pth(miembro([(mx, my), (mx - 220, my + 20), (mx - 520, my + 10)], [74, 50, 10])), p),
            c.restore(),
        ),
        k,
        (-1, 0.15),
        1.7,
        largo=420,
    )
    c.save()
    M(c)
    capa(c, f, (0.95, 0.86, 0.96))
    c.restore()
    energia(
        c, lambda c, p: (c.save(), M(c), c.drawCircle(mx - 8, my, 18, p), c.restore()), k + 3, (-1, 0.1), 0.9, largo=130, halo=0.2
    )
    c.save()
    M(c)
    for j in range(5):
        tinta(
            c,
            spl(
                [
                    (x - 190 * st - j * 40, y - 120 + j * 64),
                    (x - 380 * st - j * 30, y - 112 + j * 64),
                    (x - 700 * st, y - 112 + j * 64),
                ],
                False,
            ),
            10,
            "#0b0d1c" if j % 2 else "#e9e4d6",
        )
    humo(
        c,
        [(x - 120 - i * 100 - k * 8, y + 232 - 12 * (i % 3), 62 - i * 4 + (i * 13) % 20) for i in range(8)],
        "#a9bfe0",
        "#50659c",
        w=5,
    )
    c.restore()


def p5(c, k):
    """el puñetazo viene hacia la cámara"""
    t = (k / 12) ** 1.7
    cx, cy = 400, 640
    bg(c, 900, 760, 1.7, 0, 150, 18)
    radiales(c, cx, cy, k, 130, 300 - 90 * t, "#e8f4ff", 210, 0.03)
    radiales(c, cx, cy, k + 50, 60, 380, "#0a0e2a", 255, 0.03)
    px, py = cx + 110 + 80 * t, cy + 70 + 330 * t
    r = 90 + 410 * t
    capa(c, lambda c: panadero(c, cx - 70, cy + 220, 1.1, mez(CAR, GOL, 0.4), k, grito=True, pf=1), (0.95, 0.86, 0.96))
    hom = (cx - 60, cy + 40)
    energia(c, lambda c, p: c.drawCircle(px, py, r * 0.98, p), k, (-0.5, -0.9), 1.2 + 1.3 * t, largo=150 + 250 * t)
    capa(
        c,
        lambda c: (
            cel(
                c,
                miembro(
                    [hom, (hom[0] * 0.5 + px * 0.5 - 30, hom[1] * 0.5 + py * 0.5 + 40 * t), (px, py)],
                    [80, 120 + 190 * t, 170 + r * 0.9],
                    14,
                ),
                PIEL,
                PIELS,
                (-20, -40),
                RIM,
                (-12, -6),
                7,
                k,
            ),
            cel(
                c,
                miembro(
                    [(hom[0] - 30, hom[1] - 6), (hom[0] * 0.72 + px * 0.28 - 10, hom[1] * 0.72 + py * 0.28 + 14 * t)],
                    [96, 120 + 120 * t],
                    14,
                ),
                CAM,
                CAMS,
                (-16, -30),
                RIM,
                (-10, -4),
                7,
                k,
            ),
            puno_frente(c, px, py, r, k),
        ),
        (1, 0.93, 0.94),
    )
    energia(
        c,
        lambda c, p: c.drawPath(
            pth(
                miembro(
                    [(px - r * 1.1, py + r * 0.5), (px - r * 0.5, py + r * 1.02), (px + r * 0.6, py + r * 1.0)], [6, r * 0.13, 4]
                )
            ),
            p,
        ),
        k + 5,
        (-0.5, -0.8),
        1.0,
        largo=120,
        halo=0.15,
    )
    chispas(c, px, py, 46, 1100, k, 9, w=12)


def choque(c, k):
    bg(c, 1000, 700, 1.35, 60, 60)
    G = lambda c, f: giro(c, 560, 840, -42, 0.86, 1090, 535, f)
    radiales(c, 580, 830, k, 100, 430, "#fff1c0", 230, 0.03)
    capa(
        c,
        lambda c: G(
            c,
            lambda c: (
                c.translate(1330, 560),
                c.rotate(26),
                c.scale(0.84 + 0.05 * (k % 2), 1.05),
                caja(c, 90, -40, 980, 860, 0, 0, (150, -90), sem=3, k=8),
                caja(c, 150, -620, 600, 440, 12, 0, (100, -70), sem=4, cara=jeta(1, True), k=8),
            ),
        ),
        (0.95, 0.9, 1),
    )
    energia(
        c,
        lambda c, p: G(
            c,
            lambda c: (
                c.drawCircle(930, 540, 230, p),
                c.drawPath(pth(miembro([(900, 540), (300, 600), (-200, 640)], [260, 240, 200])), p),
            ),
        ),
        k,
        (-0.8, 0.7),
        2.2,
        largo=400,
    )
    capa(
        c,
        lambda c: G(
            c,
            lambda c: (
                cel(
                    c,
                    miembro([(-400, 700), (300, 610), (800, 550)], [340, 280, 240], 14),
                    PIEL,
                    PIELS,
                    (-10, -40),
                    RIM,
                    (-12, -6),
                    8,
                    k,
                ),
                cel(c, miembro([(-900, 780), (240, 620)], [480, 370], 14), CAM, CAMS, (-16, -50), RIM, (-12, -6), 8, k),
                c.translate(930, 540),
                c.scale(0.86, 1.1),
                puno_lado(c, 0, 0, 235, k),
            ),
        ),
        (1, 0.94, 0.94),
    )
    g = np.random.default_rng(k)
    qx, qy = 590, 800
    for i in range(16):
        a = i / 16 * 6.283 + g.uniform(-0.1, 0.1)
        r = g.uniform(230, 620)
        c.drawPath(
            pth(
                [
                    (qx + math.cos(a - 0.09) * 90, qy + math.sin(a - 0.09) * 110),
                    (qx + math.cos(a) * r, qy + math.sin(a) * r),
                    (qx + math.cos(a + 0.09) * 90, qy + math.sin(a + 0.09) * 110),
                ]
            ),
            P("#fffbe6"),
        )
    c.drawCircle(qx, qy, 120, P("#fffbe6"))


def negativo(s, inv):
    """el fotograma en blanco y negro puro, como en los golpes del anime"""
    a = s.toarray(colorType=skia.kRGBA_8888_ColorType)
    g = cv2.cvtColor(a, cv2.COLOR_RGBA2GRAY)
    g = cv2.GaussianBlur(g, (0, 0), 1.5)
    b = (g > np.clip(cv2.GaussianBlur(g, (0, 0), 40).astype(int) * 0.5 + 62, 60, 190)).astype(np.uint8)
    if inv:
        b = 1 - b
    o = np.where(b[..., None] > 0, np.array([250, 247, 235]), np.array([10, 8, 28])).astype(np.uint8)
    return np.dstack([o, np.full((H, W), 255, np.uint8)])


def p6(c, k, s):
    """el golpe: dos fotogramas en negativo y el choque"""
    choque(c, k)
    if k in (0, 1):
        pega(c, negativo(s, True))


def p7(c, k):
    """el monstruo revienta en cajas"""
    t = k / 32
    e = sal(t * 1.15)
    sh = max(0, 1 - k / 18) * 26
    c.save()
    c.translate(((k * 7) % 5 - 2) / 2 * sh, ((k * 3) % 5 - 2) / 2 * sh)
    bg(c, 920, 940, 1.03, 0, 30)
    cx, cy = 560, 840
    radiales(c, cx, cy, k // 2, 70, 480 + 500 * e, "#ffd98a", int(200 * (1 - t)), 0.02)
    c.drawOval(
        skia.Rect.MakeXYWH(cx - 900 * e, cy + 330 - 150 * e, 1800 * e, 300 * e),
        P("#e9f3ff", int(200 * (1 - t)), Style=skia.Paint.kStroke_Style, StrokeWidth=34 * (1 - t) + 4),
    )
    g = np.random.default_rng(11)
    humo(
        c,
        [
            (
                cx + math.cos(a) * R * 0.8 * e,
                cy + 150 + math.sin(a) * R * 0.62 * e - 60 * e,
                (70 + b * 90) * (0.5 + e) * (1 - 0.35 * t),
            )
            for a, R, b in zip(g.uniform(0, 6.28, 30), g.uniform(260, 950, 30), g.random(30))
        ],
        "#c9d8f2",
        "#6076ae",
        w=6,
    )
    if k < 12:
        energia(c, lambda c, p: c.drawCircle(cx, cy, (330 - k * 24), p), k, (0, -1), 2.6, largo=260)
    N = 19
    D = sorted([(g.uniform(0.4, 1.9), i) for i in range(N)])

    def f(c):
        for z, i in D:
            q = np.random.default_rng(200 + i)
            a = q.uniform(-3.0, 0.15) if i % 4 else q.uniform(0.2, 2.8)
            v = q.uniform(420, 1050) * z
            x = cx + math.cos(a) * v * 0.72 * e
            y = cy + math.sin(a) * v * 1.05 * e + 800 * t * t * 0.55 * z
            s = 0.42 + 0.66 * z * (0.6 + 0.5 * e)
            ro = q.uniform(-200, 200) * e + q.uniform(-30, 30)
            fl = math.cos(q.uniform(0, 6) + e * q.uniform(-4, 4))
            c.save()
            c.translate(x, y)
            c.rotate(ro)
            c.scale(s * max(abs(fl), 0.3), s)
            caja(c, 0, 0, q.uniform(170, 300), q.uniform(140, 220), 0, i, (50 * (1 if fl > 0 else -1), -36), sem=i, k=5 / s)
            c.restore()
        c.save()
        c.translate(cx + 30 * e, cy - 60 - 420 * e + 620 * t * t)
        c.rotate(-10 + 150 * e)
        s = 0.8 + 0.75 * e
        c.scale(s, s)
        caja(c, 0, 0, 300, 230, 0, 0, (60, -44), sem=42, cara=jeta(1, True), k=5 / s)
        c.restore()  # la cabeza

    capa(c, f, (0.93, 0.9, 1.02))
    r = np.random.default_rng(8)
    for i in range(46):  # trozos de cartón
        a = r.uniform(-3.1, 0.2)
        v = r.uniform(300, 1500)
        x, y = cx + math.cos(a) * v * 0.7 * e, cy + math.sin(a) * v * e + 800 * t * t
        z = r.uniform(12, 34)
        an = r.uniform(0, 6) + k * 0.3
        c.drawPath(
            pth(
                [
                    (x + math.cos(an + b) * z * d, y + math.sin(an + b) * z * d * 0.7)
                    for b, d in ((0, 1), (1.7, 0.6), (3, 1), (4.4, 0.7))
                ]
            ),
            P(("#c68f55", "#8d5f4e", "#dfe3f2")[i % 3]),
        )
    chispas(c, cx, cy, 70, 1300, k + 3, 21, w=11)
    c.restore()


def p8(c, k):
    """se acabó: el panadero se pone de pie y apaga el puño de un soplido"""
    t = k / 48
    bg(c, 900 - 14 * t, 960, 0.98 + 0.03 * t)

    def mon(c):
        for i, (x, y, w, h, a, v) in enumerate(
            (
                (1330, 850, 250, 170, -12, 0),
                (1580, 840, 300, 200, 8, 1),
                (1790, 880, 220, 160, -20, 2),
                (1450, 700, 240, 170, 16, 3),
                (1650, 680, 220, 150, -9, 0),
                (1215, 935, 190, 130, 20, 2),
                (1560, 930, 250, 150, -4, 3),
            )
        ):
            caja(
                c,
                780 + (x - 1500) * 0.82,
                1010 + (y - 880) * 0.9,
                w * 0.9,
                h * 0.9,
                a,
                v,
                sem=i + 60,
                k=4,
                cara=jeta(0.2, True) if i == 3 else None,
            )

    capa(c, mon)
    humo(
        c,
        [(520 + i * 64, 1085 - 10 * (i % 3) - k * 1.1, (50 + (i * 17) % 32) * (1 - 0.3 * t)) for i in range(10)],
        "#8fb0da",
        "#40589a",
        "#1a2654",
        w=4,
    )
    po = mez(mez(CAR, FIN, sal(k / 12)), SOPLA, suave((k - 14) / 8))
    if k >= 24:  # el soplido le echa la cabeza hacia delante
        po["cab"] = tuple(A(po["cab"]) + A([10, 6]) * max(0, 1 - (k - 24) / 12))
    capa(c, lambda c: panadero(c, 400, 1060, 1.2, po, k // 2, rim="#ffb45a"), (0.92, 0.86, 0.98))
    mx, my = A(po["maf"]) * 1.2 + A([400, 1068])
    fuego = (0.5 * (1 - t) + 0.35) * (1 - suave((k - 24) / 5))
    if fuego > 0.05:
        soplo = suave((k - 23) / 4)
        llama = [(mx, my + 12), (mx - 6 + 90 * soplo, my - 62 + 50 * soplo)]
        energia(
            c, lambda c, p: c.drawPath(pth(miembro(llama, [44, 8])), p), k, (-0.1 + soplo, -1 + soplo), fuego, largo=90, halo=0.35
        )
    if k >= 26:  # el humo que queda
        q = (k - 26) / 22
        bolas = [
            (mx + 34 + i * 34 * (0.5 + q) + 60 * q, my - 30 - i * 26 * (0.5 + q) - 90 * q, (26 - i * 4) * (1 - 0.75 * q))
            for i in range(4)
        ]
        humo(c, bolas, "#c9d8f2", "#6076ae", w=4)
    r = np.random.default_rng(2)
    for i in range(30):
        x, y = r.uniform(40, 1040), (r.uniform(-300, 1300) + k * r.uniform(5, 14))
        a = r.uniform(0, 6) + k * 0.2
        z = r.uniform(6, 15)
        c.drawPath(
            pth([(x + math.cos(a + b) * z, y + math.sin(a + b) * z * 0.6) for b in (0, 1.8, 3.4)]),
            P(("#c68f55", "#dfe3f2", "#8d5f4e")[i % 3]),
        )


# --- el orden de los planos y cuántos fotogramas dura cada uno ---
PLANOS = [(p1, 36), (p2, 22), (p3, 24), (p4, 14), (p5, 12), (p6, 8), (p7, 32), (p8, 48)]
TOTAL = sum(n for _, n in PLANOS)


def cuadro(i):
    """dibuja el fotograma i entero"""
    k = i
    for f, n in PLANOS:
        if k < n:
            break
        k -= n
    k = k if f in (p6, p5) else k // 2 * 2  # un dibujo cada dos fotogramas, como en el anime; el golpe, a todos
    s = skia.Surface(W, H)
    c = s.getCanvas()
    c.clear(skia.ColorBLACK)
    f(c, k, s) if f is p6 else f(c, k)
    a = cv2.cvtColor(s.toarray(colorType=skia.kRGBA_8888_ColorType), cv2.COLOR_RGBA2BGR).astype(np.float32)
    if not (f is p6 and k < 2):  # resplandor en lo más claro y esquinas algo oscuras
        b = cv2.resize(
            cv2.GaussianBlur(cv2.resize(np.clip(a - 150, 0, 255), (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 7),
            (W, H),
        )
        a += b * 0.5
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        a *= (1 - 0.14 * (((X - W / 2) / (W * 0.6)) ** 2 + ((Y - H / 2) / (H * 0.6)) ** 2) ** 1.3)[..., None]
    a += cv2.resize(np.random.default_rng(i // 2).normal(0, 3.4, (H // 2, W // 2)).astype(np.float32), (W, H))[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


# --- las órdenes ---
def prepara():
    cv2.setNumThreads(1)


def video(procesos):
    import imageio_ffmpeg

    fondo()
    destino = SALIDA / "pelea.mp4"
    ff = subprocess.Popen(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "medium",
            "-threads",
            "2",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(destino),
        ],
        stdin=subprocess.PIPE,
    )
    with Pool(procesos, prepara) as pool:
        for i, a in enumerate(pool.imap(cuadro, range(TOTAL))):
            ff.stdin.write(a.tobytes())
            print(f"\rfotograma {i+1} de {TOTAL}", end="", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("\nffmpeg no ha podido guardar el vídeo")
    print(f"\n{destino}")


def guarda(nombre, a):
    SALIDA.mkdir(exist_ok=True)
    ok, b = cv2.imencode(Path(nombre).suffix, a)
    (SALIDA / nombre).write_bytes(b.tobytes())
    print(SALIDA / nombre)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    o = p.add_subparsers(dest="orden", required=True)
    v = o.add_parser("video")
    v.add_argument("--procesos", type=int, default=max(1, min(4, (os.cpu_count() or 2) - 1)))
    o.add_parser("hoja")
    f = o.add_parser("foto")
    f.add_argument("segundo", type=float)
    a = p.parse_args()
    if a.orden == "video":
        video(a.procesos)
    elif a.orden == "foto":
        guarda("foto.png", cuadro(min(TOTAL - 1, max(0, int(a.segundo * FPS)))))
    else:
        L = [cv2.resize(cuadro(int((i + 0.6) * TOTAL / 12)), (360, 640), interpolation=cv2.INTER_AREA) for i in range(12)]
        guarda("hoja.jpg", np.vstack([np.hstack(L[i : i + 6]) for i in (0, 6)]))


if __name__ == "__main__":
    main()
