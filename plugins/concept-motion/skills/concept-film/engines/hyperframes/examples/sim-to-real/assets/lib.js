// Maths, the robot's shape, inverse kinematics and falling boxes. All of it is a pure function of time.
import * as T from "./vendor/three.min.js";
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const smooth = (x) => x * x * x * (x * (6 * x - 15) + 10);
export const inOut3 = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2);
export const out3 = (x) => 1 - (1 - x) ** 3;
export const outBack = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.5 * (x - 1) ** 3 + 1.5 * (x - 1) ** 2);
export const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
// keys: [[t, [..values], ease?], ...]
export function keys(t, K) {
  if (t <= K[0][0]) return K[0][1];
  for (let i = 1; i < K.length; i++) {
    if (t < K[i][0]) {
      const k = (K[i][2] || smooth)(seg(t, K[i - 1][0], K[i][0]));
      return K[i][1].map((v, j) => lerp(K[i - 1][1][j], v, k));
    }
  }
  return K[K.length - 1][1];
}

export const HS = 0.95, L1 = 1.5, L2 = 1.42, LG = 0.76, H = 0.31;
const DEG = Math.PI / 180;

function part(geo, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
  let g = geo.index ? geo.toNonIndexed() : geo.clone();
  g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz)), new T.Vector3(1, 1, 1)));
  const c = new T.Color(color), n = g.attributes.position.count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) a.set([c.r, c.g, c.b], i * 3);
  g.setAttribute("color", new T.BufferAttribute(a, 3));
  for (const k of Object.keys(g.attributes)) if (!["position", "normal", "color"].includes(k)) g.deleteAttribute(k);
  return g;
}
export { part };
const cyl = (r1, r2, h, s = 40) => new T.CylinderGeometry(r1, r2, h, s);
const rbox = (x, y, z, r = 0.04, s = 3) => new T.RoundedBoxGeometry(x, y, z, s, r);
export { cyl, rbox };
const merge = (a) => T.mergeGeometries(a);
export { merge };

// The outline around two circles: one arm link
function hull(r1, r2, L, depth, bevel = 0.035) {
  const s = new T.Shape(), a = Math.acos((r1 - r2) / L);
  s.absarc(0, 0, r1, a, 2 * Math.PI - a, false);
  s.absarc(L, 0, r2, -a, a, false);
  s.closePath();
  const g = new T.ExtrudeGeometry(s, { depth: depth - 2 * bevel, bevelEnabled: true, bevelSize: bevel, bevelThickness: bevel, bevelOffset: -bevel, bevelSegments: 3, curveSegments: 20 });
  g.translate(0, 0, -(depth - 2 * bevel) / 2);
  return g;
}

export function robotLinks(p) {
  const X = Math.PI / 2;
  const base = [part(cyl(0.74, 0.78, 0.1), p.dark, 0, 0.05), part(cyl(0.5, 0.6, 0.36), p.body, 0, 0.28), part(cyl(0.53, 0.53, 0.05), p.dark, 0, 0.475)];
  for (let i = 0; i < 8; i++) base.push(part(cyl(0.045, 0.045, 0.05, 8), p.metal, Math.cos(i * X / 2 + 0.4) * 0.67, 0.115, Math.sin(i * X / 2 + 0.4) * 0.67));
  const turret = [
    part(cyl(0.47, 0.5, 0.14), p.body, 0, 0.57), part(rbox(0.72, 0.5, 0.74, 0.09), p.body, 0, 0.82),
    part(cyl(0.37, 0.37, 0.8), p.body, 0, HS, 0, X), part(cyl(0.25, 0.25, 0.88), p.dark, 0, HS, 0, X), part(cyl(0.1, 0.1, 0.92, 24), p.metal, 0, HS, 0, X),
    part(cyl(0.2, 0.2, 0.36), p.dark, -0.45, 0.82, 0, 0, 0, X), part(cyl(0.21, 0.21, 0.05), p.metal, -0.56, 0.82, 0, 0, 0, X)];
  const hose = new T.TubeGeometry(new T.CatmullRomCurve3([[0.05, 0.3, 0.12], [0.3, 0.46, 0.12], [0.8, 0.42, 0.12], [1.25, 0.42, 0.12], [1.5, 0.24, 0.12]].map((v) => new T.Vector3(...v))), 30, 0.035, 8);
  const upper = [part(hull(0.33, 0.27, L1, 0.36), p.body), part(hull(0.17, 0.13, L1 - 0.5, 0.41, 0.02), p.panel, 0.27), part(hose, p.dark),
    part(cyl(0.05, 0.05, 0.3, 16), p.metal, 0.8, 0.36, 0.0, X)];
  const fore = [part(cyl(0.29, 0.29, 0.58), p.body, 0, 0, 0, X), part(cyl(0.19, 0.19, 0.66), p.dark, 0, 0, 0, X), part(cyl(0.08, 0.08, 0.7, 24), p.metal, 0, 0, 0, X),
    part(hull(0.25, 0.16, L2 - 0.12, 0.32), p.body, 0.02), part(cyl(0.19, 0.19, 0.1), p.dark, L2 * 0.66, 0, 0, 0, 0, X), part(rbox(0.42, 0.16, 0.36, 0.03), p.panel, 0.55, 0)];
  const wrist = [part(cyl(0.18, 0.18, 0.42), p.body, 0, 0, 0, X), part(cyl(0.11, 0.11, 0.48), p.dark, 0, 0, 0, X), part(cyl(0.12, 0.14, 0.26), p.dark, 0, -0.2),
    part(rbox(1.1, 0.17, 0.36, 0.04), p.body, 0, -0.36), part(rbox(1.02, 0.06, 0.2, 0.02), p.metal, 0, -0.46)];
  const f = (s) => [part(rbox(0.11, 0.52, 0.3, 0.03), p.dark, s * 0.075, -0.69), part(rbox(0.03, 0.26, 0.26, 0.01), p.pad, s * 0.012, -0.8), part(rbox(0.16, 0.1, 0.32, 0.03), p.metal, s * 0.085, -0.47)];
  return Object.fromEntries(Object.entries({ base, turret, upper, fore, wrist, fl: f(-1), fr: f(1) }).map(([k, a]) => [k, merge(a)]));
}
export const LINKS = ["base", "turret", "upper", "fore", "wrist", "fl", "fr"];

