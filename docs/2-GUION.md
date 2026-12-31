# Tu guion

Todo está en `escena.json`. Las posiciones van en píxeles de un vídeo de 1920x1080: `x` crece hacia la derecha e `y` hacia abajo.

## Los personajes de la escena

```json
"personajes": {
  "ana": { "archivo": "personajes/ana.json", "x": 700, "suelo": 950, "alto": 600, "mira": "derecha" }
}
```

`x` y `suelo` dicen dónde pisa, y `alto`, lo que mide en el decorado. Opcionales: `pose`, `animo` y `espejo` (`true` le da la vuelta).

## Los encuadres

```json
"encuadres": { "general": [960, 540, 1920], "ana": [740, 600, 900] }
```

Cada uno es `[centro x, centro y, ancho]`. Cuanto menor es el ancho, más cerca está la cámara.

## Los planos

Van en orden. Cada plano dura lo que digas en `dura` o lo que dure su frase.

```json
{
  "id": "pregunta",
  "habla": "ana",
  "voz": "01",
  "texto": "¿Qué hora es?",
  "camara": "ana",
  "antes": 0.3,
  "despues": 0.5,
  "acciones": [
    { "quien": "luis", "t": 0.2, "mira": "ana" },
    { "quien": "luis", "t": 0.9, "pose": "sorprendido" },
    { "quien": "luis", "t": 1.0, "animo": "sorpresa" }
  ],
  "efectos": [{ "t": 0.9, "sonido": "toque" }]
}
```

| Dato | Qué hace |
|---|---|
| `texto` y `voz` | La frase y su archivo, `voces/01.wav`. Sin archivo, la boca se mueve igual y el vídeo sale mudo. |
| `antes`, `despues` | Segundos de silencio a cada lado de la frase. |
| `camara` | Un encuadre. Si no lo pones, sigue el plano anterior sin cortar. |
| `mueve` | Cómo se mueve la cámara, con una palabra: `acercar`, `golpe`, `vertigo`... Están todas en [La cámara](6-CAMARA.md). |
| `fondo` | Uno de los `fondos` de la escena: el mismo sitio visto hacia otra parte. |
| `volumen` | Decibelios de más o de menos para esa frase. Un grito, 3; un susurro, -4. |
| `portada` | Convierte una de las `fotos` en portada de revista, con `cabecera`, `titulo` y `subtitulo`. |
| `foto_fija` | Enseña a toda pantalla una de las `fotos`. |

### Acciones

`t` son segundos desde que empieza el plano.

| Acción | Valores |
|---|---|
| `mira` | otro personaje, `izquierda`, `derecha`, `arriba`, `abajo` o `frente` |
| `animo` | `normal`, `alegre`, `sorpresa`, `enfado`, `culpa`, `orgullo`, `duda`, `triste`, `susto`, `furia`, `sospecha` o `grito` (boca enorme) |
| `pose` | una de las posturas del personaje; los dibujos intermedios salen solos |
| `anda_hasta` | la `x` a la que va, con `dura` (segundos) y `pasos` |
| `cabeza` | grados que gira; se pasa un poco y se asienta |
| `cuerpo` | cuánto se inclina hacia un lado: 0.03 es poco y 0.1, mucho |
| `estira` | encogerse antes de un golpe (-0.09) y estirarse después (0.04) |
| `empuja` | un empujón hacia delante que oscila y se calma, como al frenar |
| `sacude` | `true`: suelta la nieve que lleva encima |
| `parpadea` | `true`; los parpadeos normales ya salen solos |

### Efectos

`sonido` puede ser `tela`, `papel`, `toque`, `camara`, `cazo` o `paso`, con `volumen` en decibelios (de -30, flojo, a -6, fuerte). `destello` es un fogonazo blanco de 0 a 1. Los pasos suenan solos al andar.

También vale un archivo tuyo: `"sonido": "sonidos/golpe.wav"`. El programa busca dónde golpea de verdad y lo adelanta para que caiga en su fotograma.

### Otros fondos

Con los mismos dibujos se consigue que cada plano mire hacia un lado distinto:

```json
"fondos": {
  "otro_lado": {
    "lejos": { "espejo": true, "amplia": 1.5, "x": 1150 },
    "tono": [[0.62, 0.52, 0.66], [0.86, 0.74, 0.86]],
    "mas": [{ "imagen": "dibujos/arbol.png", "factor": 1.35, "x": 985, "y": 430, "ancho": 700, "desenfoque": 11 }]
  }
}
```

`lejos` mueve, agranda o da la vuelta a la capa del fondo. `tono` la tiñe: rojo, verde y azul, arriba y abajo. `mas` añade capas.

## Para que tenga gracia

- Un solo malentendido, y que se entienda sin explicarlo.
- Que se vea, no solo que se diga: en el ejemplo, el último chiste es una foto.
- Antes de la frase buena, medio segundo en silencio. Después, otro medio con la cara puesta.
- Primero se mueven los ojos; luego, el cuerpo.
- No cambies de encuadre si no hay nada nuevo que mirar.
