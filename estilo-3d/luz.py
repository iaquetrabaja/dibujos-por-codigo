"""Luz de tarde sobre una escena de dibujo: la misma escena sin y con sombras de hojas, tercer tono y fondo desenfocado.

  python luz.py --hoja            hoja-luz.jpg: arriba sin la luz, abajo con ella
  python luz.py                   luz.mp4, 5 segundos, sin tarjeta grafica
  python luz.py --sin             el mismo video sin la luz
Opciones: --ancho 1920   --gpu   --salida video.mp4
"""
import argparse, base64, functools, http.server, os, subprocess, threading, time
import cv2, numpy as np
from playwright.sync_api import sync_playwright
try: import imageio_ffmpeg; FF = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError: FF = 'ffmpeg'
AQUI = os.path.dirname(os.path.abspath(__file__))
a = argparse.ArgumentParser(); a.add_argument('--hoja', action='store_true'); a.add_argument('--sin', action='store_true'); a.add_argument('--gpu', action='store_true'); a.add_argument('--ancho', type=int, default=1920); a.add_argument('--salida', default='luz.mp4'); o = a.parse_args()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *x): pass
H.extensions_map = {**H.extensions_map, '.js': 'text/javascript'}
web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=AQUI)); threading.Thread(target=web.serve_forever, daemon=True).start(); t0 = time.time()
with sync_playwright() as p:
    orden = ['--ignore-gpu-blocklist', '--use-angle=d3d11' if os.name == 'nt' else '--use-angle=gl', '--headless=new'] if o.gpu else ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
    n = p.chromium.launch(args=orden, **({'channel': 'chromium'} if o.gpu else {})); g = n.new_page(); g.on('console', lambda m: print('JS', m.text[:600]) if m.type == 'error' else None); g.on('pageerror', lambda e: print('ERROR', str(e)[:600]))
    g.goto(f'http://127.0.0.1:{web.server_port}/luz.html'); g.wait_for_function('window.listo', timeout=60000)
    def foto(t, w, luz):     # se dibuja al doble y se reduce: bordes limpios
        w -= w % 2; h = w * 9 // 16 // 2 * 2; d = g.evaluate('v=>foto(...v)', [t, w * 2, h * 2, luz]); return cv2.resize(cv2.imdecode(np.frombuffer(base64.b64decode(d.split(',')[1]), np.uint8), 1), (w, h), interpolation=cv2.INTER_AREA)
    if o.hoja:
        cv2.imwrite('hoja-luz.jpg', np.vstack([np.hstack([foto(t, 640, l) for t in (.6, 2.3, 4.4)]) for l in (0, 1)]), [1, 93]); print('hoja-luz.jpg', f'{time.time() - t0:.0f} s')
    else:
        f = foto(0, o.ancho, 1); v = subprocess.Popen([FF, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{f.shape[1]}x{f.shape[0]}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', o.salida], stdin=subprocess.PIPE)
        for i in range(round(g.evaluate('dura') * 24)): v.stdin.write(foto(i / 24, o.ancho, 0 if o.sin else 1).tobytes())
        v.stdin.close(); v.wait(); print(o.salida, f'{time.time() - t0:.0f} s')
    n.close()
