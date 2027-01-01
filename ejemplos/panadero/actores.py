"""Los dos personajes: el panadero y el monstruo de cajas.

El panadero se dibuja a partir de una postura: dónde están la cadera, el pecho, la cabeza,
los codos, las manos, las rodillas y los pies. Cambias esos números y cambia la postura.
"""

from pinceles import *

PIEL, PIELS = "#f0b48a", "#8d5a72"
CAM, CAMS = "#7d2436", "#3b1638"
DEL, DELS = "#e9e4d6", "#7c80ab"
PAN, PANS = "#3a4468", "#1b2044"
GOR, GORS = "#fbf6ea", "#8b90bd"
PELO = "#2b2030"
RIM = "#ff9a3c"
A = np.array


def puno(c, x, y, r, ang, sem=0, rim=RIM, w=5):
    """puno de lado, mirando a la derecha"""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(r / 50, r / 50)
    cel(
        c,
        spl([(-48, -30), (-10, -44), (30, -42), (48, -24), (50, 4), (44, 30), (16, 42), (-20, 38), (-50, 28)]),
        PIEL,
        PIELS,
        (-9, -12),
        rim,
        (-5, 0),
        w * 50 / r * 0.9,
        sem,
    )
    for yy in (-20, 2, 22):
        tinta(c, spl([(46, yy), (24, yy - 3), (8, yy)], False), 4 * 50 / r * 0.9)
    cel(
        c,
        spl([(-20, 2), (6, -4), (28, 6), (24, 20), (-4, 22), (-24, 18)]),
        PIEL,
        PIELS,
        (-4, -7),
        None,
        w=4 * 50 / r * 0.9,
        sem=sem + 1,
    )
    c.restore()


def cabeza(c, x, y, s, ang, sem=0, grito=False, rim=RIM):
    """cabeza tres cuartos a la derecha, tamano medio"""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(s, s)
    w = 5 / max(s, 0.6)
    cel(
        c,
        spl([(-50, -30), (-46, 20), (-26, 54), (10, 66), (38, 56), (50, 30), (52, 8), (48, -30), (0, -48)]),
        PIEL,
        PIELS,
        (-10, -16) if not rim else (-14, -8),
        rim,
        (-6, 0),
        w,
        sem,
    )
    c.drawPath(pth(spl([(-52, -34), (-50, 14), (-34, 22), (-28, -6), (-20, -30)])), P(PELO))
    cel(c, spl([(-40, -4), (-28, -10), (-22, 4), (-30, 20), (-40, 14)]), PIEL, PIELS, (-3, -5), None, w=w * 0.7, sem=sem)
    tinta(c, spl([(-4, -12), (14, -6), (27, 1)], False), w * 2.6, PELO)
    tinta(c, spl([(34, 1), (43, -6), (54, -11)], False), w * 2.4, PELO)  # cejas
    for ex in (12, 41):
        c.drawPath(pth(spl([(ex - 10, 2), (ex, 0), (ex + 9, 5), (ex + 6, 12), (ex - 7, 11)])), P("#fff7e6"))
        c.drawCircle(ex + 3, 6, 4.4, P("#1a1020"))
        tinta(c, [(ex - 12, 2), (ex, 0), (ex + 11, 5)], w)
    cel(c, spl([(28, 8), (42, 20), (44, 30), (30, 32), (20, 26)]), PIEL, PIELS, (-4, -6), None, w=w * 0.7, sem=sem)
    if grito:
        c.drawPath(pth(spl([(12, 42), (44, 40), (42, 58), (20, 62)])), P("#3a0f1e"))
        c.drawPath(pth([(15, 43), (43, 41), (42, 47), (17, 48)]), P("#ffffff"))
    cel(
        c,
        spl([(30, 30), (48, 34), (62, 46), (46, 46), (32, 41), (12, 48), (-6, 50), (8, 36)]),
        "#4a3442",
        PELO,
        (-2, -5),
        None,
        w=w * 0.7,
        sem=sem,
    )  # bigote
    cel(
        c,
        spl([(-58, -34), (-74, -74), (-50, -112), (-8, -122), (34, -116), (66, -86), (56, -34)]),
        GOR,
        GORS,
        (-14, -14) if not rim else (-16, -6),
        rim,
        (-7, 0),
        w,
        sem,
    )
    for a in ([(-30, -36), (-38, -70), (-24, -92)], [(6, -38), (4, -74), (14, -96)], [(36, -38), (42, -66), (38, -82)]):
        tinta(c, spl(a, False), w * 0.8, "#5b5f92")
    cel(c, spl([(-58, -38), (0, -54), (56, -38), (56, -16), (0, -30), (-56, -14)]), GOR, GORS, (-10, -8), rim, (-6, 0), w, sem)
    c.restore()


