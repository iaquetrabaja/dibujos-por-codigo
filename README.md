# Dibujos animados por código

Haz una escena de dibujos animados en tu ordenador con Python. Cada personaje es un dibujo suelto; el código le pone ojos y boca, le hace hablar, mirar, andar y cambiar de postura. El guion es un archivo de texto.

No usa ningún modelo de generación de vídeo, ni tarjeta gráfica, ni claves.

## Los ejemplos

Pulsa en cualquiera para ver el vídeo con sonido. Debajo tienes la orden que lo hace en tu PC, una vez [instalado](#pruébalo).

### 1. El minuto del yeti

[![La foto del yeti](ejemplos/yeti/muestra.gif)](muestras/yeti.mp4)

[Ver con sonido](muestras/yeti.mp4) · [El guion](ejemplos/yeti/escena.json)

```
python anima.py video ejemplos/yeti/escena.json
```

### 2. La misma escena en seis estilos

<table>
<tr>
<td align="center"><a href="muestras/papel.mp4"><img src="muestras/papel.gif" width="260" alt="Papel"></a><br><b>Papel</b><br><a href="muestras/papel.mp4">Ver con sonido</a></td>
<td align="center"><a href="muestras/tebeo.mp4"><img src="muestras/tebeo.gif" width="260" alt="Tebeo"></a><br><b>Tebeo</b><br><a href="muestras/tebeo.mp4">Ver con sonido</a></td>
<td align="center"><a href="muestras/sombras.mp4"><img src="muestras/sombras.gif" width="260" alt="Sombras chinas"></a><br><b>Sombras chinas</b><br><a href="muestras/sombras.mp4">Ver con sonido</a></td>
</tr>
<tr>
<td align="center"><a href="muestras/pixel.mp4"><img src="muestras/pixel.gif" width="260" alt="Videojuego antiguo"></a><br><b>Videojuego antiguo</b><br><a href="muestras/pixel.mp4">Ver con sonido</a></td>
<td align="center"><a href="muestras/acuarela.mp4"><img src="muestras/acuarela.gif" width="260" alt="Acuarela"></a><br><b>Acuarela</b><br><a href="muestras/acuarela.mp4">Ver con sonido</a></td>
<td align="center"><a href="muestras/bordado.mp4"><img src="muestras/bordado.gif" width="260" alt="Bordado"></a><br><b>Bordado</b><br><a href="muestras/bordado.mp4">Ver con sonido</a></td>
</tr>
</table>

Cambia la última palabra por `papel`, `tebeo`, `sombras`, `pixel`, `acuarela` o `bordado`. Usan [un guion corto](ejemplos/yeti/corta.json), de 8 segundos:

```
python anima.py video ejemplos/yeti/corta.json --estilo papel
```

### 3. En 3D

[![La escena en 3D](muestras/3d.gif)](muestras/3d.mp4)

[Ver con sonido](muestras/3d.mp4) · [El guion](estilo-3d/escena.json) · [Cómo se usa](estilo-3d/README.md)

```
pip install playwright
playwright install chromium
cd estilo-3d
python anima3d.py escena.json
```

### 4. Tu primer personaje en 3D

[![Copo en cuatro pasos](docs/imagenes/3d-pasos.jpg)](docs/8-3D-DESDE-CERO.md)

[Paso a paso](docs/8-3D-DESDE-CERO.md) · [El personaje, comentado](estilo-3d/personajes/copo.js) · [El guion](estilo-3d/primera.json)

Con lo instalado en el ejemplo anterior y desde la misma carpeta, `estilo-3d`:

```
python anima3d.py primera.json --hoja 12
```

### 5. Luz de tarde

[![La misma escena sin y con la luz](docs/imagenes/luz-antes-despues.jpg)](docs/9-LUZ-DE-TARDE.md)

[Cómo se hace](docs/9-LUZ-DE-TARDE.md) · [El código](estilo-3d/motor/luz.js). Desde `estilo-3d`:

```
python luz.py --hoja
```

### 6. Los movimientos de cámara

[![Doce movimientos de cámara](docs/imagenes/camara.jpg)](docs/6-CAMARA.md)

[Para qué sirve cada uno](docs/6-CAMARA.md) · [El guion](ejemplos/yeti/camara.json)

```
python anima.py hoja ejemplos/yeti/camara.json --por-plano 3
```

### 7. Una pelea de anime, todo curvas

[![El panadero contra el monstruo de cajas](muestras/panadero.gif)](muestras/panadero.mp4)

[Ver el vídeo](muestras/panadero.mp4) · [Cómo se hace y cómo se cambia](ejemplos/panadero/README.md)

Aquí no hay dibujos de ninguna IA de imagen: cada línea, el fuego y el humo los pinta el código. Va en vertical y sin sonido.

```
cd ejemplos/panadero
pip install -r requirements.txt
python pelea.py video
```

Las voces de los vídeos de `muestras/` son de pago. Al hacerlos tú suenan las gratuitas, que vienen incluidas, así que cambian la voz y algún tiempo.

## Pruébalo

Necesitas [Python](https://www.python.org/downloads/) 3.10 o más nuevo y unos 2 GB de memoria libre. Ffmpeg se instala solo.

Descarga el repositorio (botón verde **Code**, **Download ZIP**), descomprímelo y abre una terminal dentro de la carpeta.

**Windows**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python anima.py video
```

**Mac y Linux**

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python anima.py video
```

El vídeo queda en `salida/video.mp4`. El ejemplo dura un minuto y tarda bastante más en hacerse. Para probar rápido, empieza por el guion corto: `python anima.py video ejemplos/yeti/corta.json`. Si vas justo de memoria, añade `--procesos 1`.

## Qué hay dentro

```
anima.py                 las órdenes
intermedios.py           opcional: dibujos entre dos posturas, con RIFE
medidor.py               opcional: comprueba que se mueve bien
munecos/                 el motor
  personaje.py             coloca y deforma el dibujo
  cara.py                  ojos, párpados, cejas y boca
  labios.py                qué boca toca en cada momento
  piernas.py               andar sin resbalar
  camara.py                encuadres y movimientos
  camara3d.py              perspectiva de verdad, sin gráfica
  luz.py                   sombras y contraluz
  estilos/                 seis aspectos distintos para la misma escena
  remate.py                visor de cámara y portada de revista
  sonido.py                efectos, música y mezcla
  escena.py                lee el guion y dibuja cada instante
muestras/                los vídeos de arriba
ejemplos/yeti/
  escena.json              el guion: planos, frases y acciones
  corta.json               8 segundos, para probar rápido
  camara.json              un plano por cada movimiento de cámara
  personajes/*.json        las medidas de cada muñeco
  dibujos/*.png            los dibujos
  voces/*.wav              las frases
ejemplos/panadero/       aparte: la pelea de anime, dibujada entera con curvas
estilo-3d/               aparte: los mismos personajes en 3D, también por código
```

## Haz la tuya

1. [Tu personaje y tu decorado](docs/1-PERSONAJE.md): qué dibujos hacen falta y cómo pedírselos a una IA de imagen.
2. [Tu guion](docs/2-GUION.md): todo lo que puedes escribir en `escena.json`.
3. [Las voces](docs/3-VOCES.md): grabarte tú, una opción gratuita y las de pago.
4. [Que una IA te escriba la escena](docs/4-PIDESELO-A-UNA-IA.md): el texto que hay que pegarle.
5. [Fallos típicos y su arreglo](docs/5-FALLOS.md).
6. [La cámara](docs/6-CAMARA.md): cada movimiento, con su palabra.
7. [Los estilos](docs/7-ESTILOS.md): el mismo guion en papel, tebeo, sombras, videojuego, acuarela o bordado.
8. [Un personaje en 3D, desde cero](docs/8-3D-DESDE-CERO.md): con bolas y tubos, sin saber modelar.
9. [La escena del yeti en 3D](estilo-3d/README.md): cámara que da vueltas y vuela. Va aparte y tarda bastante más.
10. [Luz de tarde](docs/9-LUZ-DE-TARDE.md): sombras de hojas y fondo desenfocado sobre cualquier escena en 3D.

La forma más rápida de empezar es copiar `ejemplos/yeti` con otro nombre y cambiar las frases.

```
python anima.py comprueba mi-escena/escena.json    revisa el guion y enseña los tiempos
python anima.py hoja mi-escena/escena.json         una lámina con fotogramas de cada plano
python anima.py foto 12.5 mi-escena/escena.json    un solo fotograma
python anima.py video mi-escena/escena.json        el vídeo
```

Mira siempre la hoja antes de hacer el vídeo.

## Qué es gratis y qué no

- **El motor es gratis** y funciona en tu PC.
- **Los dibujos del ejemplo** los hizo un modelo de imagen en local. No se paga por dibujo, pero ese modelo sí necesita una tarjeta gráfica. También valen dibujos hechos a mano o con cualquier otro programa.
- **El código se escribió con ayuda de una IA de pago.** Para usarlo no te hace falta.
- **Las voces** tienen opción gratuita. Las de pago suenan mejor.

## Límites

- Cada postura distinta es un dibujo nuevo. El código no se inventa manos ni gira a un personaje de frente a perfil.
- Las piernas que andan son sencillas y se ven de lado. Los personajes con pelo o falda hasta el suelo no las necesitan.
- La boca sigue el texto y el volumen de la voz. Queda bien en dibujos; no es una captura facial.
- El vídeo sale en 1920x1080.
- La nieve y las huellas están pensadas para este ejemplo. Con `"nieve": 0` deja de nevar.

## En qué nos hemos apoyado

| Proyecto | Autor | Licencia | Para qué |
|---|---|---|---|
| [Practical-RIFE](https://github.com/hzwer/Practical-RIFE) | hzwer | MIT | Dibujos entre dos posturas. Opcional, `intermedios.py` lo descarga |
| [claude-2D-animation](https://github.com/sanskarprajapati/claude-2D-animation) | sanskarprajapati | MIT | Consejos de actuación y el medidor de movimiento. Opcional, `medidor.py` lo descarga |
| [FLUX 3 Image Klein](https://huggingface.co/black-forest-labs/flux-3-image-klein) | Black Forest Labs | [FLUX Kommunity](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/blob/main/LICENSE.md) | Los dibujos del ejemplo |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | Open Home Foundation | GPL 3 | Voces gratuitas. Opcional |
| [sfx-kit](https://github.com/wyzowl/sfx-kit) | wyzowl | CC0 | Efectos de sonido del ejemplo |
| [Anton](https://fonts.google.com/specimen/Anton) | Vernon Adams y otros | SIL OFL 1.1 | La letra de la portada |
| [Bangers](https://fonts.google.com/specimen/Bangers) | The Bangers Project Authors | SIL OFL 1.1 | La letra del tebeo |
| [three.js](https://threejs.org) | mrdoob y otros | MIT | La versión en 3D |
| [skia-python](https://github.com/kyamagu/skia-python) | Kota Yamaguchi y otros | BSD | Las curvas de la pelea del panadero |
| [OpenCV](https://opencv.org) y [NumPy](https://numpy.org) | sus comunidades | Apache 2.0 y BSD | Deformar, pintar y calcular |
| [FFmpeg](https://ffmpeg.org), con [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | sus comunidades | GPL y BSD | Guardar el vídeo |

De estos proyectos solo van incluidos aquí three.js, los sonidos de sfx-kit y las letras Anton y Bangers, con su licencia. El resto se descarga de su página. La guía de actuación de claude-2D-animation merece la pena entera.

## Licencia

Código MIT. Los dibujos y las voces, en [LICENCIAS.md](LICENCIAS.md).

Hecho por David, de [IA Que Trabaja](https://iaquetrabaja.com).