const _p = new T.Vector3(), _q = new T.Quaternion(), _s = new T.Vector3(), Z = new T.Vector3(0, 0, 1), Y = new T.Vector3(0, 1, 0);
const _m = new T.Matrix4();
const mk = () => new T.Matrix4();
const tr = (out, par, x, y, z, axis, a) => out.multiplyMatrices(par, _m.compose(_p.set(x, y, z), _q.setFromAxisAngle(axis, a), _s.set(1, 1, 1)));

// pose = [theta (deg), r, y, tilt (deg), half width of the gripper]
export function solve(root, pose, o) {
  const [th, r, y, tl, g] = pose, f = tl * DEG;
  const wr = r - Math.sin(f) * LG, wy = y + Math.cos(f) * LG;
  let dx = wr, dy = wy - HS, d = Math.hypot(dx, dy);
  const m = L1 + L2 - 0.02; if (d > m) { dx *= m / d; dy *= m / d; d = m; }
  const a1 = Math.atan2(dy, dx) + Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1));
  const ex = L1 * Math.cos(a1), ey = L1 * Math.sin(a1), a2 = Math.atan2(dy - ey, dx - ex) - a1;
  o.base.copy(root);
  tr(o.turret, root, 0, 0, 0, Y, th * DEG);
  tr(o.upper, o.turret, 0, HS, 0, Z, a1);
  tr(o.fore, o.upper, L1, 0, 0, Z, a2);
  tr(o.wrist, o.turret, dx, HS + dy, 0, Z, f);
  tr(o.fl, o.wrist, -g, 0, 0, Z, 0);
  tr(o.fr, o.wrist, g, 0, 0, Z, 0);
  return o;
}
export const matSet = () => Object.fromEntries(LINKS.map((k) => [k, mk()]));

// Position and turn of the gripper's centre, in the robot's frame
export function gripFrame(pose) {
  const th = pose[0] * DEG;
  return { p: new T.Vector3(pose[1] * Math.cos(th), pose[2], -pose[1] * Math.sin(th)), q: new T.Quaternion().setFromAxisAngle(Y, th).multiply(new T.Quaternion().setFromAxisAngle(Z, pose[3] * DEG)) };
}
export const at = (th, r, y, tilt = 0) => gripFrame([th, r, y, tilt]);

// A falling box: it bounces, tumbles and ends flat on the ground
const G = 12;
export function fall(p0, q0, v, axis, turns, tau, ground = 0, h = H, e = 0.32) {
  let y = p0.y, vy = v.y, left = tau, t1 = 0;
  const c = ground + h;
  for (let b = 0; b < 4; b++) {
    const th = (vy + Math.sqrt(Math.max(0, vy * vy + 2 * G * (y - c)))) / G;
    if (b === 0) t1 = th;
    if (left < th) { y = y + vy * left - (G / 2) * left * left; left = -1; break; }
    left -= th; vy = Math.abs(vy - G * th) * e; y = c;
  }
  const a = turns * (Math.PI / 2) * out3(clamp(tau / (t1 * 2.1)));
  const x = tau < t1 ? tau : t1 + 0.18 * (1 - Math.exp(-5 * (tau - t1)));
  const q = new T.Quaternion().setFromAxisAngle(axis, a).multiply(new T.Quaternion().slerpQuaternions(q0, new T.Quaternion().setFromAxisAngle(Y, yawOf(q0)), clamp(tau / t1)));
  const sup = h * (Math.abs(Math.cos(a)) + Math.abs(Math.sin(a)));
  return { p: new T.Vector3(p0.x + v.x * x, Math.max(y, ground + sup), p0.z + v.z * x), q, hit: tau - t1 };
}
const yawOf = (q) => { const v = new T.Vector3(1, 0, 0).applyQuaternion(q); return Math.atan2(-v.z, v.x); };
export const horiz = (v) => new T.Vector3(v.z, 0, -v.x).normalize();

export class Fleet {
  constructor(geos, mat, n, scene, names) {
    this.m = {}; this.n = n; this.tmp = matSet();
    for (const k of names) { const im = new T.InstancedMesh(geos[k], mat, n); im.castShadow = im.receiveShadow = true; im.frustumCulled = false; im.instanceMatrix.setUsage(T.DynamicDrawUsage); scene.add(im); this.m[k] = im; }
  }
  robot(i, root, pose, build, hide) {
    solve(root, pose, this.tmp);
    LINKS.forEach((k, j) => {
      const M = this.tmp[k];
      if (build) { const s = Math.max(1e-4, outBack(build[j])); M.scale(_s.set(s, s, s)); M.elements[13] += (1 - out3(build[j])) * 0.45; }
      if (hide === k) M.scale(_s.set(0, 0, 0));
      this.m[k].setMatrixAt(i, M);
    });
  }
  put(k, i, p, q, s) { this.m[k].setMatrixAt(i, _m.compose(p, q, s.isVector3 ? s : _s.set(s, s, s))); }
  flush() { for (const k in this.m) { this.m[k].instanceMatrix.needsUpdate = true; if (this.m[k].instanceColor) this.m[k].instanceColor.needsUpdate = true; } }
}
