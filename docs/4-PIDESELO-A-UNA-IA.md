# Que una IA te escriba la escena

Vale cualquier asistente, de pago o gratuito. Pégale estas tres cosas:

1. El contenido de [2-GUION.md](2-GUION.md).
2. Tu `escena.json`, o el del ejemplo.
3. Este texto, con tus datos:

> Escribe una escena de dibujos animados de 25 segundos para este programa. Devuélveme solo el archivo escena.json, completo y válido.
>
> Personajes: NOMBRE (cómo es, qué quiere) y NOMBRE (cómo es, qué quiere).
> Sitio: DÓNDE ESTÁN.
> Idea: QUÉ PASA.
>
> Reglas:
> - Usa solo las poses, ánimos, encuadres y sonidos que existen en los archivos que te he pasado. Si te hace falta una pose nueva, no la pongas: apúntamela aparte con su descripción.
> - Como mucho 8 frases, de menos de 8 palabras, como habla la gente.
> - Un solo malentendido. El final tiene que verse en la imagen.
> - Quien escucha mira a quien habla. Los ojos se mueven un cuarto de segundo antes que el cuerpo.
> - Medio segundo de silencio antes del chiste y medio después.
> - Un plano general al principio, para que se vea quién está y dónde.

Después revísalo:

```
python anima.py comprueba mi-escena/escena.json
python anima.py hoja mi-escena/escena.json
```

Si `comprueba` da un error, pégaselo tal cual a la IA: el mensaje dice en qué plano está y qué valores valen.

Pídele primero cinco ideas en una línea cada una y elige tú. La primera casi nunca es la mejor.
