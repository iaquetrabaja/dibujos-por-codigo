"""Los pinceles: línea de tinta, sombra dura, humo, fuego y fondos pintados.

Todo son curvas y números. Aquí no se abre ninguna imagen.
"""

import math
from pathlib import Path

import cv2
import numpy as np
import skia

W, H = 1080, 1920  # tamaño del vídeo


def col(h, a=255):
    """color de "#rrggbb" a skia"""
    if isinstance(h, tuple):
        return skia.Color(*h[:3], a)
    return skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), a)


def P(h, a=255, **k):
    return skia.Paint(Color=col(h, a), AntiAlias=True, **k)


def spl(pts, cerr=True, n=10):
    """curva suave que pasa por los puntos"""
    p = np.array(pts, float)
    N = len(p)
    o = []
    for i in range(N if cerr else N - 1):
        a, b, c, d = (
            (p[(i - 1) % N], p[i], p[(i + 1) % N], p[(i + 2) % N])
            if cerr
            else (p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, N - 1)])
        )
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    if not cerr:
        o.append(p[-1])
    return np.array(o)


def rec(pts, n=6):
    """polígono de aristas rectas, repartido en puntos"""
    p = np.array(pts, float)
    return np.concatenate(
        [p[i] + (p[(i + 1) % len(p)] - p[i]) * np.linspace(0, 1, n, endpoint=False)[:, None] for i in range(len(p))]
    )


def pth(q, cerr=True):
    s = skia.Path()
    s.moveTo(float(q[0][0]), float(q[0][1]))
    for x, y in q[1:]:
        s.lineTo(float(x), float(y))
    if cerr:
        s.close()
    return s


def nor(q, cerr):
    """hacia dónde mira el borde en cada punto"""
    t = (np.roll(q, -1, 0) - np.roll(q, 1, 0)) if cerr else np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-6
    return np.stack([-t[:, 1], t[:, 0]], 1)


def tinta(c, q, w=5, color="#0b0d1c", cerr=False, luz=(-0.6, -0.8), sem=0, punta=True):
    """línea de tinta: más gorda en la sombra, afilada en las puntas y con algo de temblor"""
    q = np.array(q, float)
    r = np.random.default_rng(sem)
    n = nor(q, cerr)
    N = len(q)
    if cerr:
        m = q.mean(0)
        s = np.sign(((q - m) * n).sum(1).mean()) or 1
        g = w * (0.55 + 0.75 * np.clip(-(n * s @ np.array(luz)), 0, 1))
    else:
        u = np.linspace(0, 1, N)
        g = w * (np.sin(np.pi * np.clip(u * 0.92 + 0.06, 0, 1)) ** 0.6 if punta else np.ones(N))
    g = g * (1 + 0.12 * np.interp(np.arange(N), np.linspace(0, N, 9), r.normal(0, 1, 9)))
    a = q + n * g[:, None] / 2
    b = q - n * g[:, None] / 2
    if cerr:
        s = pth(a)
        s.addPath(pth(b))
        s.setFillType(skia.PathFillType.kEvenOdd)
    else:
        s = pth(np.concatenate([a, b[::-1]]))
    c.drawPath(s, P(color))


def cel(c, q, luz, som, L=(-16, -18), rim=None, R=(-7, -4), w=5, sem=0, dentro=None, linea="#0b0d1c"):
    """una pieza de dibujo animado: luz, sombra dura desplazada, filo de contraluz y tinta"""
    s = pth(q)
    c.save()
    c.clipPath(s, skia.ClipOp.kIntersect, True)
    if rim:
        c.drawPaint(P(rim))
        c.save()
        c.translate(*R)
        c.clipPath(s, skia.ClipOp.kIntersect, True)
        c.translate(-R[0], -R[1])
    c.drawPaint(P(som))
    c.save()
    c.translate(*L)
    c.drawPath(s, P(luz))
    c.restore()
    if dentro:
        dentro(c)
    if rim:
        c.restore()
    c.restore()
    if w:
        tinta(c, q, w, linea, True, sem=sem)


def miembro(ps, ws, n=8):
    """brazo o pierna: una línea de puntos (ps) con su grosor en cada uno (ws)"""
    e = spl(ps, False, n)
    g = np.interp(np.linspace(0, 1, len(e)), np.linspace(0, 1, len(ws)), ws)
    m = nor(e, False)
    a = e + m * g[:, None] / 2
    b = e - m * g[:, None] / 2
    t0 = e[0] - e[2]
    t0 = t0 / (np.linalg.norm(t0) + 1e-6) * g[0] * 0.3
    t1 = e[-1] - e[-3]
    t1 = t1 / (np.linalg.norm(t1) + 1e-6) * g[-1] * 0.3
    return np.concatenate([a, [e[-1] + t1], b[::-1], [e[0] + t0]])


