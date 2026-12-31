"""Lee escena.json y sabe qué se ve en cada instante."""
import math
import random
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from . import labios, remate
from .camara import MOVIMIENTOS, Camara, Toma, funde, mancha, ovalo, pega_capa
from .cara import ANIMOS
from .luz import ATARDECER, ilumina, recuadro, sombra_en_el_suelo, tumba_sombra
from .personaje import Personaje
from .piernas import Paseo
from .sonido import SR, lee_voz
from .util import color, lee_imagen, lee_json, mezcla, suave

INTERMEDIO = 3          # fotogramas que dura un dibujo intermedio si va solo
VARIOS = 2              # y si hay varios seguidos
IMPULSO = 0.17          # lo que se agacha antes de cambiar de postura
ACCIONES = {"quien", "t", "pose", "mira", "animo", "anda_hasta", "dura", "pasos", "parpadea", "empuja", "cabeza", "cuerpo", "estira", "sacude"}
DIRECCIONES = {"izquierda": (-0.85, 0), "derecha": (0.85, 0), "arriba": (0, -0.8), "abajo": (0, 0.8), "frente": (0, 0)}


class Actor:
    """Un personaje dentro de esta escena, con todo lo que hace ordenado en el tiempo."""

    def __init__(self, nombre, datos, carpeta):
        self.nombre = nombre
        self.dibujo = Personaje(carpeta / datos["archivo"])
        self.x, self.suelo, self.alto = datos["x"], datos["suelo"], datos["alto"]
        self.espejo = datos.get("espejo", False)
        self.poses = [(-99.0, datos.get("pose", "base"))]
        self.miradas = [(-99.0, datos.get("mira", "frente"))]
        self.animos = [(-99.0, datos.get("animo", "normal"))]
        self.inclina = 0.0
        self.cabezas, self.cuerpos, self.estirones = [(-99.0, 0.0)], [(-99.0, 0.0)], [(-99.0, 0.0)]
        self.sacudidas = []
        self.paseos, self.guinos, self.empujones = [], [], []
        self.azar = random.Random(nombre)
        self.fase = self.azar.random() * 6

    def prepara(self, duracion):
        """Parpadeos: uno cada 2-4 segundos, siempre los mismos para que el vídeo se pueda repetir."""
        t = 0.8 + self.azar.random()
        while t < duracion:
            self.guinos.append(t)
            t += 2.0 + 2.2 * self.azar.random()
        for lista in (self.poses, self.miradas, self.animos, self.cabezas, self.cuerpos, self.estirones):
            lista.sort(key=lambda par: par[0])

    def camina(self, t):
        """(x, sube, pies, cuánto se balancea lo que cuelga)"""
        x, balanceo, pies, sube = self.x, 0.0, None, 0.0
        for paseo in self.paseos:
            if t < paseo.empieza:
                break
            x, sube, pies = paseo.estado(t)
            vaiven = math.sin((t - paseo.empieza) / paseo.dura_paso * math.pi - 0.7)
            desde_que_para = max(0.0, t - paseo.acaba)
            balanceo = 15 * vaiven * math.exp(-1.8 * desde_que_para)
            if desde_que_para:
                sube = 0.0
        return x, sube, pies, balanceo

    def postura(self, t):
        """(pose, estiramiento, cierre de ojos, impulso de la cabeza)"""
        i = max(k for k, (cuando, _) in enumerate(self.poses) if cuando <= t)
        cuando, pose = self.poses[i]
        estira, cierre, cabeza = 1.0, 0.0, 0.0
        ruta, alto = self._ruta_de_la_cabeza(t)
        if i:
            entre = self.dibujo.intermedios(self.poses[i - 1][1], pose)
            pasado = t - cuando
            cada = (INTERMEDIO if len(entre) == 1 else VARIOS) / 24
            if pasado < cada * len(entre):                   # a medio camino
                return self._dobla(entre[int(pasado / cada)], ruta, alto, 1.0, 0.0 if self._muy_abiertos(t) else 0.97, 1.0)
            pasado -= cada * len(entre)                      # llega, se pasa un poco y se asienta
            muelle = math.exp(-7 * pasado) * math.cos(15 * pasado)
            estira, cabeza = 1 + 0.03 * muelle, -4 * muelle
        if i + 1 < len(self.poses) and self.poses[i + 1][0] - t < IMPULSO:
            u = suave(1 - (self.poses[i + 1][0] - t) / IMPULSO)
            estira, cabeza = mezcla(estira, 0.965, u), mezcla(cabeza, 3, u)
        return self._dobla(pose, ruta, alto, estira, cierre, cabeza)

    def _muy_abiertos(self, t):
        """Asustado o furioso no se parpadea al cambiar de postura; en lo demás, sí."""
        return [animo for cuando, animo in self.animos if cuando <= t + 0.1][-1] in ("susto", "furia")

    def _tarda(self, i):
        """Segundos que ocupan los dibujos intermedios del cambio i."""
        entre = self.dibujo.intermedios(self.poses[i - 1][1], self.poses[i][1])
        return (INTERMEDIO if len(entre) == 1 else VARIOS) / 24 * len(entre)

    def _ruta_de_la_cabeza(self, t):
        """En un cambio de postura la cabeza hace un camino continuo, aunque el dibujo cambie de golpe."""
        lugar = self.dibujo.cabeza_de(self.poses[0][1])
        for i in range(1, len(self.poses)):
            cuando = self.poses[i][0]
            if t < cuando - 0.09:
                break
            u = (t - cuando + 0.09) / (self._tarda(i) + 0.17)
            lugar = mezcla(lugar, self.dibujo.cabeza_de(self.poses[i][1]), suave(u))
        return lugar

    def _dobla(self, pose, x, y, estira, cierre, cabeza):
        """Dobla y estira el dibujo lo justo para que su cabeza caiga en el camino."""
        suya = self.dibujo.cabeza_de(pose)
        arriba = -suya[1] / self.dibujo.alto
        self.inclina = (x - suya[0]) / max(arriba, 0.3) / self.dibujo.alto
        return pose, estira * min(max(y / suya[1], 0.8), 1.25), cierre, cabeza

    def empuje(self, t):
        """Lo que se va hacia delante por un golpe (la mochila al frenar). Oscila y se calma."""
        total = 0.0
        for inicio, fuerza in self.empujones:
            u = t - inicio
            if u > 0:
                total += fuerza * math.exp(-3.4 * u) * math.sin(8.5 * u) * 1.45
        return total

    def rebote(self, t):
        """El pelo y el gorro llegan tarde y siguen moviéndose un poco cuando el cuerpo ya ha parado."""
        paradas = [cuando + 0.06 for cuando, _ in self.poses[1:]] + [p.acaba for p in self.paseos]
        return sum(math.exp(-4.5 * (t - p)) * math.sin(15 * (t - p)) for p in paradas if 0 < t - p < 1.2)

    def parpado(self, t):
        for inicio in self.guinos:
            u = t - inicio
            if 0 <= u < 0.25:                                # medio, cerrado, medio
                return 1.0 if 0.06 <= u < 0.17 else 0.55
        return 0.0