def panadero(c, x, y, s, p, sem=0, rim=RIM, grito=False, pb=30, pf=30):
    """cuerpo entero. p es la postura (mira POSTURAS en pelea.py); pb y pf, el tamaño de cada puño"""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    w = 5 / max(s, 0.55)
    g = lambda k: A(p[k], float)
    ca, pe = g("cad"), g("pec")
    e = pe - ca
    e /= np.linalg.norm(e)
    l = A([-e[1], e[0]])

    def pierna(r, t, cl, so):
        k, f = g(r), g(t)
        cel(c, miembro([ca, (ca + k) / 2, k, (k + f) / 2, f], [88, 84, 70, 62, 54]), cl, so, (-12, -10), rim, (-6, 0), w, sem)
        tinta(c, spl([k + A([-22, -6]), k + A([4, 4]), k + A([22, -8])], False), w * 0.8)
        d = p.get(t + "a", 0)
        c.save()
        c.translate(*f)
        c.rotate(d)
        cel(
            c,
            spl([(-30, -16), (10, -20), (36, 0), (70, 8), (76, 28), (20, 32), (-32, 30)]),
            "#5a4a52",
            "#231b33",
            (-6, -10),
            rim,
            (-5, 0),
            w,
            sem,
        )
        c.restore()

    def brazo(h, co, m, r, cl, so):
        a, b, d = pe + A(h), g(co), g(m)
        cel(c, miembro([b, (b * 0.45 + d * 0.55), d], [60, 64, 40]), PIEL, PIELS, (-9, -12), rim, (-6, 0), w, sem)
        cel(c, miembro([a, (a + b) / 2, b, b + (d - b) * 0.14], [82, 80, 68, 72]), cl, so, (-10, -14), rim, (-6, 0), w, sem)
        v = d - b
        puno(c, *(d + v / np.linalg.norm(v) * r * 0.5), r, math.degrees(math.atan2(v[1], v[0])), sem, rim, w)

    brazo((20, 6), "cob", "mab", pb, CAMS, "#260d2a")
    pierna("rob", "pib", PANS, "#11152f")
    pierna("rof", "pif", PAN, PANS)
    cel(
        c,
        spl(
            [
                ca - l * 52,
                (ca + pe) / 2 - l * 70,
                pe - l * 72 + e * 16,
                pe + e * 48 - l * 24,
                pe + e * 48 + l * 26,
                pe + l * 70 + e * 8,
                (ca + pe) / 2 + l * 76,
                ca + l * 56,
                ca - e * 34,
            ]
        ),
        CAM,
        CAMS,
        (-16, -12),
        rim,
        (-7, 0),
        w,
        sem,
    )
    cel(
        c,
        spl(
            [
                ca - l * 46 - e * 70,
                ca - l * 40,
                (ca + pe) / 2 - l * 20,
                pe - l * 14 + e * 16,
                pe + l * 52 + e * 14,
                (ca + pe) / 2 + l * 76,
                ca + l * 62,
                ca + l * 70 - e * 80,
            ]
        ),
        DEL,
        DELS,
        (-16, -8),
        rim,
        (-7, 0),
        w,
        sem,
    )
    q = ca + e * 34
    tinta(c, spl([q - l * 52, q - e * 6, q + l * 66], False), w * 2, "#5b5f92")
    tinta(c, spl([ca + l * 10 - e * 66, ca + l * 4 - e * 10, ca + l * 22 + e * 10], False), w * 0.8, "#5b5f92")
    t = g("cab")
    cel(c, miembro([pe + e * 30, t], [50, 46]), PIEL, PIELS, (-20, -4), None, w=w, sem=sem)
    cabeza(c, *t, 0.86, p.get("cabg", 0), sem, grito, rim)
    brazo((-30, 10), "cof", "maf", pf, CAM, CAMS)
    c.restore()