_n = {}


def ruido(w, h, esc, sem=0, oct=3):
    k = (w, h, esc, sem, oct)
    if k not in _n:
        r = np.random.default_rng(sem)
        o = np.zeros((h, w), np.float32)
        a = 1
        for i in range(oct):
            e = max(esc / 2**i, 2)
            g = r.random((int(h / e) + 3, int(w / e) + 3)).astype(np.float32)
            o += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
            a *= 0.5
        _n[k] = (o - o.min()) / (o.max() - o.min())
        if len(_n) > 14:
            _n.pop(next(iter(_n)))
    return _n[k]


def ruidoc(w, h, esc, sem):
    """ruido que casa por los bordes: puede avanzar sin que se vea el corte"""
    k = ("c", w, h, esc, sem)
    if k not in _n:
        r = np.random.default_rng(sem)
        fy = np.fft.fftfreq(h)[:, None]
        fx = np.fft.rfftfreq(w)[None]
        o = 0
        for i in range(3):
            q = esc / 2**i * 0.42
            z = np.fft.irfft2(np.fft.rfft2(r.normal(0, 1, (h, w))) * np.exp(-2 * (np.pi * q) ** 2 * (fx**2 + fy**2)), (h, w))
            o = o + z / z.std() * 0.5**i
        _n[k] = np.clip(0.5 + o / o.std() * 0.2, 0, 1).astype(np.float32)
    return _n[k]


def humo(c, bolas, luz, som, tin="#141a3a", L=(-0.22, -0.28), w=5):
    """nube de humo: cada bola (x, y, radio) saca otras más pequeñas alrededor"""
    B = []
    for i, (x, y, r) in enumerate(bolas):
        g = np.random.default_rng(i + 5)
        B.append((x, y, r, 1))
        for j in range(6):
            t = j / 6 * 6.283 + g.uniform(-0.4, 0.4)
            q = r * g.uniform(0.3, 0.56)
            B.append((x + math.cos(t) * r * 0.82, y + math.sin(t) * r * 0.7, q, 0))
    for x, y, r, _ in B:
        c.drawCircle(x, y, r + w, P(tin))
    for x, y, r, _ in B:
        c.drawCircle(x, y, r, P(som))
    for x, y, r, g in B:
        c.drawCircle(x + L[0] * r, y + L[1] * r - r * 0.1, r * (0.66 if g else 0.7), P(luz))
    for i, (x, y, r) in enumerate(bolas):
        t = i * 2.4
        tinta(c, [(x + math.cos(t + u) * r * 0.55, y + math.sin(t + u) * r * 0.5) for u in np.linspace(0, 1.7, 9)], w * 0.9, tin)


def pega(c, a, modo=skia.BlendMode.kSrcOver):
    c.drawImage(
        skia.Image.fromarray(a.copy(order="C"), colorType=skia.kRGBA_8888_ColorType),
        0,
        0,
        skia.SamplingOptions(skia.FilterMode.kLinear),
        skia.Paint(BlendMode=modo),
    )


def energia(
    c,
    dib,
    k,
    viento=(-1, -0.5),
    fuerza=1.0,
    colores=("#e8481c", "#ffa01e", "#ffe37a", "#fffdf0"),
    um=(0.17, 0.3, 0.47, 0.68),
    largo=60,
    halo=0.55,
):
    """fuego de anime: la silueta que se le pide, movida por ruido que avanza y cortada en cuatro colores planos"""
    w, h = W // 4, H // 4
    s = skia.Surface(w, h)
    cc = s.getCanvas()
    cc.clear(0)
    cc.scale(0.25, 0.25)
    dib(cc, P("#ffffff"))
    m = s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3].astype(np.float32) / 255
    f = m.copy()
    for i in range(1, 8):
        d = i / 7 * largo * fuerza / 4
        f = np.maximum(f, cv2.warpAffine(m, np.float32([[1, 0, viento[0] * d], [0, 1, viento[1] * d]]), (w, h)) * (1 - i / 8.5))
    f = cv2.GaussianBlur(f, (0, 0), 4.5 * fuerza + 1.5)
    n1 = np.roll(ruidoc(w, h, 34, 1), (int(viento[1] * k * 9), int(viento[0] * k * 9)), (0, 1))
    n2 = np.roll(ruidoc(w, h, 15, 2), (int(viento[1] * k * 15), int(viento[0] * k * 15)), (0, 1))
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    am = 13 * fuerza
    f = cv2.remap(f, X + (n1 - 0.5) * am * 2, Y + (n2 - 0.5) * am * 2, cv2.INTER_LINEAR) * (0.45 + 1.05 * n1)
    F = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
    o = np.zeros((H, W, 4), np.uint8)
    if halo:
        g = cv2.resize(cv2.GaussianBlur(f, (0, 0), 22), (W, H))
        hc = np.array([int(colores[0][i : i + 2], 16) for i in (1, 3, 5)])
        pega(
            c,
            np.dstack([(np.clip(g * halo * 2.2, 0, 1)[..., None] * hc), np.clip(g * 255, 0, 255)]).astype(np.uint8),
            skia.BlendMode.kPlus,
        )
    for co, u in zip(colores, um):
        o[F > u] = [int(co[i : i + 2], 16) for i in (1, 3, 5)] + [255]
    pega(c, o)


