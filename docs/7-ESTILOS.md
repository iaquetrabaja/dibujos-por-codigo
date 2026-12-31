# Los estilos

El mismo guion y los mismos dibujos, con otro aspecto. Se elige con una palabra:

```
python anima.py video mi-escena/escena.json --estilo papel
```

| Palabra | Cómo se ve |
|---|---|
| `papel` | Recortes con canto blanco, sombra y grano. Detrás de un grito se abre una estrella de cartulina. |
| `tebeo` | Tres tintas en puntos, algo descuadradas, línea negra gruesa y bocadillos. 12 dibujos por segundo. |
| `sombras` | Silueta negra tras una tela iluminada. Los ojos, la boca y los pliegues son huecos por donde pasa la luz. |
| `pixel` | Videojuego antiguo: 320x180, 32 colores, 8 dibujos por segundo y una caja de diálogo que se escribe con la voz. |
| `acuarela` | La mancha crece desde el centro y el color se queda en los hoyos del papel. El grito es una aguada roja. |
| `bordado` | Puntadas que siguen la forma, tela y pespunte rojo. Los ojos quedan lisos para que se lea la mirada. |

Funcionan sin tarjeta gráfica. La primera vez tardan más, porque preparan los dibujos: alrededor de un minuto para una foto y unos cinco para el vídeo entero. Lo guardan en la carpeta temporal del sistema, en `munecos-estilos`; puedes borrarla cuando quieras. Usan la cámara plana, así que `subir`, `bajar`, `grua` y `girar` no hacen nada con ellos.

## Cuánto tardan

Un vídeo de 8,6 segundos a 1920x1080, con los dibujos ya preparados. Está medido con cuatro hilos, sin tarjeta gráfica y con otros programas en marcha, así que tómalo como orientación.

| Estilo | El vídeo de 8,6 segundos |
|---|---|
| `pixel` | algo más de 1 minuto |
| `bordado` | 10 minutos |
| `acuarela` | 11 minutos |
| `papel` | 12 minutos |
| `tebeo` | 14 minutos |
| `sombras` | 14 minutos |

Mira antes un fotograma suelto:

```
python anima.py foto 12.5 mi-escena/escena.json --estilo tebeo
```

## Extras de cada estilo

Van dentro de un plano. Los demás estilos no los tienen en cuenta.

| Dato | Estilo | Qué hace |
|---|---|---|
| `rotulos` | `tebeo` | Onomatopeyas |
| `bocadillo` | `tebeo` | De qué lado sale y en cuántos trozos se parte |
| `frio` | `tebeo` | De 0 a 1: apaga y enfría el fondo |
| `avisos` | `pixel` | Un letrero de videojuego |
