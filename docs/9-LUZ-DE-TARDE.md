# 9. Luz de tarde: que un dibujo plano tenga ambiente

La misma escena y los mismos colores. Arriba, sin luz. Abajo, con ella.

![Antes y después](imagenes/luz-antes-despues.jpg)

## Probarlo

Con lo instalado para el 3D (`pip install playwright` y `playwright install chromium`):

```
cd estilo-3d
python luz.py --hoja      saca hoja-luz.jpg, el antes y el después
python luz.py             saca luz.mp4, 5 segundos
```

No hace falta tarjeta gráfica.

## Qué cambia

1. **Sombras de hojas.** Son de un árbol que no se ve. Caen sobre la pared, el suelo y el personaje, y se mecen despacio. Es lo que más se nota.
2. **Un tercer tono.** El dibujo plano tiene dos: luz y sombra. Se añade otro más claro donde da el sol de lleno, también con el borde cortado.
3. **El fondo desenfocado.** El foco sigue a la cabeza del personaje, así que al acercarse él se emborrona la calle.
4. **Aire cálido.** La esquina de donde viene el sol va más clara y la contraria, algo más fría.
5. **Baldosas distintas.** Cada una con su tono. Si son todas iguales, parece papel pintado.

## Usarlo en tu escena

`motor/luz.js` se aplica encima de la escena ya dibujada. Lee a qué distancia está cada punto, así que no hay que tocar los materiales:

```js
import { Luz } from './motor/luz.js';
const luz = new Luz(renderer);
// en cada fotograma, en lugar de renderer.render(escena, camara)
luz.pinta(escena, camara, segundo, distanciaAlPersonaje, direccionDelSol);
```

| Opción | Por defecto | Qué hace |
|---|---|---|
| `hojas` | 0.55 | lo oscura que es la sombra, de 0 a 1 |
| `tam` | 0.30 | tamaño de las hojas |
| `foco` | true | desenfocar el fondo |
| `color` | `#5a4a9c` | color de la sombra. Mejor morado o azul que gris |

Se pasan al crearla: `new Luz(renderer, { hojas: 0.4, tam: 0.2 })`.

## Fallos que ya hemos tenido

- **Hojas por todas partes:** parece un estampado. Tienen que quedar huecos grandes de sol.
- **Hojas muy pequeñas:** ensucian la cara. Mejor pocas y grandes.
- **Rayas en el fondo desenfocado:** faltaban muestras. Con 90 y un giro distinto en cada punto desaparecen.

La idea de poner hojas fuera de cuadro y mover el foco es de [KANA](https://x.com/KanaWorks_AI/status/2138845191582908785).