def chispas(c, x, y, n, r, k, sem=0, colores=("#ffd35a", "#ff7a1e"), ang=(0, 6.283), w=5):
    """chispas que salen de un punto y caen"""
    g = np.random.default_rng(sem)
    for i in range(n):
        a = g.uniform(*ang)
        v = g.uniform(0.3, 1) * r
        t = (k * g.uniform(0.05, 0.12) + g.random()) % 1
        d = v * t**0.6
        l = v * 0.16 * (1 - t) + 4
        X, Y = x + math.cos(a) * d, y + math.sin(a) * d + 90 * t * t
        tinta(
            c,
            [(X + math.cos(a) * l * j / 4, Y + math.sin(a) * l * j / 4) for j in range(5)],
            w * (1.2 - t),
            colores[i % len(colores)],
        )


def radiales(c, x, y, sem, n=90, r0=330, color="#ffffff", a=255, ancho=0.022, dr=0.5):
    """líneas de velocidad hacia un punto"""
    g = np.random.default_rng(sem)
    for i in range(n):
        t = g.uniform(0, 6.283)
        d = ancho * g.uniform(0.25, 1.3)
        r = r0 * (1 + g.random() * dr)
        c.drawPath(
            pth(
                [
                    (x + math.cos(t) * r, y + math.sin(t) * r),
                    (x + math.cos(t - d) * 2300, y + math.sin(t - d) * 2300),
                    (x + math.cos(t + d) * 2300, y + math.sin(t + d) * 2300),
                ]
            ),
            P(color, a),
        )


def pinta(dib, w, h, sem=0, pasos=((46, 2600), (24, 6500), (9, 15000)), jit=5):
    """fondo pintado: se dibuja plano y se cubre de pinceladas que toman su color"""
    s = skia.Surface(w, h)
    dib(s.getCanvas())
    b = s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].copy()
    gr = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gr = cv2.GaussianBlur(gr, (0, 0), 7)
    gx, gy = cv2.Sobel(gr, 5, 1, 0), cv2.Sobel(gr, 5, 0, 1)
    det = cv2.GaussianBlur(np.abs(gx) + np.abs(gy), (0, 0), 6)
    r = np.random.default_rng(sem)
    c = s.getCanvas()
    fl = ruido(w, h, 260, 9)
    for tam, n in pasos:
        for x, y in zip(r.integers(0, w, n), r.integers(0, h, n)):
            if tam > 20 and det[y, x] > 7:
                continue
            a = math.atan2(gy[y, x], gx[y, x]) + math.pi / 2 if det[y, x] > 4 else (fl[y, x] - 0.5) * 1.1
            l = tam * r.uniform(1, 2.4)
            q = np.clip(b[y, x] * 1.0 + r.normal(0, jit) + r.normal(0, jit * 0.35, 3), 0, 255).astype(int)
            dx, dy = math.cos(a) * l / 2, math.sin(a) * l / 2
            c.drawLine(
                float(x - dx),
                float(y - dy),
                float(x + dx),
                float(y + dy),
                skia.Paint(
                    Color=skia.Color(*map(int, q), 200),
                    StrokeWidth=float(tam * r.uniform(0.35, 0.8)),
                    StrokeCap=skia.Paint.kRound_Cap,
                    AntiAlias=True,
                ),
            )
    return s.makeImageSnapshot()


TF = skia.Typeface.MakeFromFile(str(Path(__file__).with_name("Anton-Regular.ttf")))


def letra(t, tam):
    return skia.Font(TF, tam)


def texto(c, t, x, y, tam, color, centro=False):
    f = letra(t, tam)
    c.drawString(t, x - (f.measureText(t) / 2 if centro else 0), y, f, P(color))
