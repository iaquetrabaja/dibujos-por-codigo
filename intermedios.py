"""OPCIONAL. Crea con RIFE los dibujos que van entre dos posturas.

  python intermedios.py prepara                               descarga RIFE de su página (una vez)
  python intermedios.py crea PERSONAJE.json POSE_A POSE_B     crea 3 dibujos entre las dos posturas
  python intermedios.py apunta PERSONAJE.json POSE_A POSE_B   si te gustan, los apunta en el personaje

Hace falta PyTorch (https://pytorch.org). Con tarjeta gráfica va más rápido, pero no es obligatoria.
El vídeo de ejemplo NO necesita nada de esto: sus intermedios ya están guardados.

RIFE es de hzwer, con licencia MIT: https://github.com/hzwer/Practical-RIFE
"""
import argparse
import io
import json
import os
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import cv2
import numpy as np

from munecos.dibujos import recorta
from munecos.util import guarda_imagen, lee_imagen, lee_json

# Versión fijada, para que un cambio en su página no rompa esto.
CODIGO = "https://codeload.github.com/hzwer/Practical-RIFE/zip/0ad9b77d61b63121219e605f0c00649ad05aeab0"
MODELO = "https://drive.google.com/uc?export=download&id=1ZKjcbmt1hypiFprJPIKW0Tt0lr_2i7bg"    # v4.25
FONDO = (255, 0, 255)


def carpeta_rife():
    """Donde está RIFE. Si ya lo tienes, pon su carpeta en la variable de entorno RIFE."""
    return Path(os.environ.get("RIFE", "externos/Practical-RIFE"))


def _descarga(direccion):
    with urllib.request.urlopen(direccion, timeout=120) as respuesta:
        return zipfile.ZipFile(io.BytesIO(respuesta.read()))


def prepara():
    destino = carpeta_rife()
    if (destino / "train_log" / "flownet.pkl").exists():
        print(f"RIFE ya está en {destino}")
        return
    print("Descargo RIFE de la página de su autor...", flush=True)
    for direccion, sitio in ((CODIGO, destino), (MODELO, destino / "train_log")):
        paquete = _descarga(direccion)
        for nombre in paquete.namelist():
            partes = Path(nombre).parts[1:]                  # quita la carpeta de fuera
            if nombre.endswith("/") or not partes or ".." in partes or "__MACOSX" in nombre:
                continue
            archivo = sitio.joinpath(*partes)
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_bytes(paquete.read(nombre))
    if not (destino / "train_log" / "flownet.pkl").exists():
        raise SystemExit("El modelo no ha llegado bien. Descárgalo a mano desde la página de RIFE y ponlo en train_log")
    print(f"Listo, en {destino}. Su licencia está en {destino / 'LICENSE'}")


def _sobre_fondo(ruta):
    dibujo = lee_imagen(ruta, con_alfa=True).astype(np.float32)
    alfa = dibujo[..., 3:] / 255
    return (dibujo[..., :3] * alfa + np.float32(FONDO) * (1 - alfa)).astype(np.uint8)


def _nombres(pose_a, pose_b, cuantos):
    return [f"{pose_a}_{pose_b}_{i + 1}" for i in range(cuantos)]


def crea(archivo, pose_a, pose_b, cuantos):
    rife = carpeta_rife().resolve()
    if not (rife / "train_log" / "flownet.pkl").exists():
        raise SystemExit("Falta RIFE. Primero: python intermedios.py prepara")
    try:
        import torch
    except ImportError:
        raise SystemExit("Falta PyTorch. Instálalo desde https://pytorch.org")
    datos = lee_json(archivo)
    for pose in (pose_a, pose_b):
        if pose not in datos["poses"]:
            raise SystemExit(f"No existe la pose '{pose}'. Hay: {', '.join(datos['poses'])}")
    rutas = [archivo.parent / datos["poses"][pose]["imagen"] for pose in (pose_a, pose_b)]
    dibujos = [_sobre_fondo(ruta) for ruta in rutas]
    if dibujos[0].shape != dibujos[1].shape:
        raise SystemExit("Los dos dibujos tienen que medir lo mismo")

    sys.path.insert(0, str(rife))
    from train_log.RIFE_HDv3 import Model
    aparato = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_grad_enabled(False)
    modelo = Model()
    modelo.load_model(str(rife / "train_log"), -1)
    modelo.eval()
    modelo.device()

    alto, ancho = dibujos[0].shape[:2]
    hueco = (0, -ancho % 128, 0, -alto % 128)                # RIFE trabaja en bloques
    entradas = [torch.nn.functional.pad(torch.from_numpy(d.transpose(2, 0, 1).copy()).float()[None].to(aparato) / 255, hueco)
                for d in dibujos]
    lamina = [dibujos[0]]
    for i, nombre in enumerate(_nombres(pose_a, pose_b, cuantos)):
        cuando = (i + 1) / (cuantos + 1)
        salida = modelo.inference(entradas[0], entradas[1], cuando)[0]
        imagen = (salida.clamp(0, 1) * 255).round().byte().cpu().numpy().transpose(1, 2, 0)[:alto, :ancho]
        entero = Path("salida") / f"{nombre}.png"
        guarda_imagen(entero, imagen)
        recorta(entero, rutas[0].parent / f"{nombre}.png")
        lamina.append(imagen)
    lamina.append(dibujos[1])
    guarda_imagen(Path("salida") / f"revisa_{pose_a}_{pose_b}.png",
                  np.hstack([cv2.resize(d, (ancho // 2, alto // 2), interpolation=cv2.INTER_AREA) for d in lamina]))
    print(f"""
Míralos a tamaño grande en salida/revisa_{pose_a}_{pose_b}.png antes de usarlos.
Tíralos si ves líneas dobles, manos borrosas o un brazo de más: ahí hace falta un dibujo de verdad.
Si están bien:  python intermedios.py apunta {archivo} {pose_a} {pose_b}""")


def apunta(archivo, pose_a, pose_b, cuantos):
    datos = lee_json(archivo)
    nombres = _nombres(pose_a, pose_b, cuantos)
    carpeta = Path(datos["poses"][pose_a]["imagen"]).parent
    for i, nombre in enumerate(nombres):
        if not (archivo.parent / carpeta / f"{nombre}.png").exists():
            raise SystemExit(f"Falta {nombre}.png. Primero usa la orden crea")
        # "entre": las medidas de la cara se calculan solas a partir de las dos posturas.
        datos["poses"][nombre] = {"imagen": (carpeta / f"{nombre}.png").as_posix(),
                                  "entre": [pose_a, pose_b, round((i + 1) / (cuantos + 1), 3)]}
    datos.setdefault("intermedios", {})[f"{pose_a}>{pose_b}"] = nombres
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    texto = re.sub(r"\[\s+([-\d.,\s]+?)\s+\]", lambda m: "[" + " ".join(m[1].split()) + "]", texto)
    archivo.write_text(texto + "\n", encoding="utf-8")
    print(f"Apuntados en {archivo}: {', '.join(nombres)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ordenes = p.add_subparsers(dest="orden", required=True)
    ordenes.add_parser("prepara")
    for nombre in ("crea", "apunta"):
        q = ordenes.add_parser(nombre)
        q.add_argument("personaje", type=Path)
        q.add_argument("pose_a")
        q.add_argument("pose_b")
        q.add_argument("--cuantos", type=int, default=3)
    a = p.parse_args()
    if a.orden == "prepara":
        prepara()
    else:
        (crea if a.orden == "crea" else apunta)(a.personaje, a.pose_a, a.pose_b, a.cuantos)


if __name__ == "__main__":
    main()
