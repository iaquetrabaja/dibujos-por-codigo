# La cámara

Cada movimiento se pide con una palabra, en el `mueve` del plano:

```json
{ "id": "grito", "camara": "general", "mueve": { "mueve": "golpe", "t": 1.0, "hacia": "cara" } }
```

![Los doce movimientos, con el principio, la mitad y el final de cada uno](imagenes/camara.jpg)

Son tres momentos de cada movimiento, sacados de [camara.json](../ejemplos/yeti/camara.json). Para verlos moverse:

```
python anima.py video ejemplos/yeti/camara.json
```

Se pueden juntar varios en una lista. `t` es el segundo del plano en que empieza y `tarda`, lo que dura.

| Palabra | Qué hace | Cuándo |
|---|---|---|
| `quieta` | Nada | Una cara callada antes del chiste |
| `acercar`, `alejar` | Poco a poco, con `fuerza` (0.1 es un 10 %) o `hacia` un encuadre | Alguien cae en la cuenta |
| `panoramica` | Viaja `hacia` otro encuadre. Si va deprisa, se emborrona | Descubrir algo que estaba al lado |
| `seguir` | Va con `quien` anda; `delante` le deja sitio | Un paseo |
| `golpe` | Se echa encima en una décima | Un grito, un susto |
| `temblor` | Sacudida que se calma, con `fuerza` en píxeles | Un frenazo |
| `vertigo` | El muñeco se queda igual y el fondo se mueve | "Me han pillado" |
| `subir`, `bajar` | La cámara sube o baja y sigue mirando al muñeco | Dejar a alguien solo |
| `grua` | Baja desde arriba mientras gira un poco | Abrir la escena |
| `girar` | Rodea un poco a los muñecos | Una conversación |

`subir`, `bajar`, `grua` y `girar` necesitan la perspectiva, que viene puesta. Con `--camara plana` las capas solo se desplazan: va más rápido y no los tiene.

## Afinar

```json
"camara3d": { "gira": [-4, 3], "inclina": [0, -3], "sube": [0, 60], "avanza": [0, 0.1], "vertigo": [0, 0.3], "tarda": 2 }
```

Cada pareja es cómo empieza y cómo acaba. `gira` e `inclina` van en grados.

## Hasta dónde llega

Los muñecos son dibujos planos, como recortables de pie en una maqueta.

- Con más de 8 o 10 grados de giro se nota que son planos.
- Dar la vuelta entera, el tiempo bala, el dron y la espiral no salen así.
- Verlo desde el suelo, desde arriba o por los ojos de un personaje pide **otro dibujo**, hecho desde ese ángulo. Se añade como una postura más.

## Que tenga sentido

- La cámara se mueve por algo: alguien anda, grita o se da cuenta.
- Un movimiento fuerte por escena. Si todo es golpe, nada lo es.
- Antes del chiste, `quieta`.
