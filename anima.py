"""Dibujos animados 2D por código.

  python anima.py video                     hace el vídeo de ejemplo
  python anima.py video mi/escena.json      hace el tuyo
  python anima.py comprueba [escena.json]   revisa el guion y enseña los tiempos, sin dibujar
  python anima.py hoja [escena.json]        una lámina con fotogramas de todos los planos
  python anima.py foto SEGUNDO [escena]     un solo fotograma
  python anima.py recorta DIBUJO SALIDA     quita el fondo liso a un dibujo
  python anima.py rejilla DIBUJO SALIDA     pone coordenadas encima, para medir la cara
  python anima.py voces [escena.json]       crea las voces que falten con Piper (gratis)
"""
import argparse
import multiprocessing
import os
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from munecos import estilos
from munecos.camara3d import Escena3D
from munecos.dibujos import recorta, rejilla
from munecos.escena import Escena
from munecos.sonido import guarda_wav, mezcla_todo, volumen_final
from munecos.util import SIN_VENTANA, ffmpeg, guarda_imagen

EJEMPLO = Path(__file__).resolve().parent / "ejemplos" / "yeti" / "escena.json"
SALIDA = Path("salida")


@lru_cache(1)
def abre(archivo, modo, prepara=False):
    """modo "3d": perspectiva de verdad. "plana": las capas se desplazan. Si no, el nombre de un estilo."""
    if modo in estilos.NOMBRES:
        return estilos.abre(archivo, modo, prepara=prepara)
    return (Escena3D if modo == "3d" else Escena)(archivo)


def _graba_trozo(encargo):
    """Dibuja unos cuantos fotogramas seguidos. Cada proceso hace los suyos."""
    archivo, modo, desde, hasta, destino, ancho_final = encargo
    cv2.setNumThreads(1)
    escena = abre(archivo, modo)
    ancho, alto = getattr(escena, "salida", escena.tamano)   # el estilo pixel dibuja en pequeño y entrega en grande
    reduce = ["-vf", f"scale={ancho_final}:-2"] if ancho_final else []
    proceso = ffmpeg("-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ancho}x{alto}", "-r", escena.fps, "-i", "-", *reduce,
                     "-c:v", "libx264", "-preset", "medium", "-crf", 16, "-pix_fmt", "yuv420p", "-f", "mp4", f"{destino}.parte",
                     stdin=subprocess.PIPE)
    for fotograma in range(desde, hasta):
        proceso.stdin.write(escena.cuadro(fotograma / escena.fps + 1e-4).tobytes())
    proceso.stdin.close()
    if proceso.wait():
        raise RuntimeError(f"ffmpeg ha fallado al guardar {destino}")
    os.replace(f"{destino}.parte", destino)                  # con su nombre definitivo, solo si está entero
    return hasta - desde


def haz_video(archivo, destino, procesos, ancho, modo, sigue=False):
    inicio = time.time()
    escena = abre(archivo, modo, prepara=True)
    _avisa(escena)
    total = round(escena.duracion * escena.fps)
    destino.parent.mkdir(parents=True, exist_ok=True)
    trabajo = destino.parent / "trozos"
    trabajo.mkdir(exist_ok=True)
    trozo = 48                                               # dos segundos por encargo
    encargos = [(archivo, modo, i, min(i + trozo, total), trabajo / f"{i:06d}.mp4", ancho) for i in range(0, total, trozo)]
    print(f"{total} fotogramas, {escena.duracion:.1f} s de vídeo, {procesos} proceso(s)", flush=True)
    if not sigue:
        for viejo in trabajo.iterdir():
            viejo.unlink()
    faltan = [e for e in encargos if not e[4].exists()]
    hechos = total - sum(e[3] - e[2] for e in faltan)
    with multiprocessing.Pool(procesos) as grupo:
        for n in grupo.imap_unordered(_graba_trozo, faltan):
            hechos += n
            print(f"\r  dibujando {hechos * 100 // total} %", end="", flush=True)
    print("\n  mezclando el sonido", flush=True)
    guarda_wav(trabajo / "sonido.wav", volumen_final(estilos.sonido(escena) if modo in estilos.NOMBRES else mezcla_todo(escena)))
    (trabajo / "lista.txt").write_text("".join(f"file '{e[4].name}'\n" for e in encargos), encoding="utf-8")
    union = ffmpeg("-f", "concat", "-safe", 0, "-i", trabajo / "lista.txt", "-i", trabajo / "sonido.wav",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                   "-shortest", "-movflags", "+faststart", destino)
    if union.wait():
        raise SystemExit("ffmpeg no ha podido unir el vídeo")
    for resto in trabajo.iterdir():
        resto.unlink()
    trabajo.rmdir()
    print(f"Listo en {time.time() - inicio:.0f} s: {destino}")


