// Esqueleto: huesos con nombre, pesos automaticos y brazos y piernas que alcanzan un punto (IK de dos huesos).
import * as T from './three.module.min.js';
import { V } from './forma.js';
const q1 = new T.Quaternion(), q2 = new T.Quaternion(), m1 = new T.Matrix4();
const base = (d, polo) => { const x = d.clone().normalize(), z = x.clone().cross(polo).normalize(), y = z.clone().cross(x); return new T.Quaternion().setFromRotationMatrix(m1.makeBasis(x, y, z)); };
export class Esqueleto {
  /** def: {nombre: [padre|null, x, y, z, finX, finY, finZ, radio]} en metros, con el muneco de pie mirando a z+ */
  constructor(def) {
    this.raiz = new T.Group(); this.h = {}; this.def = def; this.nombres = Object.keys(def);
    for (const n of this.nombres) { const [p, x, y, z] = def[n], b = new T.Bone(); b.name = n; this.h[n] = b; const q = p ? def[p] : [0, 0, 0, 0]; b.position.set(x - q[1], y - q[2], z - q[3]); b.userData.p0 = b.position.clone(); (p ? this.h[p] : this.raiz).add(b); }
    this.raiz.updateMatrixWorld(true); this.sk = new T.Skeleton(this.nombres.map(n => this.h[n]));
  }
  reposo() { for (const n of this.nombres) { this.h[n].quaternion.identity(); this.h[n].position.copy(this.h[n].userData.p0); this.h[n].scale.set(1, 1, 1); } }
  pesos(x, y, z, H, k = 5) {
    const L = H.map(n => { const [, ax, ay, az, bx, by, bz, r = .1] = this.def[n], dx = bx - ax, dy = by - ay, dz = bz - az, h = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy + (z - az) * dz) / (dx * dx + dy * dy + dz * dz + 1e-9))); return [this.nombres.indexOf(n), Math.pow(Math.max(.02, Math.hypot(x - ax - dx * h, y - ay - dy * h, z - az - dz * h) / r), -k)]; }).sort((a, b) => b[1] - a[1]).slice(0, 4);
    while (L.length < 4) L.push([0, 0]); const s = L.reduce((a, b) => a + b[1], 0); return L.map(([i, w]) => [i, w / s]);
  }
  /** une una malla al esqueleto. H: huesos que la mueven; raices: (opcional) punto del que cuelga cada vertice, para el pelo */
  viste(G, mat, H, k = 5, raices = null) {
    const p = G.attributes.position, n = p.count, I = new Uint16Array(n * 4), W = new Float32Array(n * 4); let ux, uy, uz, L;
    for (let i = 0; i < n; i++) { const [x, y, z] = raices ? [raices[i * 3], raices[i * 3 + 1], raices[i * 3 + 2]] : [p.getX(i), p.getY(i), p.getZ(i)]; if (x !== ux || y !== uy || z !== uz) { L = this.pesos(x, y, z, H, k); ux = x; uy = y; uz = z; } for (let j = 0; j < 4; j++) { I[i * 4 + j] = L[j][0]; W[i * 4 + j] = L[j][1]; } }
    G.setAttribute('skinIndex', new T.BufferAttribute(I, 4)); G.setAttribute('skinWeight', new T.BufferAttribute(W, 4));
    const m = new T.SkinnedMesh(G, mat); m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.bind(this.sk, new T.Matrix4()); this.raiz.add(m); m.matrixAutoUpdate = true; this.mallas = (this.mallas || []).concat(m); return m;
  }
  /** cuelga un objeto rigido de un hueso, dando sus coordenadas en reposo */
  cuelga(o, n) { const d = this.def[n]; o.position.x -= d[1]; o.position.y -= d[2]; o.position.z -= d[3]; this.h[n].add(o); o.traverse(m => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } }); return o; }
  mundoQ(n) { return this.h[n].getWorldQuaternion(new T.Quaternion()); }
  gira(n, x = 0, y = 0, z = 0) { this.h[n].quaternion.setFromEuler(new T.Euler(x, y, z, 'YXZ')); }
  /** a, b: huesos (brazo, antebrazo); c: mano. meta y polo en coordenadas del muneco. */
  alcanza(a, b, c, meta, polo, qMano = null) {
    const D = this.def, P = n => V(D[n][1], D[n][2], D[n][3]), A0 = P(a), B0 = P(b), C0 = P(c); this.raiz.updateMatrixWorld(true); const inv = this.raiz.matrixWorld.clone().invert(), A = this.h[a].getWorldPosition(V(0, 0, 0)).applyMatrix4(inv);
    const l1 = A0.distanceTo(B0), l2 = B0.distanceTo(C0), v = meta.clone().sub(A), d = Math.min(Math.max(v.length(), Math.abs(l1 - l2) + .01), l1 + l2 - .002); v.normalize(); const ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), pp = polo.clone().sub(v.clone().multiplyScalar(polo.dot(v))).normalize();
    const codo = A.clone().addScaledVector(v, l1 * ca).addScaledVector(pp, l1 * Math.sqrt(Math.max(0, 1 - ca * ca))), fin = A.clone().addScaledVector(v, d), v0 = C0.clone().sub(A0).normalize(), k0 = B0.clone().sub(A0), polo0 = k0.addScaledVector(v0, -k0.dot(v0)); if (polo0.length() < .01) polo0.copy(polo); polo0.normalize();
    const pon = (n, d0, d1) => { const W = base(d1, pp).multiply(base(d0, polo0).invert()); this._pon(n, W); };
    pon(a, B0.clone().sub(A0), codo.clone().sub(A)); pon(b, C0.clone().sub(B0), fin.clone().sub(codo)); if (qMano) this._pon(c, qMano);
  }
  /** giro de una mano: hacia donde van los dedos y hacia donde queda el pulgar */
  orienta(dedos, pulgar) { const d = V(...dedos).normalize(), p = V(...pulgar); return base(d, p).multiply(base(V(0, -1, 0), V(0, 0, 1)).invert()); }
  _pon(n, qMuneco) { const h = this.h[n]; h.parent.updateWorldMatrix(true, false); this.raiz.getWorldQuaternion(q1); h.parent.getWorldQuaternion(q2); h.quaternion.copy(q2.invert().multiply(q1).multiply(qMuneco)); h.updateMatrixWorld(true); }
}
