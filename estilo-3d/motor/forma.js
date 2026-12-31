// Modelado por codigo: se describen volumenes con formulas de distancia, se funden y salen mallas suaves.
import * as T from './three.module.min.js';
export const V = (x, y, z) => new T.Vector3(x, y, z);
export const mezcla = (a, b, k) => a + (b - a) * k;
export const suave = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export function azar(s = 1) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const hh = (x, y, z) => { let h = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 1274126177) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
export function ruido(x, y, z = 0) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = (v) => v * v * (3 - 2 * v), u = f(x - i), v = f(y - j), w = f(z - k), L = mezcla;
  return L(L(L(hh(i, j, k), hh(i + 1, j, k), u), L(hh(i, j + 1, k), hh(i + 1, j + 1, k), u), v), L(L(hh(i, j, k + 1), hh(i + 1, j, k + 1), u), L(hh(i, j + 1, k + 1), hh(i + 1, j + 1, k + 1), u), v), w);
}
export function nubes(x, y, z = 0, o = 5) { let s = 0, a = .5, t = 0; for (let i = 0; i < o; i++) { s += a * ruido(x, y, z); t += a; a *= .5; x = x * 2.03 + 17; y = y * 2.03 + 5; z = z * 2.03 + 9; } return s / t; }

// --- volumenes: cada uno es una funcion (x,y,z) -> distancia
export const bola = (cx, cy, cz, rx, ry = rx, rz = rx) => { const m = Math.min(rx, ry, rz); return (x, y, z) => { x -= cx; y -= cy; z -= cz; const a = Math.hypot(x / rx, y / ry, z / rz), b = Math.hypot(x / (rx * rx), y / (ry * ry), z / (rz * rz)); return b < 1e-6 ? -m : a * (a - 1) / b; }; };
export const tramo = (a, b, r1, r2 = r1) => { const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], q = dx * dx + dy * dy + dz * dz; return (x, y, z) => { x -= a[0]; y -= a[1]; z -= a[2]; const h = Math.min(1, Math.max(0, (x * dx + y * dy + z * dz) / q)); return Math.hypot(x - dx * h, y - dy * h, z - dz * h) - (r1 + (r2 - r1) * h); }; };
export const caja = (cx, cy, cz, sx, sy, sz, r) => (x, y, z) => { x = Math.abs(x - cx) - sx + r; y = Math.abs(y - cy) - sy + r; z = Math.abs(z - cz) - sz + r; return Math.hypot(Math.max(x, 0), Math.max(y, 0), Math.max(z, 0)) + Math.min(Math.max(x, y, z), 0) - r; };
export const junta = (k, ...F) => (x, y, z) => { let d = F[0](x, y, z); for (let i = 1; i < F.length; i++) { const e = F[i](x, y, z), h = Math.max(k - Math.abs(d - e), 0) / k; d = Math.min(d, e) - h * h * k * .25; } return d; };
export const quita = (k, A, B) => (x, y, z) => { const d = A(x, y, z), e = -B(x, y, z), h = Math.max(k - Math.abs(d - e), 0) / k; return Math.max(d, e) + h * h * k * .25; };
export const espejo = (F) => (x, y, z) => F(Math.abs(x), y, z);
export const mas = (F, g) => (x, y, z) => F(x, y, z) + g(x, y, z);

