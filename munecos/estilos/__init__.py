"""Estilos visuales: el mismo guion y los mismos dibujos, con otro aspecto."""
from importlib import import_module

# nombre: (archivo, clase, título)
ESTILOS = {
    "papel": ("papel", "Papel", "Recortes de papel"),
    "tebeo": ("tebeo", "Tebeo", "Tebeo de imprenta"),
    "sombras": ("sombras", "Sombras", "Teatro de sombras"),
    "pixel": ("pixel", "Pixel", "Videojuego antiguo"),
    "acuarela": ("acuarela", "Acuarela", "Acuarela"),
    "bordado": ("bordado", "Bordado", "Bordado"),
}
NOMBRES = tuple(ESTILOS)


def abre(archivo, estilo=None, **opciones):
    """La escena lista para dibujar. Sin estilo, la normal."""
    if not estilo or estilo == "normal":
        from ..escena import Escena
        return Escena(archivo)
    if estilo not in ESTILOS:
        raise SystemExit(f"No existe el estilo '{estilo}'. Hay: {', '.join(NOMBRES)}")
    modulo, clase, _ = ESTILOS[estilo]
    return getattr(import_module(f".{modulo}", __package__), clase)(archivo, **opciones)


def sonido(escena):
    """El sonido de la escena con los ruidos propios de su estilo."""
    from .sonidos import mezcla
    return mezcla(escena)
