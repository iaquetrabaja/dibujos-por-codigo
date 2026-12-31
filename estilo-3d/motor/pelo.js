// Pelo por mechones: miles de hojas curvas que nacen de la piel y se mueven con el esqueleto y el viento.
import * as T from './three.module.min.js';
import { azar, ruido } from './forma.js';
/** G: malla de la piel. o: {n, largo(x,y,z,N)->m, ancho, peina(x,y,z,N)->Vector3, color(x,y,z,s,r)->Color, cae, seed}. Devuelve {geo, raices} */
export function mechones(G, o) {
  const R = azar(o.seed || 7), p = G.attributes.position, nn = G.attributes.normal, ix = G.index.array, nt = ix.length / 3, ac = new Float32Array(nt), a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(); let s = 0;
  for (let i = 0; i < nt; i++) { a.fromBufferAttribute(p, ix[i * 3]); b.fromBufferAttribute(p, ix[i * 3 + 1]); c.fromBufferAttribute(p, ix[i * 3 + 2]); s += b.sub(a).cross(c.sub(a)).length() / 2; ac[i] = s; }
  const P = [], N = [], C = [], S = [], I = [], Q = [], F = 4, q = new T.Vector3(), n = new T.Vector3(), l = new T.Vector3(), r = new T.Vector3(), m = new T.Vector3(), nr = new T.Vector3();
  for (let i = 0; i < o.n; i++) {
    const x = R() * s; let lo = 0, hi = nt - 1; while (lo < hi) { const k = lo + hi >> 1; ac[k] < x ? lo = k + 1 : hi = k; }
    let u = R(), v = R(); if (u + v > 1) { u = 1 - u; v = 1 - v; } const w = 1 - u - v, A = ix[lo * 3], B = ix[lo * 3 + 1], D = ix[lo * 3 + 2];
    q.set(0, 0, 0).addScaledVector(a.fromBufferAttribute(p, A), w).addScaledVector(b.fromBufferAttribute(p, B), u).addScaledVector(c.fromBufferAttribute(p, D), v); n.set(0, 0, 0).addScaledVector(a.fromBufferAttribute(nn, A), w).addScaledVector(b.fromBufferAttribute(nn, B), u).addScaledVector(c.fromBufferAttribute(nn, D), v).normalize();
    let L = o.largo(q.x, q.y, q.z, n); if (L <= .002) continue; const gr = ruido(q.x * 9 + 40, q.y * 6 + 7, q.z * 9 + 3); L *= .62 + .55 * gr + .3 * R(); l.copy(o.peina(q.x, q.y, q.z, n)); l.addScaledVector(n, -l.dot(n)).normalize(); r.crossVectors(l, n).normalize();
    l.addScaledVector(r, (gr - .5) * .9 + (R() - .5) * .35).addScaledVector(n, (o.alza || .42) * (.7 + .6 * R())).normalize(); r.crossVectors(l, n).normalize(); const an = o.ancho * (.7 + .7 * R()), k0 = P.length / 3, rr = R(), cae = (o.cae ?? .3) * L;
    for (let f = 0; f <= F; f++) {
      const t = f / F, g = an * (f === F ? 0 : (t < .3 ? .75 + t : 1.05 * Math.pow(1 - (t - .3) / .7, .75))); m.copy(q).addScaledVector(l, L * t).addScaledVector(n, -.004); m.y -= cae * t * t;
      const cc = o.color(q.x, q.y, q.z, t, rr, gr); for (const e of f === F ? [0] : [-1, 0, 1]) { P.push(m.x + r.x * g * e + n.x * (e ? 0 : g * .55), m.y + r.y * g * e + n.y * (e ? 0 : g * .55), m.z + r.z * g * e + n.z * (e ? 0 : g * .55)); nr.copy(n).addScaledVector(r, e * .55).addScaledVector(l, .25 * t).normalize(); N.push(nr.x, nr.y, nr.z); C.push(cc.r, cc.g, cc.b); S.push(t); Q.push(q.x, q.y, q.z); }
    }
    for (let f = 0; f < F; f++) { const k = k0 + f * 3; if (f < F - 1) I.push(k, k + 3, k + 1, k + 1, k + 3, k + 4, k + 1, k + 4, k + 2, k + 2, k + 4, k + 5); else I.push(k, k + 3, k + 1, k + 1, k + 3, k + 2); }
  }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); g.setAttribute('aS', new T.Float32BufferAttribute(S, 1)); g.setIndex(new T.Uint32BufferAttribute(I, 1)); return { geo: g, raices: Q };
}
