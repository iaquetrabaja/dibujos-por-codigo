// Luz de tarde para una escena de dibujo: sombras de hojas de un arbol que no se ve, fondo desenfocado y aire calido.
// Se aplica encima de la escena ya dibujada, leyendo la profundidad: vale para cualquier escena sin tocar sus materiales.
// Idea de las hojas fuera de cuadro y del foco: https://x.com/KanaWorks_AI/status/2138845191582908785
import * as T from './three.module.min.js';
export class Luz {
  constructor(R, { hojas = .55, tam = .30, foco = true, color = '#5a4a9c' } = {}) {
    this.R = R; this.o = { hojas, tam, foco, color }; this.e = new T.Scene(); this.k = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.m = new T.ShaderMaterial({ depthTest: false, uniforms: { c: { value: null }, d: { value: null }, px: { value: new T.Vector2() }, inv: { value: new T.Matrix4() }, luz: { value: new T.Vector3() }, t: { value: 0 }, hojas: { value: hojas }, tam: { value: tam }, zf: { value: 2 }, des: { value: foco ? 1 : 0 }, near: { value: .05 }, far: { value: 80 }, col: { value: new T.Color(color) } },
      vertexShader: `varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
      fragmentShader: `uniform sampler2D c, d; uniform vec2 px; uniform mat4 inv; uniform vec3 luz, col; uniform float t, hojas, tam, zf, des, near, far; varying vec2 u;
      float az(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float ru(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(az(i), az(i+vec2(1,0)), f.x), mix(az(i+vec2(0,1)), az(i+1.), f.x), f.y); }
      float prof(vec2 v){ float z = texture2D(d, v).x; return near*far / (far - z*(far-near)); }
      // una capa de hojas: en cada casilla, una hoja con punta, girada y meciendose
      float capa(vec2 p, float s){ vec2 g = floor(p); float r = 9.; for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++){ vec2 q = g + vec2(i,j); float h = az(q+s);
        if (ru(q*.21+s*3.) < .56 || h < .12) continue; vec2 o = q + .5 + .32*vec2(az(q+s+7.)-.5, az(q+s+13.)-.5)*2.; float a = h*6.283 + .28*sin(t*1.5 + h*6. + q.x*.5); vec2 v = p - o; v = mat2(cos(a), -sin(a), sin(a), cos(a))*v;
        float l = .50 + .14*h, y = clamp((v.x + l)/(2.*l), 0., 1.), an = .25*pow(sin(3.1416*pow(y, .75)), .9); r = min(r, max(abs(v.y) - an, abs(v.x) - l)); } return r; }
      void main(){ float z = prof(u); vec3 o = texture2D(c, u).rgb;
        if (des > .5) { float ra = clamp((z - zf - .55) / 3.4, 0., 1.) * 9.; if (ra > .4) { vec3 s = o; float n = 1., gi = az(gl_FragCoord.xy)*6.283; for (int i=0;i<90;i++){ float a = float(i)*2.39996 + gi, r = sqrt((float(i)+.5)/90.)*ra; vec2 v = u + vec2(cos(a), sin(a))*r*px*1.0; float zz = prof(v), w = smoothstep(zf+.35, zf+.9, zz); s += texture2D(c, v).rgb*w; n += w; } o = s/n; } }
        vec4 w = inv * vec4(u*2.-1., texture2D(d, u).x*2.-1., 1.); vec3 p = w.xyz / w.w;
        if (z < far*.5) { vec3 a = normalize(cross(luz, vec3(0,1,0))), b = cross(a, luz); vec2 q = vec2(dot(p,a), dot(p,b)) + .035*vec2(sin(t*.9), sin(t*1.25+1.));
          float e = min(capa(q/tam, 1.), capa(q/tam*.78 + 3.7, 5.)), bo = .05 + .022*max(0., z - zf), lej = 1. - smoothstep(zf + 5., zf + 9., z); float k = 1. - smoothstep(-bo, bo, e); vec3 so = o * mix(vec3(1.), col*1.55, .62); o = mix(o, so, k*hojas*lej); }
        float h = u.y*.6 + (1.-u.x)*.4; o *= mix(vec3(.93,.90,1.0), vec3(1.05,1.02,.95), h); o = 1. - (1.-o)*(1.-vec3(1.,.72,.38)*.22*pow(clamp(h,0.,1.), 3.)); gl_FragColor = vec4(o, 1.); }` });
    this.e.add(new T.Mesh(new T.PlaneGeometry(2, 2), this.m));
  }
  pinta(E, K, t, zf, luz) { const R = this.R, s = R.getDrawingBufferSize(new T.Vector2()), w = s.x, h = s.y, U = this.m.uniforms;
    if (!this.b || this.b.width !== w || this.b.height !== h) { this.b = new T.WebGLRenderTarget(w, h, { samples: 4 }); this.b.depthTexture = new T.DepthTexture(w, h, T.UnsignedIntType); }
    R.setRenderTarget(this.b); R.clear(); R.render(E, K); R.setRenderTarget(null); K.updateMatrixWorld(); U.c.value = this.b.texture; U.d.value = this.b.depthTexture; U.px.value.set(2.2*h/1080/w, 2.2/1080); U.inv.value.copy(K.matrixWorld).multiply(K.projectionMatrixInverse); U.luz.value.copy(luz); U.t.value = t; U.zf.value = zf; U.near.value = K.near; U.far.value = K.far; R.render(this.e, this.k); }
}
