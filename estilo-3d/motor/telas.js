// Materiales: lana, tela, cuero, piel y pelo. El relieve se dibuja aqui mismo, sin imagenes de fuera.
import * as T from './three.module.min.js';
import { azar, nubes, ruido } from './forma.js';
/** relojes y luz comunes a todos los materiales */
export const U = { uReloj: { value: 0 }, uViento: { value: 0 }, uSolDir: { value: new T.Vector3(-.75, .3, -.6).normalize() }, uSolCol: { value: new T.Color('#ff9d4e') }, uNiebla: { value: new T.Color('#a08fd6') }, uNieblaSol: { value: new T.Color('#ffb072') }, uNieblaD: { value: .0019 } };

// Niebla de profundidad que se calienta hacia el sol
T.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vMundo;\n#endif';
T.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n vFogDepth=-mvPosition.z; vMundo=(inverse(viewMatrix)*mvPosition).xyz;\n#endif';
T.ShaderChunk.fog_pars_fragment = '#ifdef USE_FOG\n uniform vec3 fogColor; uniform float fogDensity; varying float vFogDepth; varying vec3 vMundo; uniform vec3 uSolDir,uNiebla,uNieblaSol; uniform float uNieblaD;\n#endif';
T.ShaderChunk.fog_fragment = '#ifdef USE_FOG\n { vec3 dv=normalize(vMundo-cameraPosition); float q=pow(max(dot(normalize(vec3(dv.x,0.,dv.z)),normalize(vec3(uSolDir.x,0.,uSolDir.z)))*.5+.5,0.),3.); float al=exp(-max(vMundo.y,0.)*.012); float f=1.-exp(-vFogDepth*uNieblaD*al); gl_FragColor.rgb=mix(gl_FragColor.rgb,mix(uNiebla,uNieblaSol,q),clamp(f,0.,.94)); }\n#endif';

