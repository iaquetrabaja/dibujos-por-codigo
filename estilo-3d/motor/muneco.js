// Lo comun a todos los munecos: cara, manos, postura y piezas de ropa.
import * as T from './three.module.min.js';
import { V, bola, junta, tramo, malla, suave, mezcla } from './forma.js';
import { BOCAS } from './cara.js';
/** cinta cosida: puntos y normales -> tira con grosor (correas, asas) */
export function cinta(P, N, w, g, n = 48) {
  const C = new T.CatmullRomCurve3(P), M = new T.CatmullRomCurve3(N), p = [], uv = [], I = [], K = 10; for (let i = 0; i <= n; i++) { const o = C.getPoint(i / n), t = C.getTangent(i / n), m = M.getPoint(i / n), s = t.clone().cross(m).normalize(), a = s.clone().cross(t).normalize(); for (let j = 0; j <= K; j++) { const e = j / K * Math.PI * 2, x = Math.sign(Math.cos(e)) * Math.pow(Math.abs(Math.cos(e)), .45) * w / 2, y = Math.sign(Math.sin(e)) * Math.pow(Math.abs(Math.sin(e)), .6) * g; const q = o.clone().addScaledVector(s, x).addScaledVector(a, y); p.push(q.x, q.y, q.z); uv.push(j / K, i / n * 6); if (i < n && j < K) { const k = i * (K + 1) + j; I.push(k, k + 1, k + K + 1, k + 1, k + K + 2, k + K + 1); } } }
  const G = new T.BufferGeometry(); G.setAttribute('position', new T.Float32BufferAttribute(p, 3)); G.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); G.setIndex(I); G.computeVertexNormals(); return G;
}
/** rosca de punto con canales (bufanda, puno, vuelta de gorro) */
export function rosca(R, r, { canales = 0, hondo = .1, rep = [10, 2], n = 180, m = 28, forma = null } = {}) { const G = new T.TorusGeometry(R, r, m, n), p = G.attributes.position, u = G.attributes.uv; for (let i = 0; i < p.count; i++) { const a = u.getX(i) * Math.PI * 2, b = u.getY(i) * Math.PI * 2, k = 1 + hondo * (canales ? Math.cos(a * canales) : 0) + .04 * Math.sin(a * 5 + b * 2), c = Math.cos(b) * r * k, s = Math.sin(b) * r * k; let q = [Math.cos(a) * (R + c), s, Math.sin(a) * (R + c)]; if (forma) q = forma(...q, a, b); p.setXYZ(i, ...q); u.setXY(i, u.getX(i) * rep[0], u.getY(i) * rep[1]); } const ix = G.index.array; for (let i = 0; i < ix.length; i += 3) { const t = ix[i]; ix[i] = ix[i + 1]; ix[i + 1] = t; } G.computeVertexNormals(); return G; }
export function funde(L) { const k = ['position', 'normal', 'uv', 'color'].filter(a => L.every(g => g.attributes[a])), G = new T.BufferGeometry(), I = []; let o = 0; for (const g of L) { const ix = g.index ? g.index.array : [...Array(g.attributes.position.count).keys()]; for (const i of ix) I.push(i + o); o += g.attributes.position.count; } for (const a of k) { const n = L[0].attributes[a].itemSize, A = new Float32Array(o * n); let q = 0; for (const g of L) { A.set(g.attributes[a].array, q); q += g.attributes[a].array.length; } G.setAttribute(a, new T.BufferAttribute(A, n)); } G.setIndex(new T.Uint32BufferAttribute(I, 1)); return G; }
/** mano de dedos gordos. s=1 izquierda, -1 derecha. Anade sus huesos a la definicion y devuelve su volumen. */
export function mano(def, s, padre, o, t, { sep = 1, largo = 1, n = 3 } = {}) {
  const L = s > 0 ? 'I' : 'D', F = [bola(o[0], o[1] - .52 * t, o[2], .30 * t, .56 * t, .46 * t)], H = [padre];
  for (let i = 0; i < n; i++) { const z = o[2] + (n === 1 ? 0 : (i / (n - 1) - .5) * -.66 * t * sep), y = o[1] - .92 * t, l = (.42 - .05 * Math.abs(i - 1)) * t * largo, a = `dedo${i}a${L}`, b = `dedo${i}b${L}`, z2 = z + (z - o[2]) * .25, z3 = z + (z - o[2]) * .4; def[a] = [padre, o[0], y, z, o[0], y - l, z2, .17 * t]; def[b] = [a, o[0], y - l, z2, o[0] - s * .04 * t, y - 1.9 * l, z3, .16 * t]; F.push(tramo([o[0], y + .1 * t, z], [o[0], y - l, z2], .18 * t, .172 * t), tramo([o[0], y - l, z2], [o[0] - s * .04 * t, y - 1.9 * l, z3], .172 * t, .15 * t)); H.push(a, b); }
  const p = [o[0] - s * .06 * t, o[1] - .4 * t, o[2] + .34 * t], q = [o[0] - s * .14 * t, o[1] - .74 * t, o[2] + .62 * t], r = [o[0] - s * .16 * t, o[1] - 1.12 * t, o[2] + .7 * t]; def['pulgara' + L] = [padre, ...p, ...q, .17 * t]; def['pulgarb' + L] = ['pulgara' + L, ...q, ...r, .15 * t]; F.push(tramo(p, q, .19 * t, .17 * t), tramo(q, r, .17 * t, .14 * t)); H.push('pulgara' + L, 'pulgarb' + L);
  return { F: junta(.1 * t, ...F), H };
}
// animo -> [sube cejas, gira cejas, parpado, parpado de abajo, ladea parpado, gesto de boca, boca en silencio]
export const ANIMOS = { grito: [.75, -.42, 0, 0, 0, -.35, 'grito'], normal: [0, 0, 0, 0, 0, .15, 'cerrada'], alegre: [.25, .1, .08, .3, 0, .9, 'cerrada'], sorpresa: [1, .1, 0, 0, 0, -.1, 'O'], enfado: [-.45, -.5, .34, .15, -.28, -.7, 'cerrada'], culpa: [.55, .5, .2, 0, .22, -.35, 'cerrada'], orgullo: [.45, .05, .42, .12, 0, .8, 'cerrada'], duda: [.35, .28, .16, .1, 0, -.15, 'cerrada'] };
export class Muneco {
  constructor(nombre) { this.nombre = nombre; this.animo = ANIMOS.normal.slice(0, 6); }
  get raiz() { return this.e.raiz; }
  /** c: {mira:[x,y], cierre, animo:'x' o lista, boca:'A' o lista, asim} */
  cara({ mira = [0, 0], cierre = 0, abre = 1, animo = 'normal', boca = null, asim = 0, pupila = 1 } = {}) {
    const a = typeof animo === 'string' ? ANIMOS[animo] : animo, b = Array.isArray(boca) ? boca : BOCAS[boca || (typeof animo === 'string' ? ANIMOS[animo][6] : 'cerrada')];
    this.ojos.forEach((o, i) => { const s = i ? 1 : -1; o.scale.setScalar(abre); o.pon(mira, Math.min(1, a[2] + (1 - a[2]) * cierre), a[3], -a[4] * s); }); this.cejas.forEach((c, i) => { const s = i ? 1 : -1; c.pon((a[0] + asim * s * .8) * this.t.ceja, -a[1] * s + asim * .2); }); this.bocaM.pon(b, a[5], asim);
  }
  /** cierra los dedos: 0 abiertos, 1 puno. L: 'I' o 'D' */
  dedos(L, k, pulgar = k) { const s = L === 'I' ? 1 : -1, h = this.e.h; for (let i = 0; i < 3; i++) { h[`dedo${i}a${L}`]?.rotation.set(0, 0, -s * k * 1.25); h[`dedo${i}b${L}`]?.rotation.set(0, 0, -s * k * 1.45); } h['pulgara' + L].rotation.set(pulgar * .5, 0, -s * pulgar * .7); h['pulgarb' + L].rotation.set(pulgar * .5, 0, -s * pulgar * .5); }
}
