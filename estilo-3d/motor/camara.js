// La camara. Un encuadre dice a que se mira y desde donde; un movimiento lo cambia con el tiempo.
// Encuadre: { "a": "tila.cara", "lado": grados alrededor (0 = de frente al decorado), "sube": grados de altura, "lejos": metros, "lente": grados de vision }
import { suave, mezcla, ruido } from './forma.js';
const G = Math.PI / 180, lerpA = (a, b, k) => a + ((((b - a) % 360) + 540) % 360 - 180) * k;
/** curva de camara: sale y llega despacio. "ritmo": "igual" va a velocidad constante; "llega" frena al final */
export const RITMOS = { suave: k => k * k * k * (k * (k * 6 - 15) + 10), igual: k => k, llega: k => 1 - Math.pow(1 - k, 3), sale: k => k * k * k };
/** Cada movimiento recibe (c: camara actual, k: avance 0..1, m: lo escrito en el guion, x: ayudas) y cambia c. */
export const MOVIMIENTOS = {
  quieta() {},
  /** viaja a otro encuadre ("hacia") o se acerca una "fuerza" (0.1 = un 10 %) */
  acercar(c, k, m, x) { m.hacia ? viaja(c, x.encuadre(m.hacia), k) : c.lejos *= 1 - (m.fuerza ?? .12) * k; },
  alejar(c, k, m, x) { m.hacia ? viaja(c, x.encuadre(m.hacia), k) : c.lejos *= 1 + (m.fuerza ?? .15) * k; },
  panoramica(c, k, m, x) { m.hacia ? viaja(c, x.encuadre(m.hacia), k) : c.dx += (m.fuerza ?? .35) * k; },
  /** golpe: entra en dos decimas, se pasa un poco y se queda. Para sustos y sorpresas. */
  golpe(c, k, m, x, u) { if (u <= 0) return; const q = u < .18 ? suave(0, .18, u) : 1 + .09 * Math.exp(-9 * (u - .18)) * Math.sin(22 * (u - .18)); m.hacia ? viaja(c, x.encuadre(m.hacia), q) : c.lejos *= 1 - (m.fuerza ?? .4) * q; },
  temblor(c, k, m, x, u) { if (u <= 0) return; const f = (m.fuerza ?? 1) * .02 * Math.exp(-5 * u); c.dx += f * Math.sin(u * 71); c.dy += f * Math.sin(u * 93 + 1); c.giro += f * 20 * Math.sin(u * 57); },
  /** orbita: da la vuelta alrededor de lo que mira. Para descubrir algo que estaba detras. */
  orbita(c, k, m) { c.lado += (m.grados ?? 180) * k; c.sube += (m.sube ?? 0) * k; },
  /** tiempo bala: el mundo se para y la camara gira. El reloj lo para el guion; aqui solo se gira. */
  tiempo_bala(c, k, m) { c.lado += (m.grados ?? 300) * k; c.sube += (m.sube ?? 0) * Math.sin(k * Math.PI); c.lejos *= 1 + (m.abre ?? .15) * Math.sin(k * Math.PI); },
  /** dron: llega volando desde lejos y desde arriba, ladeandose en la curva, y frena en el encuadre. */
  dron(c, k, m) { const r = 1 - k, a = (m.desde ?? 60), h = m.alto ?? 16; c.lejos += a * Math.pow(r, 1.6); c.py += h * Math.pow(r, 1.5) + (m.valle ?? 0) * Math.sin(k * Math.PI); c.lado += (m.curva ?? 70) * r * r; c.giro += (m.ladea ?? 14) * Math.sin(Math.min(1, k * 1.05) * Math.PI) * -Math.sign(m.curva ?? 1); c.lente += 8 * r; },
  /** espiral: gira y sube a la vez, abriendose o cerrandose. Para alguien que se embala. */
  espiral(c, k, m) { c.lado += 360 * (m.vueltas ?? 1) * k; c.sube += (m.sube ?? 30) * k; c.lejos *= mezcla(1, m.cierra ?? .8, k); },
  /** vertigo: el personaje mide lo mismo y el fondo se le echa encima (o se le va). Para cuando se queda helado. */
  vertigo(c, k, m) { const l = c.lente, n = mezcla(l, m.lente ?? 62, k); c.lejos *= Math.tan(l * G / 2) / Math.tan(n * G / 2); c.lente = n; },
  /** grua: la camara y lo que mira suben (o bajan) en vertical. Para ensenar lo grande que es algo. */
  grua(c, k, m, x) { if (m.hacia) return viaja(c, x.encuadre(m.hacia), k); c.py += (m.metros ?? 2) * k; c.my += (m.metros ?? 2) * (m.sigue ?? .9) * k; },
  /** seguir: va al lado del personaje con su propia inercia */
  seguir(c, k, m, x) { const p = x.donde(m.quien || x.primero); c.mx = p[0] + (m.delante ?? 0); c.mz = p[2]; },
  /** mano: camara al hombro */
  mano(c, k, m, x, u) { const f = (m.fuerza ?? 1); c.dx += f * .02 * (ruido(u * 1.1, 3) - .5); c.dy += f * .02 * (ruido(u * 1.3, 9) - .5); c.giro += f * .8 * (ruido(u * .9, 14) - .5); }
};
function viaja(c, d, k) { for (const n of ['mx', 'my', 'mz', 'sube', 'lejos', 'lente', 'apertura', 'cerca', 'px', 'py']) c[n] = mezcla(c[n], d[n], k); c.lado = lerpA(c.lado, d.lado, k); }
/** encuadre del guion -> camara completa. x.punto(nombre) da [x,y,z] */
export function encuadre(e, x) { const p = Array.isArray(e.a) ? e.a : x.punto(e.a || 'dos'), o = e.mueve || [0, 0, 0]; return { mx: p[0] + o[0], my: p[1] + o[1], mz: p[2] + o[2], lado: e.lado ?? 0, sube: e.sube ?? 4, lejos: e.lejos ?? 4, lente: e.lente ?? 32, apertura: e.apertura ?? .32, giro: e.giro ?? 0, cerca: /cara/.test(e.a) ? (/tila/.test(e.a) ? .16 : .32) : 0, px: 0, py: 0, dx: 0, dy: 0 }; }
export function aplica(c, L, t, dura, x) { for (const m of L) { const u = t - (m.t ?? 0), k = Math.min(1, Math.max(0, u / (m.tarda ?? Math.max(dura - (m.t ?? 0), .1)))), f = MOVIMIENTOS[m.mueve]; if (!f) throw new Error('No conozco el movimiento "' + m.mueve + '". Hay: ' + Object.keys(MOVIMIENTOS).join(', ')); f(c, (RITMOS[m.ritmo] || RITMOS.suave)(k), m, x, u); } return c; }
/** a posicion y direccion, sin meterse bajo la nieve */
export function coloca(c, suelo) { const a = c.lado * G, e = c.sube * G, h = Math.cos(e) * c.lejos, p = [c.mx + Math.sin(a) * h + c.px, c.my + Math.sin(e) * c.lejos + c.py, c.mz + Math.cos(a) * h]; const s = suelo(p[0], p[2]) + .16; if (p[1] < s) p[1] = s; const m = [c.mx + c.dx * c.lejos, c.my + c.dy * c.lejos, c.mz]; return { pos: p, mira: m, lente: c.lente, giro: c.giro * G, dist: Math.hypot(p[0] - m[0], p[1] - m[1], p[2] - m[2]) }; }
