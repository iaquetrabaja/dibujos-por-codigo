# Las voces

El programa lee archivos WAV de 16 bits en la carpeta `voces`, uno por frase. Da igual de dónde salgan. Quita los silencios de los lados y los deja todos al mismo volumen.

## Grabarte tú

Es gratis y es lo que mejor actúa. Vale el móvil, en una habitación con cortinas o ropa. Guarda cada frase como `01.wav`, `02.wav`...

## Gratis y sin conexión: Piper

[Piper](https://github.com/OHF-Voice/piper1-gpl) funciona en cualquier PC, sin gráfica y sin cuenta.

```
pip install "piper-tts>=1.5"
python anima.py voces mi-escena/escena.json
```

La primera vez descarga las voces. Después crea los WAV que falten; con `--repite` los hace todos otra vez. La voz de cada personaje se elige en la escena:

```json
"voz_piper": { "modelo": "es_ES-sharvard-medium", "hablante": 1, "lentitud": 1.0 }
```

| Voz de España | Licencia de las grabaciones |
|---|---|
| `es_ES-davefx-medium` (hombre) | CC0, sin condiciones |
| `es_ES-sharvard-medium`, `hablante` 0 (hombre) o 1 (mujer) | CC BY 3.0, hay que citarlas ([cómo](../LICENCIAS.md)) |

Cada voz tiene su licencia: mira su ficha antes de publicar.

Lee bien, pero actúa poco: no grita ni duda. Ayuda escribir frases cortas y dar la gracia con la cara y los silencios.

## Con gráfica: voz a partir de una descripción

[Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (licencia Apache 2.0) habla español y crea la voz que le describas ("mujer mayor, alegre, con voz rasgada"). Necesita una tarjeta gráfica NVIDIA.

## De pago

Servicios como [ElevenLabs](https://elevenlabs.io) dan las voces con más emoción. Descarga los audios, conviértelos a WAV y ponlos en `voces`. Antes de publicarlos, mira qué permite tu plan: el gratuito no deja usarlos con fines comerciales.

No imites la voz de una persona real sin su permiso.