CART, CARTS, CARTO = "#c68f55", "#6b4560", "#3e2a4c"


def web(c, w, h, v, luz=1.0):
    """cara de caja: una página web dibujada con rectángulos. v elige cuál de las cuatro"""
    F = "#dfe3f2" if luz else "#9aa0c8"
    G = "#9aa3c6"
    c.drawRect(skia.Rect(0, 0, w, h), P(F))
    b = max(h * 0.11, 14)
    c.drawRect(skia.Rect(0, 0, w, b), P("#5d678f"))
    for i, k in enumerate(("#ff8f8f", "#ffd98f", "#a8e0a8")):
        c.drawCircle(b * (0.6 + i * 0.75), b / 2, b * 0.24, P(k))
    u = lambda x, y, a, d, k: c.drawRect(skia.Rect.MakeXYWH(w * x, b + (h - b) * y, w * a, (h - b) * d), P(k))

    def foto(x, y, a, d):
        u(x, y, a, d, G)
        X, Y, AA, D = w * x, b + (h - b) * y, w * a, (h - b) * d
        c.drawPath(
            pth(
                [
                    (X + AA * 0.08, Y + D * 0.9),
                    (X + AA * 0.36, Y + D * 0.4),
                    (X + AA * 0.55, Y + D * 0.7),
                    (X + AA * 0.7, Y + D * 0.52),
                    (X + AA * 0.93, Y + D * 0.9),
                ]
            ),
            P("#eef1fb"),
        )
        c.drawCircle(X + AA * 0.72, Y + D * 0.28, min(AA, D) * 0.1, P("#eef1fb"))

    if v % 4 == 0:
        foto(0.06, 0.06, 0.88, 0.44)
        u(0.06, 0.58, 0.46, 0.09, "#4b5278")
        [u(0.06, 0.75 + i * 0.08, 0.8 - i * 0.2, 0.035, G) for i in range(2)]
        u(0.62, 0.66, 0.3, 0.14, "#7b6bd6")
    elif v % 4 == 1:
        u(0.07, 0.1, 0.5, 0.1, "#4b5278")
        [foto(0.06 + i * 0.31, 0.32, 0.27, 0.36) for i in range(3)]
        [u(0.06 + i * 0.31, 0.74, 0.22, 0.05, G) for i in range(3)]
    elif v % 4 == 2:
        u(0.07, 0.13, 0.56, 0.1, "#4b5278")
        [u(0.07, 0.36 + i * 0.1, 0.8 - 0.13 * (i % 3), 0.045, G) for i in range(4)]
        u(0.07, 0.8, 0.36, 0.13, "#7b6bd6")
    else:
        foto(0.06, 0.08, 0.42, 0.8)
        [u(0.54, 0.1 + i * 0.12, 0.38 - 0.1 * (i % 2), 0.05, G) for i in range(5)]
        u(0.54, 0.74, 0.3, 0.14, "#7b6bd6")


def caja(c, x, y, w, h, ang, v, d=(46, -34), sem=0, cara=None, k=5, frio="#5fd0ff"):
    """caja de carton con una web pegada: frente, lado y tapa"""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    r = np.random.default_rng(sem + 77)
    j = lambda: r.normal(0, 3)
    a, b, e, f = (
        (-w / 2 + j(), -h / 2 + j()),
        (w / 2 + j(), -h / 2 + j()),
        (w / 2 + j(), h / 2 + j()),
        (-w / 2 + j(), h / 2 + j()),
    )
    D = A(d, float)
    s = (b, e) if d[0] > 0 else (a, f)
    t = (a, b) if d[1] < 0 else (f, e)
    cel(c, rec([s[0], s[1], A(s[1]) + D, A(s[0]) + D]), CARTS, CARTO, (0, -h * 0.35), frio, (-5, 0), k, sem)
    cel(c, rec([t[0], t[1], A(t[1]) + D, A(t[0]) + D]), CART, CARTS, (-w * 0.2, 0), None, w=k, sem=sem)
    q = rec([a, b, e, f], 8)
    q = q + r.normal(0, 1.6, q.shape)

    def din(cc):
        m = min(w, h) * 0.07
        cc.save()
        cc.translate(-w / 2 + m, -h / 2 + m)
        if cara:
            cara(cc, w - 2 * m, h - 2 * m)
        else:
            web(cc, w - 2 * m, h - 2 * m, v)
        cc.restore()
        z = P("#2a2a66", 120)
        cc.drawPath(
            pth(
                [
                    (w * 0.5, -h * 0.5),
                    (w * 0.5, h * 0.5),
                    (-w * 0.5, h * 0.5),
                    (-w * 0.5, h * 0.3),
                    (w * 0.1, h * 0.12),
                    (w * 0.22, -h * 0.5),
                ]
            ),
            z,
        )
        cc.drawRect(skia.Rect.MakeXYWH(-w * 0.09, -h * 0.5, w * 0.18, h * 0.09), P("#e2c48a", 215))

    cel(c, q, CART, CARTS, (-9, -9), None, w=k * 1.15, sem=sem, dentro=din)
    c.restore()


