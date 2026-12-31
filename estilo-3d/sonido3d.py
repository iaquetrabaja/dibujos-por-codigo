"""Mezcla de la escena 3D: voces, pasos, efectos del kit, viento y musica. En el tiempo bala todo se apaga menos las voces."""
import json, os
import numpy as np
from munecos import sonido as S
SR = S.SR


def busca_kit(carpeta):
    for c in (os.path.join(carpeta, 'sonidos'), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sonidos')):
        if os.path.exists(os.path.join(c, 'sounds.json')): return c


def nivel(y, db):
    """cuanto hay que multiplicar para que la parte hablada quede a ese volumen"""
    on = np.abs(y) > .1 * np.abs(y).max(); a, z = np.where(on)[0][[0, -1]]; return 10 ** (db / 20) / np.sqrt((y[a:z] ** 2).mean())


def mezcla(datos, voces, sonidos, dura, carpeta, salida):
    n = int(dura * SR); azar = np.random.default_rng(4); pista = np.zeros((n, 2)); voz = np.zeros(n); kit = busca_kit(carpeta); fichas = {}
    if kit: j = json.load(open(os.path.join(kit, 'sounds.json'), encoding='utf8')); fichas = {x['id']: x for x in (j['sounds'] if isinstance(j, dict) else j)}
    def pon(y, t, db, donde):
        y = y / max(np.abs(y).max(), 1e-9) * 10 ** (db / 20); i = int(t * SR); y = y[-i:] if i < 0 else y; i = max(i, 0); y = y[:max(0, n - i)]; donde[i:i + len(y)] += y if donde.ndim == 1 else y[:, None]
    for s in sonidos:
        if s.get('voz'): y = voces[s['voz']]; y = y * nivel(y, -20 + s.get('volumen', 0)); i = int(s['t'] * SR); voz[i:i + len(y)] += y[:n - i]
        elif s.get('paso'): pon(S.paso(azar), s['t'] - .02, -19 + 2 * azar.random(), pista)
        elif s.get('kit'):
            f = fichas.get(s['kit'])
            if not f: print('aviso: no encuentro el sonido', s['kit']); continue
            pon(S.lee_audio(os.path.join(kit, f.get('file') or f"sounds/{f['category']}/{f['id']}.wav")), s['t'] - f['sync']['at'], s.get('volumen', -16), pista)
        elif s.get('sonido'): pon(S.EFECTOS[s['sonido']](azar), s['t'], s.get('volumen', -16), pista)
    # reloj: 1 normal, 0 durante el tiempo bala
    t = np.arange(n) / SR; vivo = np.ones(n); de = 0.
    for p in datos['planos']:
        d = p.get('dura') or p.get('antes', 0) + (len(voces[p['voz']]) / SR if p.get('voz') else 0) + p.get('despues', 0)
        if p.get('para'): a = de + p['para']['t']; vivo *= 1 - np.clip((t - a) / .15, 0, 1) * np.clip((a + p['para']['dura'] - t) / .2, 0, 1)
        de += d
    habla = np.convolve(np.pad((np.abs(voz) > 1e-3).astype(np.float32)[::480], 20), np.ones(41) / 14, 'valid').clip(0, 1); baja = np.interp(np.arange(n), np.arange(len(habla)) * 480, habla)
    v = S.viento(dura, azar)[:n]; v = np.resize(v, n); pista += (v / v.std() * 10 ** ((-35 - 10 * baja) / 20) * (.12 + .88 * vivo))[:, None]
    if datos.get('musica', True): m = np.resize(S.musica(dura), n); m = m / m.std() * .1; pista += (m * 10 ** ((-13 - 9.5 * baja) / 20) * vivo * np.clip((t - .2) / .4, 0, 1))[:, None]
    pista += voz[:, None]; f = int(.5 * SR); pista[-f:] *= np.linspace(1, 0, f)[:, None] ** .5; pista = S.volumen_final(pista); S.guarda_wav(salida, pista); print(f'sonido: {S.mide_volumen(pista):.1f} LUFS, pico {20 * np.log10(np.abs(pista).max()):.1f} dB'); return pista
