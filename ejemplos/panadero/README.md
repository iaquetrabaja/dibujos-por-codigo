# El panadero contra el monstruo de cajas

Ocho segundos de anime en vertical, dibujados con curvas desde Python. No hay imágenes, ni modelos de IA, ni tarjeta gráfica. El código lo escribió Claude.

Necesitas Python 3.10 o más nuevo. Desde esta carpeta:

```
pip install -r requirements.txt
python pelea.py video
```

El vídeo queda en `salida/pelea.mp4`, sin sonido. En un Ryzen 7 5800X tarda un minuto y medio con 3 procesos. Si vas justo de memoria, añade `--procesos 1`.

```
python pelea.py hoja        una lámina con doce momentos
python pelea.py foto 3.5    el fotograma del segundo 3,5
```

## Para cambiarlo

- **Las posturas**: en `pelea.py`, `GUA`, `CAR`, `COR`... dicen dónde van la cadera, el pecho, la cabeza, las manos y los pies. Cambia un número y haz una foto.
- **Los planos**: cada uno es una función, de `p1` a `p8`. La lista `PLANOS` decide el orden y cuántos fotogramas duran.
- **Los colores y los personajes**: en `actores.py`.
- **La tinta, el humo y el fuego**: en `pinceles.py`.
- **La calle**: función `calle` de `pelea.py`. Se pinta una vez; si la cambias, borra `salida/calle.png`.

La letra del cartel es Anton, con licencia SIL OFL 1.1 (`Anton-OFL.txt`).
