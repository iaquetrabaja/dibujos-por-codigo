# Qué licencia tiene cada cosa

| Qué | Licencia | Qué puedes hacer |
|---|---|---|
| El código (`anima.py`, `munecos/`, `estilo-3d/`, `ejemplos/panadero/`) | [MIT](LICENSE) | Usarlo, cambiarlo y venderlo. Conserva el aviso de la licencia. |
| Guiones, dibujos y voces de los ejemplos (`ejemplos/yeti/`, `estilo-3d/voces/`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), hasta donde haya derechos sobre ellos | Usarlos también en proyectos comerciales, citando este repositorio. |
| Efectos de sonido y música que fabrica el código (`munecos/sonido.py`) | MIT | Lo mismo que con el código. |
| Efectos en archivo (`ejemplos/yeti/sonidos/`: todos los `.wav` y `viento.mp3`) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/deed.es), menos `achis.wav`, que es una voz de Piper | Lo que quieras, sin citar. |
| Música (`puntillas.mp3` y `travesura.mp3`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). La hemos compuesto por código, sin muestras de nadie | Usarla citando este repositorio. |
| three.js (`estilo-3d/motor/three.module.min.js`) | [MIT](estilo-3d/motor/LICENCIA-three.txt) | Lo mismo que con el código. |
| Efectos del 3D (`estilo-3d/sonidos/`) | [CC0](estilo-3d/sonidos/LICENSE), de sfx-kit | Lo que quieras, sin citar. |
| Letras Anton y Bangers (`munecos/letra/`, `ejemplos/panadero/`) | SIL OFL 1.1: [Anton](munecos/letra/OFL.txt), [Bangers](munecos/letra/Bangers-OFL.txt) | Usarlas y repartirlas con su licencia. No venderlas sueltas. |

## De dónde salen los dibujos

Los ha hecho un modelo de imagen en un PC de casa: FLUX 3 Image Klein, de Black Forest Labs. Están revisados a mano, pero son dibujos generados con inteligencia artificial.

Su licencia ([FLUX Kommunity License 1.0](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/blob/main/LICENSE.md)) dice que la empresa no reclama la propiedad de las imágenes (apartado 2.d) y permite usarlas con fines comerciales a quien factura menos de 5 millones de dólares al año (2.a y 1.e). No permite usarlas para mejorar otro modelo parecido (4.b): no las uses para eso.

El modelo no está en este repositorio. Si lo usas tú, lee su licencia.

## De dónde salen las voces

Las del ejemplo están hechas con Piper, con las dos voces de abajo. Las que se oyen en los vídeos de `muestras/` son de un servicio de pago: no entran en la licencia CC BY y no se pueden sacar de ahí para otra cosa.

La orden `voces` usa las mismas:

- [Piper](https://github.com/OHF-Voice/piper1-gpl): GPL 3. Es un programa aparte que instalas tú; aquí no se copia su código.
- Voz de Bolo, `es_ES-davefx-medium`: [ficha](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD), grabaciones con licencia CC0.
- Voz de Tila, `es_ES-sharvard-medium`: [ficha](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/sharvard/medium/MODEL_CARD), grabaciones con licencia [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Hay que citarlas: Aubanel, V.; García Lecumberri, M. L.; Cooke, M. (2014). *Sharvard_IJA*. LISTA Consortium. https://doi.org/10.7488/ds/75

## De dónde salen los sonidos

| Archivo | Origen | Licencia |
|---|---|---|
| `clic`, `papel`, `papel_sale`, `tela`, `tela_toque`, `plastico`, `barrido`, `impacto`, `revista` | [sfx-kit](https://github.com/wyzowl/sfx-kit) | CC0 |
| `golpe_nieve` | [SSE Library, SNOW](https://archive.org/details/SSE_Library_SNOW), USC School of Cinematic Arts | CC0 |
| `muelle` | [SSE Library, CARTOON](https://archive.org/details/SSE_Library_CARTOON), USC School of Cinematic Arts | CC0 |
| `paso_1` a `paso_4` | [Red Library, Footsteps](https://archive.org/details/Red_Library_Footsteps_2), USC School of Cinematic Arts | CC0 |
| `viento` | [Red Library, Nature Wind](https://archive.org/details/Red_Library_Nature_Wind), USC School of Cinematic Arts | CC0 |

## Programas que instala pip

numpy (BSD), OpenCV (Apache 2.0), Pillow (MIT-CMU) e imageio-ffmpeg (BSD), que trae un ffmpeg con su propia licencia GPL. Ninguno viene copiado aquí.