class Escena:
    def __init__(self, archivo):
        archivo = Path(archivo)
        self.datos, self.carpeta = lee_json(archivo), archivo.parent
        self.fps = self.datos.get("fps", 24)
        self.tamano = (1920, 1080)
        self.mundo = (self.datos.get("ancho_mundo", 1920), 1080)
        self.decorados = {None: self._lee_decorado(self.datos["decorado"])}
        for nombre, cambios in self.datos.get("fondos", {}).items():
            self.decorados[nombre] = self._otro_fondo(cambios)
        self.capas = self.decorados[None]
        self.actores = {n: Actor(n, d, self.carpeta) for n, d in self.datos["personajes"].items()}
        self.luz = {**ATARDECER, **self.datos.get("luz", {})}
        self.avisos, self.planos, self.voces, self.efectos, self.pisadas = [], [], [], [], []
        self._ordena_planos()
        self.vineta = _vineta(self.tamano, self.datos.get("vineta", 0.22))
        self.duracion = self.planos[-1]["fin"]
        for actor in self.actores.values():
            actor.prepara(self.duracion)
            for paseo in actor.paseos:
                self.pisadas += [(t, x, actor, pie) for t, pie, x in paseo.pisadas()]
        self.pisadas.sort(key=lambda p: p[0])

    # ---------------------------------------------------------------- guion

    def _ordena_planos(self):
        t = 0.0
        for i, datos in enumerate(self.datos["planos"]):
            plano = dict(datos, inicio=t, voz=None)
            donde = f"plano {i + 1} ({datos.get('id', 'sin nombre')})"
            if "habla" in datos:
                self._actor(datos["habla"], donde)
                voz = self._voz(datos, donde)
                plano["voz_inicio"] = t + datos.get("antes", 0.1)
                plano["voz"] = labios.bocas(datos["texto"], voz, SR, self.fps)
                self.voces.append((plano["voz_inicio"], voz))
                t = plano["voz_inicio"] + len(voz) / SR + datos.get("despues", 0.15)
                t = max(t, plano["inicio"] + datos.get("dura", 0))
            elif "dura" in datos:
                t += datos["dura"]
            else:
                raise SystemExit(f"{donde}: pon \"dura\" (segundos) o \"habla\" y \"texto\"")
            t = plano["fin"] = round(t * self.fps) / self.fps   # siempre fotogramas enteros
            for accion in datos.get("acciones", []):
                self._apunta(accion, plano["inicio"], donde)
            for efecto in datos.get("efectos", []):
                self.efectos.append(dict(efecto, t=plano["inicio"] + efecto.get("t", 0)))
            self.planos.append(plano)
        self._ordena_camara()

    def _lee_decorado(self, datos):
        """Una sola imagen o una lista de capas, de la más lejana a la más cercana."""
        if isinstance(datos, str):
            datos = [{"imagen": datos, "factor": 1}]
        capas = []
        for i, capa in enumerate(datos):
            imagen = lee_imagen(self.carpeta / capa["imagen"], con_alfa=i > 0)
            factor = capa.get("factor", 1)
            # Lo justo para que la capa del fondo cubra toda la pantalla se mueva donde se mueva la cámara.
            justo = max(1920 + (self.mundo[0] - 1920) * min(factor, 1), 1080 * imagen.shape[1] / imagen.shape[0])
            capas.append(dict(imagen=imagen, factor=factor, ancho=capa.get("ancho", justo),
                              x=capa.get("x", self.mundo[0] / 2), y=capa.get("y", 540),
                              espejo=capa.get("espejo", False), desenfoque=capa.get("desenfoque", 0),
                              suelo=capa.get("suelo", False), sombra=capa.get("sombra", False)))
        return capas

    def _otro_fondo(self, cambios):
        """El mismo sitio visto hacia otra parte: "lejos" cambia la capa del fondo, "mas" añade capas y "tono" la oscurece."""
        capas = [dict(c) for c in self.decorados[None]]
        if cambios.get("sin"):
            capas = [c for i, c in enumerate(capas) if i not in cambios["sin"]]
        lejos = cambios.get("lejos", {})
        capas[0].update({c: v for c, v in lejos.items() if c != "amplia"})
        capas[0]["ancho"] *= lejos.get("amplia", 1)
        if "tono" in cambios:
            arriba, abajo = (np.float32(cambios["tono"][k][::-1]) for k in (0, 1))
            u = np.linspace(0, 1, capas[0]["imagen"].shape[0], dtype=np.float32)[:, None, None]
            capas[0]["imagen"] = (capas[0]["imagen"] * (arriba * (1 - u) + abajo * u)).clip(0, 255).astype(np.uint8)
        capas += self._lee_decorado([{"imagen": self.datos["decorado"][0]["imagen"]}] + cambios.get("mas", []))[1:]
        return sorted(capas, key=lambda c: c["factor"])

    def _ordena_camara(self):
        """Cada plano con "camara" empieza una toma. Con solo "mueve", sale de donde estaba la cámara."""
        toma = None
        for i, plano in enumerate(self.planos):
            if toma is None or "camara" in plano or "mueve" in plano or "foto_fija" in plano or "portada" in plano:
                mueve = plano.get("mueve", {"mueve": "acercar", "fuerza": 0.03})
                mueve = [{"mueve": m} if isinstance(m, str) else m for m in (mueve if isinstance(mueve, list) else [mueve])]
                for m in mueve:
                    self._revisa_movimiento(m, f"plano {i + 1} ({plano.get('id', 'sin nombre')})")
                if "camara" in plano or toma is None:
                    base = self._encuadre(plano.get("camara", [960, 540, 1920]))
                else:
                    base = toma.donde(plano["inicio"])
                toma = Toma(plano["inicio"], base, mueve, self._encuadre, self.actores)
            plano["toma"], toma.fin = toma, plano["fin"]

    def _revisa_movimiento(self, m, donde):
        if m.get("mueve") not in MOVIMIENTOS:
            raise SystemExit(f"{donde}: 'mueve' puede ser {', '.join(MOVIMIENTOS)}")
        if m["mueve"] == "panoramica" and "hacia" not in m:
            raise SystemExit(f"{donde}: la panorámica necesita \"hacia\", el encuadre al que llega")
        if m["mueve"] == "seguir":
            self._actor(m.get("quien"), donde)
        if "hacia" in m:
            self._encuadre(m["hacia"])

    def _actor(self, nombre, donde):
        if nombre not in self.actores:
            raise SystemExit(f"{donde}: no existe el personaje '{nombre}'. Hay: {', '.join(self.actores)}")
        return self.actores[nombre]

    def _apunta(self, accion, inicio, donde):
        sobra = set(accion) - ACCIONES
        if sobra:
            raise SystemExit(f"{donde}: no entiendo {', '.join(sorted(sobra))}. Se puede usar: {', '.join(sorted(ACCIONES))}")
        actor, t = self._actor(accion["quien"], donde), inicio + accion.get("t", 0)
        if "pose" in accion:
            actor.dibujo.pose(accion["pose"])                # falla aquí, con un mensaje claro, si no existe
            actor.poses.append((t, accion["pose"]))
        if "mira" in accion:
            if accion["mira"] not in DIRECCIONES and accion["mira"] not in self.actores:
                raise SystemExit(f"{donde}: 'mira' puede ser {', '.join(DIRECCIONES)} o un personaje")
            actor.miradas.append((t, accion["mira"]))
        if "animo" in accion:
            if accion["animo"] not in ANIMOS:
                raise SystemExit(f"{donde}: el ánimo '{accion['animo']}' no existe. Hay: {', '.join(ANIMOS)}")
            actor.animos.append((t, accion["animo"]))
        if "anda_hasta" in accion:
            if not actor.dibujo.piernas:
                raise SystemExit(f"{donde}: {actor.nombre} no puede andar, su JSON no tiene \"piernas\"")
            desde = actor.paseos[-1].estado(1e9)[0] if actor.paseos else actor.x
            actor.paseos.append(Paseo(t, accion["dura"], desde, accion["anda_hasta"], accion["pasos"]))
        if "cabeza" in accion:
            actor.cabezas.append((t, accion["cabeza"]))
        if "cuerpo" in accion:
            actor.cuerpos.append((t, accion["cuerpo"]))
        if "estira" in accion:
            actor.estirones.append((t, accion["estira"]))
        if accion.get("sacude"):
            actor.sacudidas.append(t)
        if "empuja" in accion:
            actor.empujones.append((t, accion["empuja"]))
        if accion.get("parpadea"):
            actor.guinos.append(t)

    def _voz(self, datos, donde):
        archivo = self.carpeta / "voces" / f"{datos['voz']}.wav" if "voz" in datos else None
        if archivo and archivo.exists():
            return lee_voz(archivo) * 10 ** (datos.get("volumen", 0) / 20)
        self.avisos.append(f"{donde}: sin voz grabada, calculo cuánto duraría la frase")
        largo = 0.35 + 0.068 * len(datos["texto"])
        t = np.arange(int(largo * SR)) / SR                  # silencio con "volumen" para que se mueva la boca
        return (1e-4 * np.sin(2 * np.pi * 200 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t))).astype(np.float32)

    # ---------------------------------------------------------------- imagen

    def plano_en(self, t):
        return next((p for p in self.planos if t < p["fin"]), self.planos[-1])

    def _encuadre(self, valor):
        if isinstance(valor, str):
            try:
                valor = self.datos["encuadres"][valor]
            except KeyError:
                raise SystemExit(f"No existe el encuadre '{valor}'. Hay: {', '.join(self.datos.get('encuadres', {}))}")
        return np.array(valor, float)                        # [centro x, centro y, ancho]

    def camara_en(self, plano, t):
        x, y, ancho = plano["toma"].donde(t)
        return Camara(x, y, min(ancho, 1920), self.tamano, self.mundo, plano["toma"].vertigo(t))

    def _decorado(self, lienzo, camara, delante):
        """Las capas con factor mayor que 1 van delante de los muñecos."""
        for capa in self.capas:
            if (capa["factor"] > 1) != delante:
                continue
            borroso = capa["desenfoque"] + (0 if delante else max(0, camara.zoom - 1.3) * 3.2 * (1.15 - capa["factor"]))
            matriz = camara.matriz_de_capa(capa["x"], capa["y"], capa["ancho"], capa["imagen"], capa["factor"], capa["espejo"])
            pega_capa(lienzo, capa["imagen"], matriz, min(borroso, 9))

    def cuadro(self, t):
        """La imagen del instante t, lista para guardar."""
        plano = self.plano_en(t)
        self.capas = self.decorados[plano.get("fondo")]
        if "foto_fija" in plano:
            lienzo = self._foto_fija(plano, t)
        elif "portada" in plano:
            lienzo = self._portada(plano, t)
        else:
            camara = self.camara_en(plano, t)
            lienzo = np.zeros((self.tamano[1], self.tamano[0], 3), np.float32)
            self._decorado(lienzo, camara, delante=False)
            self._sombras_de_arboles(lienzo, camara)
            self._huellas(lienzo, camara, t)
            self._pinta_actores(lienzo, camara, plano, t)
            self._polvo_de_pasos(lienzo, camara, t)
            self._nieve_que_cae(lienzo, camara, t)
            self._vaho(lienzo, camara, t)
            self._decorado(lienzo, camara, delante=True)
            self._nieva(lienzo, camara, t)
            self._barrido(lienzo, camara, plano, t)
            lienzo *= self.vineta
            if plano.get("visor"):
                remate.visor(lienzo, t)
        self._destellos(lienzo, t)
        return lienzo.clip(0, 255).astype(np.uint8)

    def _sombras_de_arboles(self, lienzo, camara):
        """Los árboles también dan sombra: así la nieve tiene luz de atardecer aunque no se vean los pies."""
        for capa in self.capas:
            if capa["sombra"]:
                hoja = np.zeros((*lienzo.shape[:2], 4), np.float32)
                m = camara.matriz_de_capa(capa["x"], capa["y"], capa["ancho"], capa["imagen"], capa["factor"], capa["espejo"])
                alto, ancho = capa["imagen"].shape[:2]
                pega_capa(hoja, capa["imagen"], m)
                tumba_sombra(lienzo, hoja[..., 3], m @ (ancho / 2, alto * 0.965, 1), self.luz, camara.zoom)

    def _barrido(self, lienzo, camara, plano, t):
        """Cuando la cámara va deprisa la imagen se emborrona en esa dirección, como en una cámara de verdad."""
        if not any(m["mueve"] == "panoramica" for m in plano["toma"].movimientos):
            return
        medio = 0.5 / self.fps
        a, b = (plano["toma"].donde(max(plano["toma"].inicio, min(t + d, plano["fin"] - 1e-3))) for d in (-medio, medio))
        corre = abs(b[0] - a[0]) * camara.zoom               # píxeles de pantalla en un fotograma
        if corre > 14:
            largo = int(min(corre * 0.75, 150)) | 1
            lienzo[:] = cv2.blur(lienzo, (largo, 1), borderType=cv2.BORDER_REPLICATE)

    def _destellos(self, lienzo, t):
        for efecto in self.efectos:
            if efecto.get("destello") and 0 <= t - efecto["t"] < 0.45:
                fuerza = (1 - (t - efecto["t"]) / 0.45) ** 2 * efecto["destello"]
                lienzo += (255 - lienzo) * fuerza

    def _pinta_actores(self, lienzo, camara, plano, t):
        """Cada muñeco se dibuja aparte, se ilumina, deja su sombra y se pega."""
        pintados = []
        for actor in sorted(self.actores.values(), key=lambda a: a.suelo):
            muneco = np.zeros((self.tamano[1], self.tamano[0], 4), np.float32)
            self._actua(muneco, camara, actor, plano, t)
            if recuadro(muneco) is not None:
                sombra_en_el_suelo(lienzo, muneco, self.luz, camara, actor.camina(t)[0], actor.suelo,
                                   actor.dibujo.datos.get("ancho_pies", 0.22) * actor.alto)
                ilumina(muneco, self.luz, camara.zoom)
                pintados.append(muneco)
        for muneco in pintados:
            zona = recuadro(muneco)
            lienzo[zona] = lienzo[zona] * (1 - muneco[zona][..., 3:]) + muneco[zona][..., :3]

    def _actua(self, lienzo, camara, actor, plano, t):
        x, sube, pies, balanceo = actor.camina(t)
        pose, estira, cierre, cabeza = actor.postura(t)
        gesto = _gesto(actor.animos, t)
        boca, fuerza = gesto["boca"], 0.0
        if plano["voz"] and plano["habla"] == actor.nombre and t >= plano["voz_inicio"]:
            i = int((t - plano["voz_inicio"]) * self.fps)
            if i < len(plano["voz"]):
                boca, fuerza = plano["voz"][i]
                if boca == "cerrada":
                    boca = "cerrada" if gesto["boca"] == "O" else gesto["boca"]
                if gesto.get("grande", 1) > 1.05:            # gritando no se vocaliza: la boca solo late
                    boca = "A"
                    gesto["grande"] *= 0.88 + 0.12 * min(fuerza * 1.5, 1)
        for ceja in ("ceja", "otra_ceja"):
            if ceja in gesto:
                gesto[ceja] = gesto[ceja][0] + 0.25 * fuerza, gesto[ceja][1] + 0.25 * fuerza
        mirada = self._mirada(actor, x, pose, t)
        # Primero van los ojos; la cabeza llega 4 fotogramas después.
        luego = self._mirada(actor, x, pose, t - 4 / 24)
        sigue = 2.6 * luego[1] * (-1 if actor.dibujo.datos.get("mira_a") == "izquierda" else 1) + 1.6 * luego[0]
        actor.dibujo.dibuja(
            lienzo, camara, x, actor.suelo, actor.alto, pose=pose, boca=boca,
            mirada=mirada, cierre=max(cierre, actor.parpado(t)),
            animo=gesto,
            cabeza=cabeza + sigue + _muelle(actor.cabezas, t) + 1.1 * math.sin(t * 1.1 + actor.fase) + 2.6 * fuerza,
            inclina=actor.alto * (actor.inclina + actor.empuje(t) + _muelle(actor.cuerpos, t) + 0.009 * math.sin(t * 0.9 + actor.fase * 2) + 0.004 * math.sin(t * 2.1 + actor.fase) + 0.006 * fuerza + (0.018 if pies and 0 < t - actor.paseos[-1].empieza and t < actor.paseos[-1].acaba else 0)),
            respira=actor.alto * 0.007 * math.sin(t * 2.4 + actor.fase), estira=estira * (1 + _muelle(actor.estirones, t)),
            pelo=actor.rebote(t), espejo=actor.espejo,
            sube=sube * actor.alto * 0.018, pies=pies, balanceo=balanceo, foto=self._foto_en_mano(plano))

    def _mirada(self, actor, x, pose, t):
        """Las pupilas tardan un poco en llegar: primero los ojos, luego todo lo demás."""
        def hacia(objetivo):
            if objetivo in DIRECCIONES:
                return np.array(DIRECCIONES[objetivo], float)
            otro = self.actores[objetivo]
            suyo = otro.dibujo.ojos_en_el_mundo(otro.camina(t)[0], otro.suelo, otro.alto, otro.postura(t)[0], otro.espejo)
            mio = actor.dibujo.ojos_en_el_mundo(x, actor.suelo, actor.alto, pose, actor.espejo)
            d = np.subtract(suyo, mio)
            return d / max(np.hypot(*d), 1) * 0.85
        i = max([k for k, (cuando, _) in enumerate(actor.miradas) if cuando <= t] or [0])
        ahora = hacia(actor.miradas[i][1])
        if i == 0:
            return tuple(ahora)
        return tuple(mezcla(hacia(actor.miradas[i - 1][1]), ahora, suave((t - actor.miradas[i][0]) / 0.1)))

    # ---------------------------------------------------------------- fotos

    @lru_cache(None)
    def _foto(self, nombre):
        """Retrato hecho con el propio muñeco: pose, cara y encuadre salen de "fotos" en la escena."""
        f = self.datos["fotos"][nombre]
        actor = self.actores[f["de"]]
        ancho, alto = 900, 900
        x, y, ancho_mundo = f["encuadre"]
        camara = Camara(x, y, ancho_mundo, (ancho, alto))
        camara.mundo = self.mundo
        lienzo = np.zeros((alto, ancho, 3), np.float32)
        antes, self.capas = self.capas, self.decorados[f.get("fondo")]
        self._decorado(lienzo, camara, delante=False)
        self.capas = antes
        muneco = np.zeros((alto, ancho, 4), np.float32)
        actor.dibujo.dibuja(muneco, camara, actor.x, actor.suelo, actor.alto, pose=f["pose"], boca=f["boca"],
                            cierre=f["cierre"], mirada=tuple(f.get("mirada", (0, 0))), cabeza=f.get("cabeza", 0),
                            animo=dict(ANIMOS[f.get("animo", "normal")], parpado=0), espejo=actor.espejo)
        sombra_en_el_suelo(lienzo, muneco, self.luz, camara, actor.x, actor.suelo, actor.dibujo.datos.get("ancho_pies", 0.22) * actor.alto)
        ilumina(muneco, self.luz, camara.zoom)
        lienzo[:] = lienzo * (1 - muneco[..., 3:]) + muneco[..., :3]
        # Aspecto de foto instantánea: negros levantados, algo cálida y con las esquinas oscuras.
        lienzo = (lienzo * 0.95 + np.float32([8, 12, 18])) * _vineta((ancho, alto), 0.35)
        return lienzo.clip(0, 255)

    def _foto_en_mano(self, plano):
        nombre = plano.get("foto_en_mano", self.datos.get("foto_en_mano"))
        return self._foto(nombre) if nombre else None

    def _foto_fija(self, plano, t):
        """La foto a toda pantalla, con su marco blanco, sobre el decorado desenfocado."""
        u = t - plano["inicio"]
        lienzo = np.zeros((self.tamano[1], self.tamano[0], 3), np.float32)
        medio = self.mundo[0] / 2
        self._decorado(lienzo, Camara(medio, 540, 1500, self.tamano, self.mundo), delante=False)
        lienzo = cv2.GaussianBlur(lienzo, (0, 0), 14) * 0.72
        acerca = 1.0
        for m in plano["toma"].movimientos:
            if m["mueve"] == "acercar":
                acerca += m.get("fuerza", 0.10) * suave(u / (plano["fin"] - plano["inicio"]))
        foto, marco, pie = self._foto(plano["foto_fija"]), 46, 150
        lado = foto.shape[0]
        papel = np.full((lado + marco + pie, lado + marco * 2, 3), color("#FBF8F0"), np.float32)
        papel[marco:marco + lado, marco:marco + lado] = foto
        alto, ancho = papel.shape[:2]
        escala = 0.86 * (1 + 0.12 * math.exp(-9 * u) * math.cos(14 * u)) * acerca
        giro = -3.5 - 5 * math.exp(-8 * u) * math.cos(12 * u)
        matriz = cv2.getRotationMatrix2D((ancho / 2, alto / 2), giro, escala)
        matriz[:, 2] += (960 - ancho / 2, 540 - alto / 2)
        esquinas = np.array([[0, 0, 1], [ancho, 0, 1], [ancho, alto, 1], [0, alto, 1]], float) @ matriz.T
        mancha(lienzo, esquinas + (10, 22), (60, 40, 30), 0.45, 16)
        capa = cv2.warpAffine(cv2.GaussianBlur(papel, (0, 0), 0.6), matriz, self.tamano, flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REPLICATE)
        forma = np.zeros(self.tamano[::-1], np.uint8)
        cv2.fillPoly(forma, [np.int32(esquinas * 16)], 255, cv2.LINE_AA, 4)
        funde(lienzo, capa, forma.astype(np.float32) / 255)
        return lienzo

    def _portada(self, plano, t):
        """La última foto convertida en portada de revista."""
        p = plano["portada"]
        if not hasattr(self, "_revista"):
            self._revista = remate.revista(self._foto(p["foto"]), p)
        fondo = np.zeros((self.tamano[1], self.tamano[0], 3), np.float32)
        self._decorado(fondo, Camara(self.mundo[0] / 2, 540, 1500, self.tamano, self.mundo), delante=False)
        fondo = cv2.GaussianBlur(fondo, (0, 0), 18) * 0.62
        lienzo = remate.cae_revista(fondo, self._revista, t - plano["inicio"], plano["fin"] - plano["inicio"])
        self._nieva(lienzo, Camara(self.mundo[0] / 2, 540, 1500, self.tamano, self.mundo), t)
        return lienzo

    # ---------------------------------------------------------------- nieve

    def _huellas(self, lienzo, camara, t):
        for cuando, x, actor, pie in self.pisadas:
            if cuando > t:
                break
            escala = actor.alto / actor.dibujo.alto
            sx, sy = camara.punto(x + (1 if pie else -1) * actor.dibujo.piernas["separacion"] / 2 * escala,
                                  actor.suelo - (actor.dibujo.piernas.get("fondo", 8) * escala if pie else 0))
            z = camara.zoom
            mancha(lienzo, ovalo(sx + 8 * z, sy + 1 * z, 21 * z, 6 * z), (196, 164, 140), 0.75, 1.2 * z)

    def _polvo_de_pasos(self, lienzo, camara, t):
        for cuando, x, actor, pie in self.pisadas:
            u = (t - cuando) / 0.35
            if not 0 <= u < 1:
                continue
            azar = random.Random(cuando)
            for _ in range(6):
                lado, alto = azar.uniform(-1, 1), azar.uniform(0.4, 1)
                sx, sy = camara.punto(x + 10 + lado * 34 * u, actor.suelo - alto * 26 * math.sin(math.pi * u * 0.8))
                radio = azar.uniform(2.5, 5) * (1 - u) * camara.zoom
                mancha(lienzo, ovalo(sx, sy, radio, radio, 14), (255, 246, 240), 0.55, 1.0 * camara.zoom)

    def _nieve_que_cae(self, lienzo, camara, t):
        """Al sacudirse, la nieve que llevaba en el gorro y en los hombros sale volando."""
        for actor in self.actores.values():
            for inicio in actor.sacudidas:
                u = t - inicio
                if not 0 <= u < 1.3:
                    continue
                azar = random.Random(inicio)
                for _ in range(46):
                    lado, sube = azar.choice((-1, 1)) * azar.uniform(0.42, 1), azar.uniform(90, 420)   # nunca por delante de la cara
                    x = actor.camina(t)[0] + lado * actor.alto * 0.24 + lado * 260 * azar.uniform(0.3, 1) * u
                    y = actor.suelo - actor.alto * (1.0 - 0.32 * abs(lado)) - sube * u + 900 * u * u
                    sx, sy = camara.punto(x, y)
                    radio = azar.uniform(3, 11) * (1 - 0.45 * u) * camara.zoom
                    mancha(lienzo, ovalo(sx, sy, radio, radio * 0.85, 14), (255, 250, 246), 0.95, 0.9 * camara.zoom)

    def _vaho(self, lienzo, camara, t):
        """El aliento de quien habla: una nubecita cada poco, que sube y se deshace."""
        if not self.datos.get("vaho", True):
            return
        for plano in self.planos:
            if not plano["voz"] or not plano["voz_inicio"] < t < plano["voz_inicio"] + len(plano["voz"]) / self.fps + 1.2:
                continue
            actor = self.actores[plano["habla"]]
            for k in range(0, len(plano["voz"]), 7):
                nace, fuerza = plano["voz_inicio"] + k / self.fps, plano["voz"][k][1]
                u = (t - nace) / 1.1
                if not 0 < u < 1 or fuerza < 0.15:
                    continue
                azar = random.Random(nace)
                x, y = actor.dibujo.boca_en_el_mundo(actor.camina(nace)[0], actor.suelo, actor.alto, actor.postura(nace)[0], actor.espejo)
                hacia = 1 if actor.dibujo.datos.get("mira_a", "derecha") == "derecha" else -1
                for _ in range(3):
                    sx, sy = camara.punto(x + hacia * (22 + (70 + 30 * azar.random()) * u ** 0.7), y - 6 - (34 + 30 * azar.random()) * u)
                    radio = (7 + 26 * u) * (0.7 + 0.6 * azar.random()) * camara.zoom * actor.alto / 700
                    mancha(lienzo, ovalo(sx, sy, radio, radio * 0.8, 24), (255, 246, 240), 0.20 * (1 - u) * min(1, u * 6), radio * 0.45)

    def _nieva(self, lienzo, camara, t):
        ancho, alto = self.tamano
        capa = np.zeros((alto // 2, ancho // 2), np.uint8)
        azar = random.Random(7)
        for _ in range(self.datos.get("nieve", 0)):
            cerca = azar.random() ** 2                       # la mayoría, lejos
            x = azar.random() * ancho + (18 + 60 * cerca) * t + 22 * math.sin(t * (0.6 + cerca) + azar.random() * 6)
            y = azar.random() * alto + (60 + 170 * cerca) * t
            x -= camara.izquierda * camara.zoom * (0.2 + 0.5 * cerca)
            radio = (1.6 + 5 * cerca) * (0.8 + 0.2 * camara.zoom)
            cv2.circle(capa, (int(x % ancho * 8), int(y % alto * 8)), int(radio * 8), 255, -1, cv2.LINE_AA, 4)
        capa = cv2.resize(cv2.GaussianBlur(capa, (0, 0), 1.0), (ancho, alto)).astype(np.float32) / 255
        funde(lienzo, (255, 253, 250), capa * 0.85)


def _vineta(tamano, fuerza):
    """Oscurece un poco las esquinas: lleva la vista al centro."""
    ancho, alto = tamano
    x, y = np.linspace(-1, 1, ancho, dtype=np.float32), np.linspace(-1, 1, alto, dtype=np.float32)[:, None]
    r = np.clip((x * x + y * y) / 2, 0, 1) ** 1.4 * fuerza
    return 1 - np.dstack([r * 0.7, r * 0.95, r])             # el azul aguanta más: sombra fría


def _muelle(lista, t):
    """Va al último valor pedido pasándose un poco, como hace un cuerpo de verdad."""
    i = max(k for k, (cuando, _) in enumerate(lista) if cuando <= t)
    cuando, valor = lista[i]
    if not i:
        return valor
    u = t - cuando
    return valor + (lista[i - 1][1] - valor) * math.exp(-8 * u) * math.cos(10 * u)


def _gesto(animos, t):
    """El ánimo de ahora; los primeros fotogramas, a medio camino desde el anterior."""
    i = max(k for k, (cuando, _) in enumerate(animos) if cuando <= t)
    ahora = ANIMOS[animos[i][1]]
    u = suave((t - animos[i][0]) / 0.14)
    if not i or u >= 1:
        return dict(ahora)
    antes = ANIMOS[animos[i - 1][1]]
    otra = lambda a: a.get("otra_ceja", a["ceja"])
    medio = lambda a, b: tuple(mezcla(x, y, u) for x, y in zip(a, b))
    return dict(ceja=medio(antes["ceja"], ahora["ceja"]), otra_ceja=medio(otra(antes), otra(ahora)),
                parpado=mezcla(antes["parpado"], ahora["parpado"], u), boca=ahora["boca"],
                grande=mezcla(antes.get("grande", 1), ahora.get("grande", 1), u), ojo=mezcla(antes.get("ojo", 1), ahora.get("ojo", 1), u))
