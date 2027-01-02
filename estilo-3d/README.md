# La misma escena, en 3D

Los mismos personajes y el mismo guion en texto, pero con cámara de verdad: da vueltas, llega volando, sube y se cuela entre ellos.

Todo se dibuja con código, con [three.js](https://threejs.org/). No hay modelos descargados ni vídeo hecho con IA, y no hace falta tarjeta gráfica.

Si es tu primera vez, empieza por [un personaje en 3D, desde cero](../docs/8-3D-DESDE-CERO.md): es más corto y tarda mucho menos.

## Hacer el vídeo

Dentro del entorno que ya creaste para el resto del repositorio:

```
pip install playwright
playwright install chromium
cd estilo-3d
python anima3d.py escena.json --hoja 12
```

La última orden saca `hoja.jpg`, con 12 fotogramas repartidos por la escena. Mírala antes de gastar tiempo en el vídeo entero:

```
python anima3d.py escena.json                          sin tarjeta gráfica
python anima3d.py escena.json --ancho 1280 --pelo 0.6  sin tarjeta gráfica, algo más rápido
python anima3d.py escena.json --gpu --estela 5         con tarjeta gráfica
```

Si se corta, vuelve a lanzar la misma orden y sigue por donde iba. Si cambias el guion o un personaje, empieza de cero solo.

## Cuánto tarda

Medido en un PC con 16 hilos y una NVIDIA RTX 5060 Ti, con un solo proceso. En el tuyo cambiará.

| | Por segundo de vídeo |
|---|---|
| Sin tarjeta gráfica, 1920x1080 | unos 3 minutos |
| Sin tarjeta gráfica, 1280x720 y `--pelo 0.6` | unos 2 minutos |
| Con tarjeta gráfica, 1920x1080 | unos 2 segundos |

`--estela 5` difumina los golpes y los giros de cámara. Dibuja cinco veces los fotogramas que se mueven deprisa, así que tarda más.

## Cambiar la cámara con una palabra

En `escena.json`, cada plano tiene una línea `mueve`. Este se acerca despacio a Bolo:

```json
"mueve": {"mueve": "acercar"}
```

Cambia `acercar` por `orbita` y la cámara le da media vuelta. Estos son los nombres:

| Nombre | Qué hace | Para qué sirve |
|---|---|---|
| `quieta` | nada | dejar que actúe la cara |
| `acercar`, `alejar` | se acerca o se aleja | dar importancia, o quitarla |
| `panoramica` | mira hacia otro lado | pasar de un personaje a otro |
| `golpe` | se planta delante en dos décimas | un susto |
| `temblor` | tiembla y se calma | un pisotón, un grito |
| `mano` | cámara al hombro | que parezca grabado allí |
| `seguir` | acompaña a quien anda | un paseo |
| `orbita` | da la vuelta alrededor | descubrir lo que había detrás |
| `dron` | llega volando desde lejos | empezar la historia |
| `grua` | sube en vertical | enseñar lo grande que es algo |
| `espiral` | gira y sube a la vez | alguien que se embala |
| `vertigo` | el fondo se mueve y el personaje no | quedarse helado |
| `tiempo_bala` | gira alrededor de un instante | el momento más importante |

Se pueden juntar varios y ajustar cada uno:

```json
"mueve": [
  {"mueve": "golpe", "fuerza": 0.14, "t": 0.5},
  {"mueve": "espiral", "vueltas": 0.1, "sube": 13, "t": 0.9}
]
```

`t` es el segundo del plano en el que empieza y `tarda`, lo que dura. Con `"hacia": "bolo"`, `acercar`, `alejar`, `panoramica`, `golpe` y `grua` viajan hasta otro encuadre de la lista `encuadres`.

### Parar el tiempo

`tiempo_bala` solo mueve la cámara. Para que se pare todo lo demás, añade `para` al plano:

```json
"para": {"t": 1.6, "dura": 2.4, "libres": ["tila"]}
```

Se quedan quietos la nieve, el viento, la música y los personajes, menos los que pongas en `libres`.

## Dirigir a los personajes

Las acciones van dentro de cada plano, con su segundo:

```json
{"quien": "bolo", "t": 0.4, "mira": "tila"},
{"quien": "bolo", "t": 0.8, "animo": "culpa"},
{"quien": "bolo", "t": 1.0, "pose": "encoge"}
```

- `mira`: el nombre de otro personaje, `camara`, `arriba`, `abajo`, `suelo`, `izquierda` o `derecha`. Los ojos van primero y la cabeza después.
- `animo`: `normal`, `alegre`, `sorpresa`, `enfado`, `grito`, `culpa`, `orgullo` o `duda`.
- `pose`: las de cada personaje están al final de su archivo, en `personajes/`.
- `parpado`: de 0 (abierto) a 1 (cerrado). `parpadea`, `traga` y `bota` hacen lo que dicen.

La respiración, el peso de la barriga, el rebote de los hombros y el pelo que llega tarde salen solos.

## Cómo está hecho

Cada cuerpo es una suma de bolas y tubos fundidos entre sí, convertida en una malla con huesos dentro. El pelo son decenas de miles de mechones que nacen de esa malla. El desenfoque, la niebla, el resplandor del sol y el grano se añaden al final, como en una cámara.

```
anima3d.py      las órdenes
escena.json     el guion
escena.html     monta la escena en el navegador
sonido3d.py     voces, pasos, efectos y música
primera.json    una escena de 6 segundos con un solo personaje
luz.py, luz.html   una calle sin y con luz de tarde (docs/9-LUZ-DE-TARDE.md)
personajes/     copo.js (el fácil, comentado), tila.js y bolo.js
motor/          camara.js, guion.js, pelo.js, cara.js, telas.js, mundo.js...
```

## Licencias

- three.js r170: MIT. El texto está en `motor/LICENCIA-three.txt`.
- Efectos de `sonidos/`: CC0. El texto está en `sonidos/LICENSE`.