def jeta(abre=0.0, golpe=False):
    def f(c, w, h):
        c.drawRect(skia.Rect(0, 0, w, h), P("#1b1f45"))
        c.drawRect(skia.Rect(0, 0, w, h * 0.13), P("#5d678f"))
        for i, k in enumerate(("#ff8f8f", "#ffd98f", "#a8e0a8")):
            c.drawCircle(h * (0.08 + i * 0.1), h * 0.065, h * 0.032, P(k))
        for s in (-1, 1):
            q = [
                (w * (0.5 + s * 0.4), h * 0.24),
                (w * (0.5 + s * 0.1), h * 0.44),
                (w * (0.5 + s * 0.16), h * 0.54),
                (w * (0.5 + s * 0.38), h * 0.46),
            ]
            if golpe:
                for z in (-1, 1):
                    tinta(
                        c,
                        [
                            (w * (0.5 + s * 0.25) - w * 0.09, h * 0.4 - z * h * 0.1),
                            (w * (0.5 + s * 0.25), h * 0.4),
                            (w * (0.5 + s * 0.25) + w * 0.09, h * 0.4 + z * h * 0.1),
                        ],
                        w * 0.05,
                        "#9ff0ff",
                        punta=False,
                    )
            else:
                c.drawPath(pth(q), P("#58cfff"))
                c.drawPath(pth(A(q) * 0.75 + A([w * (0.5 + s * 0.25), h * 0.42]) * 0.25), P("#f2feff"))
        n = 7
        y0, y1 = h * (0.68 - abre * 0.05), h * (0.78 + abre * 0.16)
        X = np.linspace(w * 0.12, w * 0.88, n)
        c.drawPath(
            pth(
                [(x, y0 + (h * 0.09 if i % 2 else 0)) for i, x in enumerate(X)]
                + [(x, y1 - (h * 0.09 if i % 2 else 0)) for i, x in reversed(list(enumerate(X)))]
            ),
            P("#58cfff"),
        )

    return f


def monstruo(c, x, y, s, q, sem=0, k=5):
    """q: tor(angulo), cab(dx,dy,ang), abre, brazos: listas de cajas (x,y,w,h,ang,v)"""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    k = k / max(s, 0.5)
    for i, b in enumerate(q["atras"]):
        caja(c, *b, sem=i + 20, k=k)
    for i, b in enumerate(
        ((-120, 300, 150, 190, 4, 2), (-150, 440, 190, 120, -3, 3), (130, 300, 150, 190, -5, 1), (150, 440, 200, 120, 3, 0))
    ):
        caja(c, *b, sem=i + 30, k=k)
    c.save()
    c.rotate(q["tor"], 0, 200) if 0 else c.rotate(q["tor"])
    caja(c, 0, 100, 430, 250, 2, 1, (70, -46), sem=40, k=k)
    caja(c, -14, -130, 520, 300, -3, 0, (80, -52), sem=41, k=k)
    a, b, d = q["cab"]
    caja(c, a, b, 300, 230, d, 0, (60, -44), sem=42, cara=jeta(q.get("abre", 0), q.get("golpe")), k=k)
    c.restore()
    for i, b in enumerate(q["delante"]):
        caja(c, *b, sem=i + 50, k=k)
    c.restore()
