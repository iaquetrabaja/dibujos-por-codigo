"""Voces, efectos y música.

Hay efectos y música fabricados aquí con números, sin grabaciones de nadie, y también se pueden usar archivos."""
import math
import subprocess
import wave

import imageio_ffmpeg
import numpy as np

from .util import SIN_VENTANA

SR = 48000


def lee_voz(archivo):
    """Lee un WAV de 16 bits, quita los silencios de los lados y lo deja a un volumen fijo."""
    with wave.open(str(archivo), "rb") as w:
        if w.getsampwidth() != 2:
            raise SystemExit(f"{archivo}: guarda la voz como WAV de 16 bits")
        y = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
        y = y.reshape(-1, w.getnchannels()).mean(1)
        y = _cambia_frecuencia(y, w.getframerate())
    fuerte = np.where(np.abs(y) > 0.02 * np.abs(y).max())[0] if len(y) else []
    if not len(fuerte):
        raise SystemExit(f"{archivo}: el audio está vacío")
    y = y[max(0, fuerte[0] - SR // 40):fuerte[-1] + SR // 17]
    y = y * 0.1 / math.sqrt(np.mean(y[np.abs(y) > 0.05 * np.abs(y).max()] ** 2))    # -20 dB de media
    borde = SR // 200
    y[:borde] *= np.linspace(0, 1, borde)
    y[-borde:] *= np.linspace(1, 0, borde)
    return y.astype(np.float32)


def _cambia_frecuencia(y, original):
    if original == SR:
        return y
    n = round(len(y) * SR / original)
    espectro = np.fft.rfft(y)
    nuevo = np.zeros(n // 2 + 1, complex)
    m = min(len(espectro), len(nuevo))
    nuevo[:m] = espectro[:m]
    return np.fft.irfft(nuevo, n) * n / len(y)


def _filtra(y, grave, agudo):
    """Deja pasar solo una banda de frecuencias, con los bordes suaves."""
    f = np.fft.rfftfreq(len(y), 1 / SR)
    paso = 1 / (1 + (grave / np.maximum(f, 1)) ** 4) / (1 + (f / agudo) ** 4)
    return np.fft.irfft(np.fft.rfft(y) * paso, len(y))


def _ajusta(y, decibelios):
    return y / max(np.abs(y).max(), 1e-9) * 10 ** (decibelios / 20)


# ---------------------------------------------------------------- efectos

def paso(azar):
    """Nieve que cruje: muchos granitos de ruido seguidos."""
    n = int(0.24 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for _ in range(70):
        i = int(abs(azar.normal(0.05, 0.04)) * SR) % (n - 300)
        y[i:i + 260] += azar.normal(0, 1, 260) * np.exp(-np.arange(260) / 60) * azar.random()
    grave = _filtra(azar.normal(0, 1, n), 70, 260) * np.exp(-t * 38) * 3
    return _filtra(y, 500, 5200) + grave


def cazo(azar):
    """Metal que tintinea."""
    t = np.arange(int(0.5 * SR)) / SR
    base = azar.uniform(1150, 1300)
    return sum(a * np.sin(2 * np.pi * base * f * t) * np.exp(-t * c)
               for f, a, c in ((1, 1, 13), (2.32, 0.6, 18), (3.87, 0.35, 26), (5.21, 0.2, 40)))


def papel(azar):
    t = np.arange(int(0.3 * SR)) / SR
    return _filtra(azar.normal(0, 1, len(t)), 1800, 9000) * np.sin(np.pi * t / 0.3) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 21 * t))


def tela(azar):
    t = np.arange(int(0.26 * SR)) / SR
    return _filtra(azar.normal(0, 1, len(t)), 250, 1900) * np.sin(np.pi * t / 0.26) ** 2


def camara(azar):
    """Clic, clac y el motorcito que saca la foto."""
    t = np.arange(int(1.0 * SR)) / SR
    y = np.zeros(len(t))
    for cuando in (0.0, 0.07):
        i = int(cuando * SR)
        y[i:i + 900] += azar.normal(0, 1, 900) * np.exp(-np.arange(900) / 130)
    motor = np.sign(np.sin(2 * np.pi * 95 * t)) * 0.14 + _filtra(azar.normal(0, 1, len(t)), 700, 2600) * 0.35
    return _filtra(y, 600, 9000) + motor * ((t > 0.2) & (t < 0.85)) * np.minimum(1, np.minimum((t - 0.2) * 30, (0.85 - t) * 20)).clip(0)


def toque(azar):
    """Golpecito de madera, para subrayar un gesto."""
    t = np.arange(int(0.2 * SR)) / SR
    return np.sin(2 * np.pi * (520 * t + 6 * np.exp(-t * 60))) * np.exp(-t * 32)


EFECTOS = dict(paso=paso, cazo=cazo, papel=papel, tela=tela, camara=camara, toque=toque)


# ---------------------------------------------------------------- ambiente y música

def viento(duracion, azar):
    n = int(duracion * SR)
    t = np.arange(n) / SR
    ruido = azar.normal(0, 1, n)
    grave, silbido = _filtra(ruido, 90, 420), _filtra(ruido, 500, 900)
    return grave / grave.std() * (0.7 + 0.3 * np.sin(t * 0.5)) + silbido / silbido.std() * 0.25 * (0.5 + 0.5 * np.sin(t * 0.8 + 1)) ** 2


def cuerda(nota, dura=0.5):
    """Cuerda pellizcada: ruido que da vueltas y se va apagando (Karplus-Strong). nota: número MIDI."""
    periodo = SR / (440 * 2 ** ((nota - 69) / 12))
    n, largo = int(dura * SR), int(periodo)
    y = np.zeros(n + largo)
    y[:largo] = _filtra(np.random.default_rng(nota).normal(0, 1, SR), 100, 3000)[:largo]
    for i in range(largo, n + largo, largo):                 # vuelta a vuelta, que en Python es mucho más rápido
        anterior = y[i - largo:i]
        trozo = (anterior * 0.5 + np.roll(anterior, 1) * 0.5) * 0.985
        fin = min(largo, n + largo - i)
        y[i:i + fin] = trozo[:fin]
    t = np.arange(n) / SR
    return y[:n] / max(np.abs(y).max(), 1e-9) * np.minimum(1, (dura - t) * 20) * np.exp(-t * 4)


# Melodía propia, en corcheas. 0 = silencio.
MELODIA = [69, 0, 72, 0, 76, 0, 74, 72, 71, 0, 74, 0, 68, 0, 0, 0,
           69, 0, 72, 0, 77, 0, 76, 74, 76, 0, 71, 0, 69, 0, 0, 0]
BAJO = [45, 0, 52, 0, 45, 0, 52, 0, 40, 0, 47, 0, 40, 0, 47, 0]


def musica(duracion, corchea=0.24):
    y = np.zeros(int((duracion + 1) * SR))
    for i in range(int(duracion / corchea)):
        for notas, volumen in ((MELODIA, 1.0), (BAJO, 0.8)):
            nota = notas[i % len(notas)]
            if nota:
                sonido, desde = cuerda(nota) * volumen, int(i * corchea * SR)
                y[desde:desde + len(sonido)] += sonido
    return y[:int(duracion * SR)]


# ---------------------------------------------------------------- mezcla

def lee_audio(archivo, canales=1):
    """Cualquier audio (wav, mp3...) a 48 kHz."""
    orden = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(archivo), "-f", "f32le", "-ac", str(canales), "-ar", str(SR), "-"]
    hecho = subprocess.run(orden, capture_output=True, creationflags=SIN_VENTANA)
    if hecho.returncode:
        raise SystemExit(f"No puedo leer el audio {archivo}")
    y = np.frombuffer(hecho.stdout, np.float32).astype(np.float64)
    return y.reshape(-1, canales) if canales > 1 else y


def _efecto(escena, nombre, azar):
    """Un sonido de la lista de aquí arriba o un archivo que esté junto al guion."""
    if nombre in EFECTOS:
        return EFECTOS[nombre](azar)
    archivo = escena.carpeta / nombre
    if not archivo.exists():
        raise SystemExit(f"No existe el sonido '{nombre}'. Pon un archivo o uno de estos: {', '.join(EFECTOS)}")
    return lee_audio(archivo)


def _ataque(y):
    """Segundos que pasan hasta que el sonido golpea de verdad: así se puede hacer coincidir con el dibujo."""
    fuerza = np.abs(y)
    return float(np.argmax(fuerza > fuerza.max() * 0.25)) / SR


def _pista_de_musica(escena, n):
    """"musica": true (la de aquí), false, o una lista de trozos con "archivo", "desde" y "hasta" (planos)."""
    datos = escena.datos.get("musica", True)
    if datos is True:
        m = musica(escena.duracion)
        return np.repeat((m / m.std() * 0.1)[:, None], 2, 1)[:n]
    pista = np.zeros((n, 2))
    planos = {p.get("id"): p for p in escena.planos}
    for trozo in datos or []:
        a = planos[trozo["desde"]]["inicio"] + trozo.get("mas", 0) if "desde" in trozo else 0.0
        b = planos[trozo["hasta"]]["inicio"] + trozo.get("hasta_mas", 0) if "hasta" in trozo else escena.duracion
        salta = trozo.get("salta", 0)
        y = lee_audio(escena.carpeta / trozo["archivo"], 2)[int(salta * SR):][:int((b - a) * SR)]
        y = y / max(y.std(), 1e-6) * 0.1 * 10 ** (trozo.get("volumen", 0) / 20)
        entra, sale = int(trozo.get("entra", 0.05) * SR), int(trozo.get("sale", 0.03) * SR)
        y[:entra] *= np.linspace(0, 1, entra)[:, None]
        y[-sale:] *= np.linspace(1, 0, sale)[:, None]
        i = int(a * SR)
        pista[i:i + len(y)] += y[:n - i]
    return pista


def mezcla_todo(escena):
    """Devuelve el sonido entero de la escena en estéreo."""
    azar = np.random.default_rng(3)
    n = int(escena.duracion * SR)
    pista, voz = np.zeros((n, 2)), np.zeros(n)

    def pon(y, t, lado=0.0):
        i = int(t * SR)
        if i < 0:
            y, i = y[-i:], 0
        y = y[:max(0, n - i)]
        pista[i:i + len(y), 0] += y * (1 - max(lado, 0) * 0.6)
        pista[i:i + len(y), 1] += y * (1 + min(lado, 0) * 0.6)

    for t, y in escena.voces:
        i = int(t * SR)
        y = y[:max(0, n - i)]
        voz[i:i + len(y)] += y
    pasos = escena.datos.get("sonido_pasos")                 # varios archivos: así no suenan todos iguales
    for k, (t, x, actor, pie) in enumerate(escena.pisadas):
        if t < 0:
            continue
        camara = escena.camara_en(escena.plano_en(t), t)     # suena por el lado donde se ve
        lado = max(-1.0, min(1.0, (x - camara.x) / camara.ancho * 2))
        crujido = _efecto(escena, pasos[k % len(pasos)], azar) if pasos else paso(azar)
        pon(_ajusta(crujido, escena.datos.get("volumen_pasos", -17) + 2 * azar.random()), t - 0.02, lado)
        if actor.dibujo.datos.get("colgantes") and k % 2 == 0:
            pon(_ajusta(cazo(azar), -27), t + 0.05, lado)
    for efecto in escena.efectos:
        if "sonido" in efecto:
            sonido = _efecto(escena, efecto["sonido"], azar)
            if "corta" in efecto:
                sonido = sonido[:int(efecto["corta"] * SR)].copy()
                fin = min(len(sonido), SR // 8)
                sonido[-fin:] *= np.linspace(1, 0, fin)
            pon(_ajusta(sonido, efecto.get("volumen", -14)), efecto["t"] - efecto.get("golpe_en", _ataque(sonido)), efecto.get("lado", 0))

    # La voz va a -20 dB. La música, más de 20 dB por debajo cuando alguien habla y 11 cuando no.
    hablan = np.convolve(np.pad((np.abs(voz) > 1e-3).astype(np.float32)[::480], 20), np.ones(41) / 14, "valid").clip(0, 1)
    baja = np.interp(np.arange(n), np.arange(len(hablan)) * 480, hablan)[:, None]
    pista += _pista_de_musica(escena, n) * 10 ** ((-11 - 14.5 * baja) / 20)
    if escena.datos.get("viento", True):
        archivo = escena.datos.get("sonido_viento")
        v = lee_audio(escena.carpeta / archivo) if archivo else viento(escena.duracion, azar)
        v = np.resize(v, n)
        pista += (v / v.std())[:, None] * 10 ** ((-37 - 5 * baja) / 20)
    pista += voz[:, None]
    final = int(0.6 * SR)
    pista[-final:] *= np.linspace(1, 0, final)[:, None] ** 0.5
    return pista


def pico_real(y):
    """El pico de verdad de cada muestra: también mira cuatro puntos entre una muestra y la siguiente."""
    largo = len(y)
    fino = np.fft.irfft(np.fft.rfft(y, axis=0), largo * 4, axis=0) * 4
    return np.abs(fino).max(1).reshape(largo, 4).max(1)


def volumen_final(y, objetivo=-14.0, techo=-2.0):
    """Sube todo por igual hasta 'objetivo' LUFS y frena solo los picos que se pasen."""
    for _ in range(3):
        y = y * 10 ** ((objetivo - mide_volumen(y)) / 20)
        tope = 10 ** (techo / 20)
        necesita = np.minimum(1, tope / np.maximum(pico_real(y), 1e-9))
        bloque = SR // 200                                   # 5 ms
        faltan = -len(necesita) % bloque
        minimos = np.pad(necesita, (0, faltan), constant_values=1).reshape(-1, bloque).min(1)
        minimos = np.minimum.reduce([np.roll(minimos, d) for d in range(-3, 4)])
        suaves = np.convolve(np.pad(minimos, 3, mode="edge"), np.ones(7) / 7, "valid")
        centros = (np.arange(len(suaves)) + 0.5) * bloque
        y = y * np.minimum(np.interp(np.arange(len(y)), centros, suaves), 1)[:, None]
    return y.clip(-10 ** (techo / 20), 10 ** (techo / 20))


def mide_volumen(y):
    """LUFS según la norma ITU-R BS.1770: filtro K, bloques de 400 ms y dos puertas."""
    f = np.fft.rfftfreq(len(y), 1 / SR)
    z = np.exp(-2j * np.pi * f / SR)
    k = ((1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z ** 2)
         / (1 - 1.69065929318241 * z + 0.73248077421585 * z ** 2)
         * (1 - 2 * z + z ** 2) / (1 - 1.99004745483398 * z + 0.99007225036621 * z ** 2))
    filtrado = np.fft.irfft(np.fft.rfft(y, axis=0) * k[:, None], len(y), axis=0)
    suma = np.cumsum(np.vstack([np.zeros(y.shape[1]), filtrado ** 2]), 0)
    largo, salto = int(0.4 * SR), int(0.1 * SR)
    i = np.arange(0, len(y) - largo + 1, salto)
    energia = ((suma[i + largo] - suma[i]) / largo).sum(1)
    niveles = -0.691 + 10 * np.log10(energia + 1e-12)
    energia, niveles = energia[niveles > -70], niveles[niveles > -70]
    umbral = -0.691 + 10 * np.log10(energia.mean()) - 10
    return float(-0.691 + 10 * np.log10(energia[niveles > umbral].mean()))


def guarda_wav(ruta, y):
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y.clip(-1, 1) * 32767).astype("<i2").tobytes())
