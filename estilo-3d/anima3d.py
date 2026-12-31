"""Dibujos animados en 3D por codigo.

  python anima3d.py escena.json                      hace el video (sin tarjeta grafica)
  python anima3d.py escena.json --gpu                lo mismo con tarjeta grafica
  python anima3d.py escena.json --hoja 12            una hoja con 12 fotogramas, para mirar antes
  python anima3d.py escena.json --tira 3.2-5.0 --cada 3   una tira de ese trozo
Opciones: --ancho 1920   --procesos 1   --pelo 1   --salida video.mp4   --mudo   --estela 5 (difumina lo que se mueve; tarda 5 veces mas)
"""
import argparse, base64, functools, glob, hashlib, http.server, json, math, os, subprocess, sys, threading, time
from multiprocessing import Process
import cv2, numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))                # aqui al lado esta la carpeta munecos
try: import imageio_ffmpeg
except ImportError:                                      # sin ese paquete vale el ffmpeg que ya tengas instalado
    import types; m = types.ModuleType('imageio_ffmpeg'); m.get_ffmpeg_exe = lambda: 'ffmpeg'; sys.modules['imageio_ffmpeg'] = imageio_ffmpeg = m
from munecos.labios import bocas as mueve_labios
from munecos.sonido import SR, lee_voz

SIN_VENTANA = 0x08000000 if os.name == 'nt' else 0


def lee(ruta):
    """El guion, las voces y la boca de cada fotograma."""
    datos = json.load(open(ruta, encoding='utf8')); carpeta = os.path.dirname(os.path.abspath(ruta)); voces = {}; bocas = {}
    casa = os.path.join(carpeta, datos.get('voces', 'voces'))
    for p in datos['planos']:
        if p.get('voz'):
            y = lee_voz(os.path.join(casa, p['voz'] + '.wav')); voces[p['voz']] = y
            bocas[p['id']] = [[b, round(f, 3)] for b, f in mueve_labios(p['texto'], y, SR, datos.get('fps', 24))]
    return datos, voces, bocas


