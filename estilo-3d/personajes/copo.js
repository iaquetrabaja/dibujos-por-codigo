// Copo: un muneco de nieve. Es el personaje mas sencillo; copialo para hacer el tuyo.
// Medidas en metros. Mira hacia z+. La x positiva es su izquierda (I) y la negativa su derecha (D).
import * as T from '../motor/three.module.min.js';
import { V, bola, tramo, junta, espejo, malla, col, suave } from '../motor/forma.js';
import { Esqueleto } from '../motor/esqueleto.js';
import { piel, lana, liso } from '../motor/telas.js';
import { ojo, boca, ceja } from '../motor/cara.js';
import { Muneco, mano, rosca } from '../motor/muneco.js';

export function crea() {
  const m = new Muneco('copo');

  // 1. LOS HUESOS. nombre: [de quien cuelga, donde empieza (x, y, z), donde acaba (x, y, z), grosor]
  const huesos = {
    cadera: [null, 0, .44, 0, 0, .62, 0, .34],
    torso: ['cadera', 0, .66, 0, 0, .98, 0, .27],
    cabeza: ['torso', 0, 1.10, 0, 0, 1.42, 0, .25],
  };
  for (const [L, s] of [['I', 1], ['D', -1]]) {
    huesos['brazo' + L] = ['torso', s * .22, .98, 0, s * .38, .80, 0, .05];
    huesos['antebrazo' + L] = ['brazo' + L, s * .38, .80, 0, s * .45, .58, .04, .05];
    huesos['mano' + L] = ['antebrazo' + L, s * .45, .58, .04, s * .46, .48, .05, .07];
    huesos['muslo' + L] = ['cadera', s * .15, .30, 0, s * .15, .18, .02, .1];
    huesos['pierna' + L] = ['muslo' + L, s * .15, .18, .02, s * .15, .06, 0, .1];
    huesos['pie' + L] = ['pierna' + L, s * .15, .06, 0, s * .15, .05, .12, .1];
  }
  const manoI = mano(huesos, 1, 'manoI', [.45, .57, .04], .15);
  const manoD = mano(huesos, -1, 'manoD', [-.45, .57, .04], .15);
  const e = m.e = new Esqueleto(huesos);

  // 2. EL CUERPO. Bolas que se funden entre si; el primer numero de junta() es cuanto se funden.
  const cuerpo = junta(.06, bola(0, .44, 0, .35, .32, .33), bola(0, .86, 0, .265, .25, .25));
  const cabeza = bola(0, 1.27, 0, .245, .235, .235);
  const nieve = col('#f7f4ff'), sombra = col('#b9b6e6');
  const tono = (x, y, z) => nieve.clone().lerp(sombra, .6 * suave(.5, .1, y));   // mas azul abajo
  // malla(volumen, caja que lo encierra, tamano del grano): con el grano mas pequeno, mas fino y mas lento
  e.viste(malla(cuerpo, [-.42, .05, -.42, .42, 1.2, .42], .016, tono), piel('#fff'), ['cadera', 'torso']);
  e.viste(malla(cabeza, [-.3, .98, -.3, .3, 1.55, .3], .011, tono), piel('#fff'), ['cabeza']);

  // 3. BRAZOS Y PIES. Dos palos, dos guantes y dos bolas.
  const madera = liso('#6b4630', .9), guante = liso('#1f8a8c', .95);
  for (const [L, s, g] of [['I', 1, manoI], ['D', -1, manoD]]) {
    const palo = junta(.02, tramo([s * .20, 1.0, 0], [s * .38, .80, 0], .026, .023), tramo([s * .38, .80, 0], [s * .45, .58, .04], .023, .02));
    e.viste(malla(palo, [Math.min(s * .15, s * .5), .5, -.06, Math.max(s * .15, s * .5), 1.06, .1], .008), madera, ['brazo' + L, 'antebrazo' + L]);
    e.viste(malla(g.F, [Math.min(s * .32, s * .58), .28, -.1, Math.max(s * .32, s * .58), .64, .22], .007), guante, g.H, 7);
    const pie = bola(s * .15, .07, .05, .12, .08, .17);
    e.viste(malla(pie, [s * .15 - .15, -.03, -.15, s * .15 + .15, .18, .25], .012, tono), piel('#fff'), ['pierna' + L, 'pie' + L]);
  }

  // 4. LA CARA. Ojos, cejas y boca se pegan a la cabeza; el guion ya sabe moverlos.
  const parpado = piel('#dcd8f5'); parpado.vertexColors = false;
  m.ojos = [-1, 1].map(s => { const o = ojo({ r: .066, piel: parpado, pup: .27, plano: .6 }); o.position.set(s * .082, 1.33, .20); o.rotation.y = s * .2; return e.cuelga(o, 'cabeza'); });
  m.cejas = [-1, 1].map(s => {
    const c = ceja(cabeza, { x: s * .085, y: 1.415, w: .09, g: .011, color: '#4a3327', arco: .2 }), y = c.position.y - huesos.cabeza[2];
    e.cuelga(c, 'cabeza'); c.pon = (sube, gira) => { c.position.y = y + sube; c.rotation.z = gira; }; return c;
  });
  m.t = { ceja: .03 };                                   // cuanto suben las cejas
  m.bocaM = e.cuelga(boca(cabeza, { y: 1.175, w: .22, h: .15 }), 'cabeza');
  const zanahoria = new T.Mesh(new T.ConeGeometry(.032, .19, 20), liso('#f07a22', .7));
  zanahoria.rotation.x = Math.PI / 2; zanahoria.position.set(0, 1.255, .31); e.cuelga(zanahoria, 'cabeza');

  // 5. LA ROPA. Piezas sueltas colgadas de un hueso.
  const bufanda = new T.Mesh(rosca(.175, .055, { rep: [12, 2] }), lana('#d93a34')); bufanda.position.set(0, 1.07, 0); e.cuelga(bufanda, 'torso');
  for (const y of [.94, .82]) { const b = new T.Mesh(new T.SphereGeometry(.024, 16, 12), liso('#2b2430', .5)); b.position.set(0, y, .25); e.cuelga(b, 'torso'); }
  const cubo = new T.Group(), chapa = liso('#f2b01e', .45); chapa.side = T.DoubleSide;
  cubo.add(new T.Mesh(new T.CylinderGeometry(.13, .175, .22, 48), chapa));
  const borde = new T.Mesh(new T.TorusGeometry(.177, .012, 12, 64), chapa); borde.rotation.x = Math.PI / 2; borde.position.y = -.11; cubo.add(borde);
  cubo.position.set(.05, 1.55, -.03); cubo.rotation.set(-.1, 0, -.2); e.cuelga(cubo, 'cabeza');

  // 6. LAS POSTURAS. Cada mano: donde esta (x, y, z), hacia donde van los dedos (x, y, z),
  //    hacia donde mira el pulgar (x, y, z), cuanto se cierran los dedos y cuanto el pulgar (de 0 a 1).
  const abajo = s => [s * .47, .60, .10, 0, -1, .2, -s * .4, 0, 1, .3, .3];
  const quieto = { torso: [0, 0, 0], cadera: [0, 0, 0], cabeza: [0, 0, 0], hombros: [0, 0], viva: 0 };
  m.posturas = {
    reposo: { ...quieto, manoI: abajo(1), manoD: abajo(-1) },
    saluda: { ...quieto, manoI: abajo(1), manoD: [-.50, 1.20, .14, -.1, 1, .1, .8, .1, .3, 0, .1], torso: [0, 0, .05], cabeza: [0, 0, -.08], viva: 1 },
    explica: { ...quieto, manoI: [.42, .86, .28, .5, .3, .8, 0, 1, 0, .1, .1], manoD: [-.42, .86, .28, -.5, .3, .8, 0, 1, 0, .1, .1], torso: [.05, 0, 0], viva: .8 },
    se_mira: { ...quieto, manoI: [.40, .74, .22, .3, -.4, .8, 0, 1, 0, .1, .1], manoD: [-.40, .74, .22, -.3, -.4, .8, 0, 1, 0, .1, .1], torso: [.10, 0, 0], cabeza: [.12, 0, .06] },
  };

  // 7. LOS AJUSTES. Altura del tobillo, hacia donde se dobla el codo, cuanto gira la cabeza y medidas para la camara.
  m.tobillo = .06; m.codo = [.6, -.5, -.6]; m.giraCabeza = [.9, .5];
  m.medidas = { alto: 1.68, ojosY: 1.33, hombro: .98 };
  return m;
}
