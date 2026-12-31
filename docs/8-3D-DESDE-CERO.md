# Un personaje en 3D, desde cero

No hace falta saber modelar ni abrir Blender. El personaje es un archivo de texto con bolas, tubos y medidas, y el ejemplo es Copo, un muñeco de nieve de unas 80 líneas con cada parte explicada.

![Copo en cuatro pasos: bolas, brazos y pies, cara y ropa](imagenes/3d-pasos.jpg)

## 1. Ponlo en marcha

Con el entorno del repositorio [ya instalado](../README.md#pruébalo):

```
pip install playwright
playwright install chromium
cd estilo-3d
python anima3d.py primera.json --hoja 12
```

En menos de un minuto tienes `hoja.jpg` con 12 fotogramas. El vídeo, de 6 segundos:

```
python anima3d.py primera.json --ancho 1280 --salida copo.mp4
```

Son unos 4 minutos sin tarjeta gráfica, en un PC de 16 hilos.

## 2. Cambia algo pequeño

Abre `personajes/copo.js` y prueba una de estas cosas. Después repite la hoja.

| Busca | Cámbialo por | Qué pasa |
|---|---|---|
| `lana('#d93a34')` | `lana('#3a6fd9')` | La bufanda pasa a azul |
| `ConeGeometry(.032, .19, 20)` | `ConeGeometry(.032, .40, 20)` | La nariz mide el doble |
| `ojo({ r: .066` | `ojo({ r: .085` | Ojos más grandes |

## 3. Haz el tuyo

1. Copia `personajes/copo.js` con otro nombre, por ejemplo `personajes/robot.js`.
2. Copia `primera.json` como `robot.json`. Cambia `"archivo": "copo"` por `"archivo": "robot"`.
3. Ve por partes, en el orden del archivo, y saca una hoja después de cada una:

| Parte | Qué decides |
|---|---|
| Los huesos | Dónde están la cadera, el pecho, la cabeza, los codos y las rodillas |
| El cuerpo | Qué bolas y tubos lo forman, y cuánto se funden entre sí |
| Brazos y pies | El grosor de cada tramo |
| La cara | Dónde van los ojos, las cejas y la boca |
| La ropa | Gorros, bufandas o botones, colgados de un hueso |
| Las posturas | Dónde pone las manos en cada gesto |
| Los ajustes | Altura y ojos, para que la cámara sepa dónde mirar |

Los nombres de los huesos no se cambian: el programa los busca para andar, saludar y hablar. Si mueves la cabeza, mueve también los ojos, la boca y `ojosY`.

### Las formas

| Forma | Cómo se escribe |
|---|---|
| Bola | `bola(x, y, z, ancho, alto, fondo)` |
| Tubo entre dos puntos | `tramo([x, y, z], [x, y, z], grosor, grosor)` |
| Fundir varias | `junta(cuánto, forma, forma...)` |
| Repetir al otro lado | `espejo(forma)` |

Las medidas van en metros. La `y` es la altura y la `z` positiva, hacia delante. La `x` positiva es la izquierda del personaje.

## 4. Que hable

La frase va en `texto`, dentro de la escena, y el audio en `voces/`, con el nombre que pone en `voz`. Grábala tú o hazla gratis con [Piper](3-VOCES.md):

```
pip install "piper-tts>=1.5"
python -m piper.download_voices es_ES-davefx-medium
python -m piper -m es_ES-davefx-medium -f voces/copo.wav -- "¡Hola! Estoy hecho de bolas y números."
```

El texto y el audio tienen que decir lo mismo, porque la boca se mueve con los dos.

## Si algo sale mal

- **Falta un trozo del cuerpo.** La caja de `malla(...)` es pequeña: son las seis medidas que encierran la forma.
- **La pupila asoma con el ojo cerrado.** `pup` es demasiado grande. Hasta `.3` va bien.
- **El codo se dobla al revés.** Cambia el signo de `m.codo`.
- **Un brazo se estira raro.** Esa postura pide la mano más lejos de lo que mide el brazo.
- **Pantalla negra.** El error sale en la terminal, con la línea del archivo.

Con pelo, gafas o una mochila hay ejemplos en `personajes/bolo.js` y `personajes/tila.js`. Son bastante más largos. Los movimientos de cámara y las acciones están en [el README del 3D](../estilo-3d/README.md).