class Plato:
    """El navegador con la escena montada."""
    def __init__(self, datos, voces, bocas, ancho, gpu, pelo, estela=1):
        self.estela = estela
        from playwright.sync_api import sync_playwright
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        H.extensions_map = {**H.extensions_map, '.js': 'text/javascript'}
        self.web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=AQUI)); threading.Thread(target=self.web.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        orden = ['--ignore-gpu-blocklist', '--use-angle=d3d11' if os.name == 'nt' else '--use-angle=gl'] if gpu else ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
        self.nav = self.pw.chromium.launch(args=orden + (['--headless=new'] if gpu else []), **({'channel': 'chromium'} if gpu else {})); g = self.pag = self.nav.new_page(viewport=dict(width=ancho, height=ancho * 9 // 16)); g.set_default_timeout(600000)
        g.on('console', lambda m: print('JS', m.text[:600], flush=True) if m.type == 'error' else None); g.on('pageerror', lambda e: print('ERROR', str(e)[:900], flush=True))
        g.goto(f'http://127.0.0.1:{self.web.server_port}/escena.html?w={ancho}'); g.wait_for_function('window.listo', timeout=20000)
        duras = {k: len(v) / SR for k, v in voces.items()}
        self.dura, self.fps = g.evaluate('a=>monta(...a)', [datos, bocas, duras, dict(pelos=pelo)])
        self.motor = g.evaluate("(()=>{const g=E.r.getContext(),x=g.getExtension('WEBGL_debug_renderer_info');return x?g.getParameter(x.UNMASKED_RENDERER_WEBGL):'?'})()")
    def jpg(self, n, q=.95): return base64.b64decode(self.pag.evaluate('a=>saca(...a)', [n, q, self.estela]).split(',')[1])
    def cierra(self): self.nav.close(); self.pw.stop(); self.web.shutdown()


def trozo(ruta, ancho, gpu, pelo, L, carpeta, estela=1):
    """Cada proceso hace sus fotogramas y los guarda sueltos: si se corta, sigue por donde iba."""
    L = [n for n in L if not os.path.exists(f'{carpeta}/{n:05d}.jpg')]
    if not L: return
    p = Plato(*lee(ruta), ancho, gpu, pelo, estela); t = time.time()
    for i, n in enumerate(L):
        d = p.jpg(n); tmp = f'{carpeta}/{n:05d}.tmp'; open(tmp, 'wb').write(d); os.replace(tmp, f'{carpeta}/{n:05d}.jpg')
        if i % 24 == 23: print(f'{time.strftime("%H:%M:%S")}  {i + 1}/{len(L)}  {(time.time() - t) / (i + 1):.2f} s por fotograma', flush=True)
    p.cierra()


def estrena(carpeta, o):
    """Si ha cambiado el guion, un muneco, una voz o el motor, los fotogramas de antes ya no valen."""
    h = hashlib.sha1(f'{o.ancho} {o.pelo} {o.estela} {o.gpu}'.encode()); casa = os.path.dirname(os.path.abspath(o.escena))
    for f in sorted([o.escena, AQUI + '/escena.html'] + glob.glob(AQUI + '/motor/*.js') + glob.glob(AQUI + '/personajes/*.js') + glob.glob(casa + '/voces/*.wav')): h.update(open(f, 'rb').read())
    marca = carpeta + '/version.txt'
    if not os.path.exists(marca) or open(marca).read() != h.hexdigest():
        for f in glob.glob(glob.escape(carpeta) + '/[0-9]*.jpg'): os.remove(f)
        open(marca, 'w').write(h.hexdigest())


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('escena'); a.add_argument('--gpu', action='store_true'); a.add_argument('--ancho', type=int, default=1920); a.add_argument('--procesos', type=int, default=1); a.add_argument('--pelo', type=float, default=1); a.add_argument('--hoja', type=int); a.add_argument('--tira'); a.add_argument('--cada', type=int, default=3); a.add_argument('--salida', default='video.mp4'); a.add_argument('--mudo', action='store_true'); a.add_argument('--mide', type=int); a.add_argument('--estela', type=int, default=1); o = a.parse_args()
    todo = lee(o.escena)
    if o.hoja or o.tira or o.mide:
        w = 640 if o.ancho == 1920 and not o.mide else o.ancho; t0 = time.time(); p = Plato(*todo, w, o.gpu, o.pelo, o.estela); N = round(p.dura * p.fps); print(p.motor, f'{p.dura:.2f} s, montar {time.time() - t0:.1f} s', [f"{q['id']} {q['de']:.2f}" for q in p.pag.evaluate('planos')], flush=True)
        if o.mide:
            p.jpg(0); L = [round((i + .5) * N / o.mide) for i in range(o.mide)]; t0 = time.time(); [p.jpg(n) for n in L]; s = (time.time() - t0) / len(L); print(f'{s:.2f} s por fotograma, {s * p.fps:.0f} s por segundo de video, {s * N / 60:.1f} min el video entero ({N} fotogramas)'); return p.cierra()
        L = [round((i + .5) * N / o.hoja) for i in range(o.hoja)] if o.hoja else list(range(round(float(o.tira.split('-')[0]) * p.fps), min(N, round(float(o.tira.split('-')[1]) * p.fps)), o.cada)); F = []
        for n in L: f = cv2.imdecode(np.frombuffer(p.jpg(n), 'u1'), 1); cv2.putText(f, f'{n / p.fps:.2f}', (6, 18), 0, .5, (0, 0, 0), 3); cv2.putText(f, f'{n / p.fps:.2f}', (6, 18), 0, .5, (255, 255, 255), 1); F.append(f)
        co = 3 if w >= 600 else 4; F += [F[0] * 0] * (-len(F) % co); cv2.imwrite(o.salida if o.salida.endswith('.jpg') else 'hoja.jpg', np.vstack([np.hstack(F[i:i + co]) for i in range(0, len(F), co)]), [1, 90]); return p.cierra()
    p = Plato(*todo, 320, False, .02); N, fps = round(p.dura * p.fps), p.fps; son = p.pag.evaluate('sonidos'); p.cierra(); carpeta = os.path.splitext(o.salida)[0] + '_fotogramas'; os.makedirs(carpeta, exist_ok=True); estrena(carpeta, o); t0 = time.time()
    L = [Process(target=trozo, args=(o.escena, o.ancho, o.gpu, o.pelo, list(range(i, N, o.procesos)), carpeta, o.estela)) for i in range(o.procesos)]; [x.start() for x in L]; [x.join() for x in L]
    if len([f for f in os.listdir(carpeta) if f.endswith('.jpg')]) < N: raise SystemExit('Faltan fotogramas: vuelve a lanzarlo y sigue por donde iba')
    print(f'fotogramas en {time.time() - t0:.0f} s'); orden = [imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-y', '-framerate', str(fps), '-i', f'{carpeta}/%05d.jpg']
    if not o.mudo:
        from sonido3d import mezcla; mezcla(todo[0], todo[1], son, N / fps, os.path.dirname(os.path.abspath(o.escena)), carpeta + '/sonido.wav'); orden += ['-i', carpeta + '/sonido.wav', '-c:a', 'aac', '-b:a', '256k']
    subprocess.run(orden + ['-vf', 'scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-t', str(N / fps), o.salida], check=True, creationflags=SIN_VENTANA); print('listo', o.salida)


if __name__ == '__main__': main()
