// Drawing on the HyperFrames seek protocol. Each frame is drawn many times and averaged:
// clean edges, area-light shadows, sky occlusion and real motion blur all come out of that.
import * as T from "./vendor/three.min.js";
import { virtualWorld, realWorld, inVirtual } from "./world.js";
import { seg, smooth } from "./lib.js";

const root = document.querySelector('[data-composition-id="main"]'), canvas = document.getElementById("world");
const W = Number(root.dataset.width), HH = Number(root.dataset.height);
const N = Math.max(1, Math.round(Number(window.__hyperframes?.getVariables?.().samples) || 24));
const native = Math.random; let st = 7; Math.random = () => { st = (st * 16807) % 2147483647; return st / 2147483647; };

const R = new T.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
R.setPixelRatio(1); R.setSize(W, HH, false); R.shadowMap.enabled = true; R.shadowMap.type = T.PCFShadowMap; R.toneMapping = T.NoToneMapping; R.autoClear = true;
const rt = (type, o = {}) => new T.WebGLRenderTarget(W, HH, { type, colorSpace: T.LinearSRGBColorSpace, ...o });
const one = rt(T.HalfFloatType, { samples: 4 }), accR = rt(T.FloatType, { depthBuffer: false, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
const accV = rt(T.HalfFloatType, { depthBuffer: false, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, anisotropy: 8 });
const vs = "varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }";
const addQ = new T.FullScreenQuad(new T.ShaderMaterial({ uniforms: { m: { value: one.texture }, w: { value: 1 } }, vertexShader: vs, fragmentShader: "varying vec2 v; uniform sampler2D m; uniform float w; void main(){ gl_FragColor = vec4(min(texture2D(m, v).rgb, vec3(8.)) * w, w); }", blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, depthTest: false, depthWrite: false, transparent: true }));
const outQ = new T.FullScreenQuad(new T.ShaderMaterial({ uniforms: { m: { value: null }, e: { value: 1 } }, vertexShader: vs, depthTest: false, depthWrite: false, fragmentShader: `
varying vec2 v; uniform sampler2D m; uniform float e;
vec3 neutral(vec3 c){ float x=min(c.r,min(c.g,c.b)); float o=x<.08?x-6.25*x*x:.04; c-=o; float p=max(c.r,max(c.g,c.b)); if(p<.76) return c; float d=.24; float n=1.-d*d/(p+d-.76); c*=n/p; float g=1.-1./(.15*(p-n)+1.); return mix(c,vec3(n),g); }
void main(){ vec3 c = neutral(texture2D(m, v).rgb * e); vec2 q = v - .5; c *= 1. - .2 * dot(q, q);
 c = mix(c * 12.92, 1.055 * pow(max(c, 0.), vec3(1./2.4)) - .055, step(.0031308, c)); float h = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); gl_FragColor = vec4(c + (h - .5) * 2.2 / 255., 1.); }` }));

const pm = new T.PMREMGenerator(R), env = pm.fromScene(new T.RoomEnvironment(), 0.04).texture;
const vw = virtualWorld(env), rw = realWorld(env, accV.texture, vw); Math.random = native;

function accumulate(world, t, n, target) {
  R.setRenderTarget(target); R.setClearColor(0, 0); R.clear();
  for (let i = 0; i < n; i++) {
    world.pose(t + 1e-4 + ((i + 0.5) / n) * (0.5 / 30), i, n);
    const u = ((i * 0.754877666) % 1) - 0.5, w = ((i * 0.569840291) % 1) - 0.5;
    world.camera.setViewOffset(W, HH, u, w, W, HH);
    R.setRenderTarget(one); R.autoClear = true; R.render(world.scene, world.camera); world.camera.clearViewOffset();
    addQ.material.uniforms.w.value = 1 / n; R.autoClear = false; R.setRenderTarget(target); addQ.render(R); R.autoClear = true;
  }
  if (target.texture.generateMipmaps) { R.setRenderTarget(target); R.setRenderTarget(null); }
}

// Labels that stay on 3D objects
const labels = [["l-cam", "cam", 26.0, 29.6, 0, -62], ["l-pol", "pol", 26.5, 29.6, -172, 88], ["l-mot", "mot", 27.05, 29.6, 150, -120]].map(([id, a, t0, t1, dx, dy]) => ({ el: document.getElementById(id), line: document.getElementById(id + "-line"), a, t0, t1, dx, dy }));
function placeLabels(t) {
  for (const L of labels) {
    const k = seg(t, L.t0, L.t0 + 0.2) * (1 - seg(t, L.t1, L.t1 + 0.15)); L.el.style.opacity = L.line.style.opacity = k; if (!k) continue;
    if (!L.fix) L.fix = {}; const p = rw.anchors[L.a].clone().project(rw.camera), x = (p.x * 0.5 + 0.5) * W, y = (0.5 - p.y * 0.5) * HH;
    L.el.style.transform = `translate(${x + L.dx}px, ${y + L.dy}px) translate(-50%, -50%)`;
    const ex = x + L.dx * 0.55, ey = y + L.dy * 0.62; for (const [q, w] of [["x1", x], ["y1", y], ["x2", ex], ["y2", ey]]) L.line.setAttribute(q, w);
  }
}
const px = new Uint8Array(4), wait = () => { const g = R.getContext(); R.setRenderTarget(null); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); };
let shown = null;
function draw(t) {
  if (t === shown) return;
  if (inVirtual(t + 1e-4)) { accumulate(vw, t, N, accV); outQ.material.uniforms.m.value = accV.texture; }
  else { const near = (t > 6 && t < 7) || (t > 23 && t < 24.2) || (t > 32.7 && t < 33.6) || (t > 35.7 && t < 36.7); accumulate(vw, t, near ? N : Math.max(4, N >> 2), accV); accumulate(rw, t, N, accR); outQ.material.uniforms.m.value = accR.texture; }
  R.setRenderTarget(null); outQ.render(R); placeLabels(t); wait(); shown = t;
}
async function setup() {
  await Promise.all([R.compileAsync(vw.scene, vw.camera), R.compileAsync(rw.scene, rw.camera)]);
  draw(0); shown = null; draw(8); shown = null;
}
const ready = setup();
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {}; window.__hf.buildReady.world = ready;
let queue = ready;
window.addEventListener("hf-seek", (e) => { const t = e.detail.time; queue = queue.catch(() => {}).then(() => ready).then(() => draw(t)); e.detail.waitUntil(queue); });
