# Tu personaje y tu decorado

## Qué dibujos necesitas

Un personaje parado que habla se hace con **un solo dibujo**. A partir de ahí, uno más por cada postura distinta y otro a medio camino:

| Dibujo | Para qué |
|---|---|
| `base` | De pie, tranquilo. Con este ya habla, mira y parpadea. |
| `foto` | La postura nueva (levanta el brazo, se enfada, se sienta...). |
| `media_foto` | A medio camino entre las dos. Se ve una décima de segundo y evita el salto. |

En todos:

- El muñeco entero, sin que se corte nada, sobre un **fondo liso** que no se parezca a su ropa. Magenta va bien.
- El mismo tamaño y los pies en el mismo sitio.
- La boca cerrada y pequeña. Los ojos, sencillos: se tapan y se vuelven a pintar por código.
- Los brazos separados del cuerpo.

## Cómo pedírselos a una IA de imagen

Empieza por el dibujo base:

> Modern hand-drawn 2D cartoon character with a completely original design: thick even dark ink outline, flat solid colours with one single soft shadow shape, no gradients, no texture. DESCRIBE AQUÍ AL PERSONAJE: edad, tamaño, pelo, ropa y colores con su código (#F2B632). Plain round white eyes, small closed mouth drawn as one short line, no eyebrows. POSE: standing, arms relaxed. Three-quarter view facing right, both eyes clearly visible. The whole figure from head to feet inside the picture with free space around. Flat pure magenta background without shadow. No text, no logo.

Para otra postura, dale el dibujo base como referencia y repite **toda** la descripción:

> Exactly the same character as in the reference picture: same face, same size, same clothes and colours, same line thickness, feet in the same place. Draw a completely NEW body pose. POSE: DESCRIBE LA ESPALDA, LOS HOMBROS Y CADA MANO.

Para el intermedio, dale las dos posturas:

> Halfway between the two reference pictures: DESCRIBE DÓNDE VA CADA BRAZO. Head slightly lowered.

Inventa tus personajes. No pidas los de una serie o una película: no son tuyos.

## Del dibujo al JSON

Quita el fondo y ponle la rejilla:

```
python anima.py recorta original.png mi-escena/dibujos/ana.png
python anima.py rejilla mi-escena/dibujos/ana.png salida/ana-rejilla.png
```

Abre la rejilla, lee los números y apúntalos. Todo va en píxeles del dibujo, desde la esquina de arriba a la izquierda:

```json
{
  "nombre": "Ana",
  "alto": 1200,
  "cara": {
    "piel": "#F0C8A0",
    "linea": 5,
    "ojos": [
      { "centro": [455, 330], "radio": [50, 56], "pupila": 17 },
      { "centro": [585, 335], "radio": [52, 58], "pupila": 17 }
    ],
    "cejas": { "color": "#3A2A22", "grosor": 14, "separacion": 14 },
    "boca": { "centro": [510, 480], "ancho": 120 },
    "tapar": [[455, 330, 54, 60], [585, 335, 56, 62], [510, 480, 72, 26]]
  },
  "poses": {
    "base": { "imagen": "../dibujos/ana.png", "suelo": [545, 1300], "cuello": [530, 640, 560], "cara": {} }
  }
}
```

| Dato | Qué es |
|---|---|
| `alto` | Lo que mide el muñeco en el dibujo, de la cabeza a los pies. |
| `piel` | El color exacto de su cara. Cógelo con el cuentagotas de cualquier programa. |
| `ojos` | Centro y tamaño de cada ojo. Hazlos un poco más grandes que los del dibujo. |
| `tapar` | Óvalos que borran los ojos y la boca originales: `[x, y, radio x, radio y]`. |
| `suelo` | El punto entre los dos pies. |
| `cuello` | `[x, altura donde empieza el cuerpo, altura de la barbilla]`. La cabeza gira desde ahí. |
| `gafas` | Opcional: `{ "color": "#23503B", "grosor": 13 }`. El cristal es el ojo. |

Si en otra postura la cara está en otro sitio, pon sus medidas en el apartado `cara` de esa postura. Lo que no pongas se copia de la cara común. `escala` corrige un dibujo que ha salido más grande o más pequeño: iguala siempre el tamaño de la cabeza.

Los intermedios se apuntan así, y valen también a la vuelta:

```json
"intermedios": { "base>foto": ["media_foto"] }
```

### Crear los intermedios sin dibujarlos (opcional)

[RIFE](https://github.com/hzwer/Practical-RIFE) es un programa gratuito que calcula lo que hay entre dos imágenes. Se descarga de la página de su autor y necesita [PyTorch](https://pytorch.org):

```
python intermedios.py prepara
python intermedios.py crea mi-escena/personajes/ana.json base foto
python intermedios.py apunta mi-escena/personajes/ana.json base foto
```

La segunda orden deja una lámina en `salida` para que los revises. La tercera los apunta en el JSON; las medidas de la cara se calculan solas.

Sale bien: las dos posturas se parecen.

![De una mano en la barbilla a la otra, con tres intermedios limpios](imagenes/rife-bien.jpg)

Sale mal: el brazo aparece de la nada y el gorro cambia de lado.

![Al señalar, el brazo y el gorro salen borrosos](imagenes/rife-mal.jpg)


- **Sirve** cuando las dos posturas se parecen: una cabeza que gira un poco, un cuerpo que se inclina, un brazo que se mueve poco.
- **No sirve** cuando un brazo cruza por delante del cuerpo o aparece una mano nueva: salen líneas dobles, manchas o un brazo de más. Ahí hace falta un dibujo de verdad a medio camino.

## Que ande

Añade `piernas` al personaje. El código borra las del dibujo a partir de la altura `corte` y pone otras que sí pisan. Copia las de `ejemplos/yeti/personajes/tila.json` y cambia las medidas y los colores. `cadera` es la altura a la que nacen, contando desde el suelo, y tiene que quedar tapada por la ropa.

## Cosas que cuelgan o se llevan en la mano

- `colgantes`: un cazo, unas llaves, un bolso. Se balancean solos al andar.
- `hueco_foto`: las cuatro esquinas de un papel en blanco dibujado en la mano. El código mete dentro la imagen que digas en la escena.

## El decorado

Un dibujo sin personajes, de 1920x1080 o más. Deja libre la parte del suelo donde van a estar. Los carteles, mejor sin letras: las IA las escriben mal.

> Hand-drawn 2D cartoon background, thick clean ink lines, flat solid colours. DESCRIBE EL SITIO. A wide empty floor fills the lower third. No people, no text, no logo.