def haz_hoja(archivo, destino, por_plano, modo, columnas=6):
    escena = abre(archivo, modo, prepara=True)
    _avisa(escena)
    fotos = []
    for i, plano in enumerate(escena.planos):
        for k in range(por_plano):
            t = plano["inicio"] + (plano["fin"] - plano["inicio"]) * (k + 0.5) / por_plano
            foto = cv2.resize(escena.cuadro(t), (480, 270), interpolation=cv2.INTER_AREA)
            cv2.putText(foto, f"{i + 1} {plano.get('id', '')} {t:.2f}", (8, 20), 0, 0.55, (0, 0, 220), 2, cv2.LINE_AA)
            fotos.append(foto)
    while len(fotos) % columnas:
        fotos.append(np.full((270, 480, 3), 255, np.uint8))
    guarda_imagen(destino, np.vstack([np.hstack(fotos[i:i + columnas]) for i in range(0, len(fotos), columnas)]))
    print(f"Lámina guardada en {destino}")


def comprueba(archivo):
    escena = Escena(archivo)
    for i, plano in enumerate(escena.planos):
        quien = f"{plano['habla']}: {plano['texto']}" if "habla" in plano else ""
        print(f"{i + 1:3} {plano['inicio']:6.2f}-{plano['fin']:6.2f}  {plano.get('id', ''):14} {quien}")
    print(f"Dura {escena.duracion:.1f} s")
    _avisa(escena)


def haz_voces(archivo, repite):
    """Lee las frases del guion y crea un WAV por cada una con Piper."""
    from munecos.util import lee_json
    archivo = Path(archivo)
    datos = lee_json(archivo)
    modelos = Path("modelos-voz")
    modelos.mkdir(exist_ok=True)
    for plano in datos["planos"]:
        if "habla" not in plano or "voz" not in plano:
            continue
        destino = archivo.parent / "voces" / f"{plano['voz']}.wav"
        if destino.exists() and not repite:
            continue
        voz = datos["personajes"][plano["habla"]]["voz_piper"]
        if not (modelos / f"{voz['modelo']}.onnx").exists():
            _python("-m", "piper.download_voices", "--download-dir", str(modelos), voz["modelo"])
        destino.parent.mkdir(exist_ok=True)
        _python("-m", "piper", "-m", voz["modelo"], "--data-dir", str(modelos), "-s", str(voz.get("hablante", 0)),
                "--length-scale", str(voz.get("lentitud", 1.0)), "-f", str(destino), "--", plano["texto"])
        print(f"{destino.name}: {plano['texto']}")


def _python(*argumentos):
    if subprocess.run([sys.executable, *argumentos], creationflags=SIN_VENTANA).returncode:
        raise SystemExit("Piper ha fallado. ¿Lo has instalado? pip install piper-tts")


def _avisa(escena):
    for aviso in escena.avisos:
        print("AVISO:", aviso)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ordenes = p.add_subparsers(dest="orden", required=True)
    v = ordenes.add_parser("video")
    v.add_argument("escena", nargs="?", type=Path, default=EJEMPLO)
    v.add_argument("-o", "--salida", type=Path, default=SALIDA / "video.mp4")
    v.add_argument("--procesos", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)),
                   help="cuántos fotogramas a la vez; cada proceso usa memoria")
    v.add_argument("--sigue", action="store_true", help="si se cortó a medias, aprovecha lo que ya estaba dibujado")
    v.add_argument("--ancho", type=int, help="para un borrador que ocupe poco: 960, por ejemplo")
    h = ordenes.add_parser("hoja")
    h.add_argument("escena", nargs="?", type=Path, default=EJEMPLO)
    h.add_argument("-o", "--salida", type=Path, default=SALIDA / "hoja.jpg")
    h.add_argument("--por-plano", type=int, default=6)
    f = ordenes.add_parser("foto")
    f.add_argument("segundo", type=float)
    f.add_argument("escena", nargs="?", type=Path, default=EJEMPLO)
    f.add_argument("-o", "--salida", type=Path, default=SALIDA / "foto.png")
    for orden in (v, h, f):
        orden.add_argument("--camara", choices=("3d", "plana"), default="3d", help="con perspectiva o solo desplazando capas")
        orden.add_argument("--estilo", choices=estilos.NOMBRES, help="el mismo guion con otro aspecto; usa la cámara plana")
    c = ordenes.add_parser("comprueba")
    c.add_argument("escena", nargs="?", type=Path, default=EJEMPLO)
    z = ordenes.add_parser("voces")
    z.add_argument("escena", nargs="?", type=Path, default=EJEMPLO)
    z.add_argument("--repite", action="store_true", help="vuelve a crear también las que ya existen")
    for nombre in ("recorta", "rejilla"):
        q = ordenes.add_parser(nombre)
        q.add_argument("dibujo", type=Path)
        q.add_argument("salida", type=Path)
    a = p.parse_args()

    if a.orden == "video":
        haz_video(a.escena, a.salida, a.procesos, a.ancho, a.estilo or a.camara, a.sigue)
    elif a.orden == "hoja":
        haz_hoja(a.escena, a.salida, a.por_plano, a.estilo or a.camara)
    elif a.orden == "foto":
        guarda_imagen(a.salida, abre(a.escena, a.estilo or a.camara).cuadro(a.segundo))
        print(f"Fotograma guardado en {a.salida}")
    elif a.orden == "comprueba":
        comprueba(a.escena)
    elif a.orden == "voces":
        haz_voces(a.escena, a.repite)
    elif a.orden == "recorta":
        recorta(a.dibujo, a.salida)
    else:
        rejilla(a.dibujo, a.salida)


if __name__ == "__main__":
    main()