/** Convierte un volumen en malla (redes de superficie) con normales exactas. caja: [x0,y0,z0,x1,y1,z1]; c: tamano de celda. */
export function malla(F, B, c, color = null) {
  const n = [0, 1, 2].map(i => Math.ceil((B[i + 3] - B[i]) / c) + 1), [nx, ny, nz] = n, D = new Float32Array(nx * ny * nz), id = (i, j, k) => i + nx * (j + ny * k), Q = 8, dq = c * Q * .87 * 1.35;
  for (let k = 0; k < nz; k += Q) for (let j = 0; j < ny; j += Q) for (let i = 0; i < nx; i += Q) {
    const d = F(B[0] + (i + Q / 2) * c, B[1] + (j + Q / 2) * c, B[2] + (k + Q / 2) * c), lejos = Math.abs(d) > dq;
    for (let kk = k; kk < Math.min(nz, k + Q); kk++) for (let jj = j; jj < Math.min(ny, j + Q); jj++) for (let ii = i; ii < Math.min(nx, i + Q); ii++) D[id(ii, jj, kk)] = lejos ? d : F(B[0] + ii * c, B[1] + jj * c, B[2] + kk * c);
  }
  const P = [], I = [], M = new Int32Array(nx * ny * nz).fill(-1), E = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const o = id(i, j, k), g = [D[o], D[o + 1], D[o + nx], D[o + nx + 1], D[o + nx * ny], D[o + nx * ny + 1], D[o + nx * ny + nx], D[o + nx * ny + nx + 1]]; let m = 0; for (let q = 0; q < 8; q++) if (g[q] < 0) m++;
    if (!m || m === 8) continue; let x = 0, y = 0, z = 0, t = 0;
    for (const [a, b] of E) if (g[a] < 0 !== g[b] < 0) { const s = g[a] / (g[a] - g[b]); x += (a & 1) + s * ((b & 1) - (a & 1)); y += (a >> 1 & 1) + s * ((b >> 1 & 1) - (a >> 1 & 1)); z += (a >> 2) + s * ((b >> 2) - (a >> 2)); t++; }
    M[o] = P.length / 3; P.push(B[0] + (i + x / t) * c, B[1] + (j + y / t) * c, B[2] + (k + z / t) * c);
  }
  const cara = (a, b, c_, d, f) => { if (a < 0 || b < 0 || c_ < 0 || d < 0) return; f ? I.push(a, b, c_, a, c_, d) : I.push(a, c_, b, a, d, c_); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const o = id(i, j, k), s = D[o] < 0;
    if (s !== D[o + 1] < 0) cara(M[id(i, j - 1, k - 1)], M[id(i, j, k - 1)], M[o], M[id(i, j - 1, k)], s);
    if (s !== D[o + nx] < 0) cara(M[id(i - 1, j, k - 1)], M[id(i - 1, j, k)], M[o], M[id(i, j, k - 1)], s);
    if (s !== D[o + nx * ny] < 0) cara(M[id(i - 1, j - 1, k)], M[id(i, j - 1, k)], M[o], M[id(i - 1, j, k)], s);
  }
  const N = new Float32Array(P.length), e = c * .5, G = new T.BufferGeometry();
  for (let i = 0; i < P.length; i += 3) { const [x, y, z] = [P[i], P[i + 1], P[i + 2]]; let a = F(x + e, y, z) - F(x - e, y, z), b = F(x, y + e, z) - F(x, y - e, z), d = F(x, y, z + e) - F(x, y, z - e); const l = Math.hypot(a, b, d) || 1; N[i] = a / l; N[i + 1] = b / l; N[i + 2] = d / l; }
  G.setAttribute('position', new T.Float32BufferAttribute(P, 3)); G.setAttribute('normal', new T.BufferAttribute(N, 3)); G.setIndex(P.length / 3 > 65535 ? new T.Uint32BufferAttribute(I, 1) : new T.Uint16BufferAttribute(I, 1));
  if (color) pinta(G, color); G.computeBoundingSphere(); return G;
}
/** color(x,y,z,nx,ny,nz) -> THREE.Color, por vertice */
export function pinta(G, color) { const p = G.attributes.position, n = G.attributes.normal, C = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const c = color(p.getX(i), p.getY(i), p.getZ(i), n.getX(i), n.getY(i), n.getZ(i)); C[i * 3] = c.r; C[i * 3 + 1] = c.g; C[i * 3 + 2] = c.b; } G.setAttribute('color', new T.BufferAttribute(C, 3)); return G; }
/** punto de la superficie visto desde delante (z+): sirve para pegar bocas, botones o bolsillos */
export function delante(F, x, y, z0 = 1) { let z = z0; for (let i = 0; i < 80; i++) { const d = F(x, y, z); if (d < 4e-4) break; z -= d * .8; if (z < -2) return null; } return z; }
export const col = (h) => new T.Color(h);
