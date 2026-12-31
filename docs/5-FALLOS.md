# Fallos típicos y su arreglo

Los hemos tenido todos.

| Qué se ve | Por qué pasa | Arreglo |
|---|---|---|
| Asoma la boca o el ojo del dibujo original | El óvalo de `tapar` se queda corto | Hazlo más grande o añade otro |
| Se nota un parche en la cara | `piel` no es el color exacto | Cógelo con el cuentagotas justo al lado de la boca |
| Mira bizco | Un `centro` está mal medido | Mídelo otra vez en la rejilla; las dos pupilas se mueven siempre igual |
| Filo rosa o blanco alrededor | El recorte ha dejado algo de fondo | Usa un fondo más distinto de la ropa y vuelve a recortar |
| Le falta un trozo de ropa | Ese color se parece al fondo y toca el borde | Cambia el color del fondo |
| Crece o encoge al cambiar de postura | La IA lo ha dibujado de otro tamaño | Ajusta `escala` en esa pose hasta que la cabeza mida lo mismo |
| Salta de una postura a otra | Falta el dibujo de en medio | Añádelo en `intermedios` |
| Resbala al andar | Pocos pasos para tanta distancia | Sube `pasos`. Una zancada normal es un tercio de su altura o menos |
| Se despega la pierna del cuerpo | La `cadera` está baja | Súbela para que quede tapada por la ropa |
| Se queda con los ojos en blanco | Mira hacia arriba con el párpado medio cerrado y la pupila queda tapada | Que mire de frente o súbele el párpado |
| Un objeto aparece y desaparece de la mano | Unas posturas lo llevan y las de en medio no | Usa solo posturas que lo lleven, o quítalo de todas |
| Suena un golpe y la mano no llega | El sonido y el dibujo van cada uno por su lado | Pide la postura en la que toca y pon el sonido en ese fotograma |
| Un objeto parece flotar en la mano | Está pegado encima | Pídelo ya dibujado en la mano, en esa postura |
| Se ve pixelado de cerca | El dibujo es pequeño | Hazlo de 1300 píxeles de alto o más |
| La boca va tarde | Hay ruido al principio del audio | Recorta el WAV |
| Se queda sin memoria | Demasiados procesos | `--procesos 1` |
| "Falta el dibujo..." | El nombre del JSON no coincide | Las mayúsculas cuentan en Mac y Linux |

## Antes de darlo por bueno

- Mira la hoja con más fotogramas: `python anima.py hoja mi-escena/escena.json --por-plano 12`.
- Fíjate en el fotograma de antes y en el de después de cada cambio de postura.
- Pasa el medidor de movimiento: `python medidor.py salida/video.mp4`. Descarga la herramienta de su autor y te dice en qué fotogramas hay saltos.
- Mira los bordes: nadie con la cabeza cortada ni pegada arriba. Deja un poco de aire, sobre todo cuando la cámara se acerca. Si alguien no cabe, sácalo del plano entero.
- Quita el sonido: se tiene que entender casi todo.
- Míralo en el móvil.