const lienzo = (n, f) => { const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), d = g.createImageData(n, n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const v = Math.max(0, Math.min(255, f(x / n, y / n) * 255)); d.data.set([v, v, v, 255], (y * n + x) * 4); } g.putImageData(d, 0, 0); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4; return t; };
const cic = (x, y, f, p) => { const a = f(x * p, y * p), b = f((x - 1) * p, y * p), c = f(x * p, (y - 1) * p), d = f((x - 1) * p, (y - 1) * p); return (a * (1 - x) + b * x) * (1 - y) + (c * (1 - x) + d * x) * y; };
let _r; export function relieves() {
  if (_r) return _r; const S = Math.sin, PI = Math.PI;
  return _r = {
    punto: lienzo(256, (x, y) => { const u = x * 4 % 1, w = Math.abs(u - .5) * 2, v = (y * 6 + w * .75) % 1; const h = Math.sqrt(Math.max(0, 1 - Math.pow((v - .5) * 2, 2))); return h * (.35 + .65 * S(PI * Math.min(1, w * 1.05 + .02))) * .9 + .1 * ruido(x * 90, y * 90); }),
    tela: lienzo(512, (x, y) => { const a = x * 64 % 1, b = y * 64 % 1, k = (Math.floor(x * 64) + Math.floor(y * 64)) % 2; return .42 + .2 * (k ? S(PI * a) : S(PI * b)) + .34 * cic(x, y, (p, q) => nubes(p, q, 3, 4), 7); }),
    cuero: lienzo(512, (x, y) => { let v = cic(x, y, (p, q) => { const n = nubes(p, q, 8, 4); return 1 - Math.pow(Math.abs(n - .5) * 2, .5); }, 16); return 1 - v * .8; }),
    piel: lienzo(256, (x, y) => .5 + .5 * (cic(x, y, (p, q) => nubes(p, q, 1, 3), 26) - .5)),
    nieve: lienzo(512, (x, y) => cic(x, y, (p, q) => nubes(p, q, 5, 6), 9))
  };
}
/** Anade a un material: relieve por tres lados, contraluz del sol y (en el pelo) viento. */
export function viste(m, { rel = null, esc = 8, fuerza = 1, contra = .5, viento = 0, color2 = '', huellas = false, mechon = false } = {}) {
  m.fog = true; m.userData.u = { uLag: { value: new T.Vector3() }, uGiroLag: { value: 0 } }; m.onBeforeCompile = s => { Object.assign(s.uniforms, m.userData.u);
    for (const k in U) s.uniforms[k] = U[k]; if (rel) s.uniforms.uRel = { value: relieves()[rel] };
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vRep,vRepN; ${viento ? 'attribute float aS; uniform float uViento; uniform vec3 uLag; uniform float uGiroLag;' : ''}`).replace('#include <begin_vertex>', '#include <begin_vertex>\nvRep=position; vRepN=normal;');
    if (viento) s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `{ float w=aS*aS*${viento.toFixed(4)}; transformed+=w*vec3(sin(uViento*2.3+position.x*5.+position.y*3.)+.7,.35*sin(uViento*3.1+position.y*7.),.8*sin(uViento*1.9+position.z*6.+position.y*2.)); transformed+=aS*aS*(uLag+uGiroLag*vec3(transformed.z,0.,-transformed.x)); }\n#include <project_vertex>`);
    if (huellas) s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aH; attribute vec3 aN; uniform float uReloj; float pisado;').replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\npisado=smoothstep(aH.z-.02,aH.z+.07,uReloj); objectNormal=mix(objectNormal,aN,pisado);').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y+=aH.x*pisado; vColor.rgb*=1.+aH.y*pisado;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vRep,vRepN; ${m.fog ? '' : 'uniform vec3 uSolDir;'} uniform vec3 uSolCol; ${rel ? `uniform sampler2D uRel; float relieve(vec3 p){ vec3 w=pow(abs(vRepN),vec3(4.)); w/=w.x+w.y+w.z; return texture2D(uRel,p.zy).r*w.x+texture2D(uRel,p.xz).r*w.y+texture2D(uRel,p.xy).r*w.z; }` : ''}`);
    if (rel) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n{ vec3 q=vRep*${esc.toFixed(2)}; float h=relieve(q); vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition); vec2 dh=vec2(relieve(q+dFdx(q))-h,relieve(q+dFdy(q))-h)*${(fuerza * .01).toFixed(5)}; vec3 r1=cross(sy,normal),r2=cross(normal,sx); float de=dot(sx,r1); vec3 gr=sign(de)*(dh.x*r1+dh.y*r2); normal=normalize(abs(de)*normal-gr); diffuseColor.rgb*=.82+.36*h; }`);
    if (color2) s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + color2);
    // un mechon visto por detras se ilumina igual que por delante: manda la piel de la que nace
    if (mechon) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');
    s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `{ vec3 vv=normalize(vViewPosition),ls=normalize((viewMatrix*vec4(uSolDir,0.)).xyz); float bo=pow(1.-clamp(dot(normal,vv),0.,1.),3.),de=clamp(dot(-vv,ls)*.5+.5,0.,1.),la=clamp(dot(normal,ls)*.6+.4,0.,1.); outgoingLight+=diffuseColor.rgb*uSolCol*bo*de*la*${(contra * 5).toFixed(3)}; }\n#include <opaque_fragment>`);
  }; m.customProgramCacheKey = () => JSON.stringify([rel, esc, fuerza, contra, viento, color2, huellas, mechon]); return m;
}
const est = (c, r, o = {}) => new T.MeshStandardMaterial({ color: c, roughness: r, ...o });
export const lana = (c, o = {}) => { const m = new T.MeshPhysicalMaterial({ color: c, roughness: .95, sheen: .6, sheenRoughness: .6, sheenColor: new T.Color(c).lerp(new T.Color('#fff'), .3), bumpMap: relieves().punto, bumpScale: o.relieve ?? 2.6 }); return viste(m, { contra: .7 }); };
export const tela = (c, o = {}) => viste(new T.MeshPhysicalMaterial({ color: c, roughness: .85, sheen: .35, sheenRoughness: .5, sheenColor: new T.Color('#ffd9a8'), vertexColors: !!o.vertice, map: o.mapa || null }), { rel: 'tela', esc: o.esc ?? 5, fuerza: o.fuerza ?? 1.2, contra: .5 });
export const cuero = (c, o = {}) => viste(est(c, .55, { vertexColors: !!o.vertice }), { rel: 'cuero', esc: 6, fuerza: .8, contra: .35 });
export const piel = (c, o = {}) => viste(new T.MeshPhysicalMaterial({ color: c, roughness: .58, sheen: .4, sheenRoughness: .4, sheenColor: new T.Color('#ff9a7a'), vertexColors: true }), { rel: 'piel', esc: 5, fuerza: .28, contra: .75 });
export const pelo = (o = {}) => viste(new T.MeshStandardMaterial({ color: '#fff', roughness: .8, vertexColors: true, side: T.DoubleSide }), { contra: o.contra ?? .8, viento: o.viento ?? .014, mechon: true });
export const liso = (c, r = .4, o = {}) => viste(est(c, r, o), { contra: .3 });
