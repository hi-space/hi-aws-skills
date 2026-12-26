// One robot, one task: pick the object, drop it in the bin. Geometry, inverse
// kinematics and the pick-and-place motion are shared by the virtual crowd and
// the real robot, so both worlds always show exactly the same pose.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {clamp01, easeInOutCubic, lerp, smooth} from '../kit/util.js';

export const SLAB = {w: 3.1, d: 2.5, h: 0.12, z: 0.35};
export const BIN = {x: 1.0, z: 0.72, w: 0.66, d: 0.6, h: 0.3};
export const CUBE = {x: -0.95, z: 0.78, s: 0.3};
const SH = 0.64;
const L1 = 1.05;
const L2 = 0.95;
const WR = 0.5;

const cyl = (r0, r1, h, y = 0) => new THREE.CylinderGeometry(r1, r0, h, 40).translate(0, y + h / 2, 0);
const cylX = (r, w, x = 0) => new THREE.CylinderGeometry(r, r, w, 32).rotateZ(Math.PI / 2).translate(x, 0, 0);
const box = (w, h, d, x = 0, y = 0, z = 0) => new THREE.BoxGeometry(w, h, d).translate(x, y, z);

/** Link outline: the hull of two circles, along +y, extruded across x. */
const link = (len, r0, r1, thick, x, bevel) => {
  const s = new THREE.Shape();
  const a = Math.asin((r0 - r1) / len);
  s.absarc(0, 0, r0, Math.PI - a, 2 * Math.PI + a, false);
  s.absarc(0, len, r1, a, Math.PI - a, false);
  s.closePath();
  const b = bevel ? 0.025 : 0;
  const g = new THREE.ExtrudeGeometry(s, {depth: thick - 2 * b, bevelEnabled: bevel, bevelSize: b, bevelThickness: b, bevelSegments: 4, curveSegments: 20});
  g.translate(0, 0, -thick / 2 + b).rotateY(Math.PI / 2).translate(x, 0, 0);
  return g;
};
const merge = (list) => mergeGeometries(list.map((g) => (g.index ? g.toNonIndexed() : g)));

/** Part list: name → {solid, edges source, real material key}. Order matches `pose()`. */
export const makeParts = () => {
  const bin = () => {
    const {w, d, h} = BIN;
    const t = 0.035;
    return merge([box(w, t, d, 0, t / 2, 0), box(t, h, d, -w / 2, h / 2, 0), box(t, h, d, w / 2, h / 2, 0), box(w + t, h, t, 0, h / 2, -d / 2), box(w + t, h, t, 0, h / 2, d / 2)]);
  };
  const p = (name, solid, mat, fine = solid) => ({name, solid, fine, mat});
  return [
    p('slab', box(SLAB.w, SLAB.h, SLAB.d, 0, -SLAB.h / 2, SLAB.z), 'slab', new RoundedBoxGeometry(SLAB.w, SLAB.h, SLAB.d, 4, 0.03).translate(0, -SLAB.h / 2, SLAB.z)),
    p('bin', bin(), 'bin'),
    p('base', cyl(0.36, 0.33, 0.2), 'dark'),
    p('ring', cyl(0.315, 0.315, 0.05, 0.2), 'ring'),
    p('turret', merge([cyl(0.29, 0.27, 0.2, 0.25), cylX(0.21, 0.44).translate(0, SH, 0), box(0.4, 0.22, 0.34, 0, 0.52, 0)]), 'shell'),
    p('upper', link(L1, 0.19, 0.15, 0.2, 0.0, false), 'shell', link(L1, 0.19, 0.15, 0.2, 0.0, true)),
    p('elbow', cylX(0.12, 0.46, 0.09), 'dark'),
    p('fore', link(L2, 0.15, 0.1, 0.16, 0.2, false), 'shell', link(L2, 0.15, 0.1, 0.16, 0.2, true)),
    p('wrist', cylX(0.085, 0.42, 0.1), 'dark'),
    p('hand', merge([cyl(0.085, 0.085, 0.13, -0.17), box(0.46, 0.08, 0.16, 0, -0.2, 0)]), 'dark'),
    p('fingL', box(0.05, 0.28, 0.12, 0, -0.37, 0), 'grip'),
    p('fingR', box(0.05, 0.28, 0.12, 0, -0.37, 0), 'grip'),
    p('objBox', box(1, 1, 1), 'obj', new RoundedBoxGeometry(1, 1, 1, 4, 0.06)),
    p('objCyl', new THREE.CylinderGeometry(0.5, 0.5, 1, 32), 'obj'),
    p('objBall', new THREE.SphereGeometry(0.52, 24, 16), 'obj'),
  ];
};
export const NP = 15;

const chan = (keys, u) => {
  if (u <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (u <= keys[i][0]) return lerp(keys[i - 1][1], keys[i][1], easeInOutCubic((u - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0])));
  }
  return keys[keys.length - 1][1];
};
const HOME = {yaw: -0.55, r: 1.0, y: 1.3};
export const GRAB = 0.42;
export const DROP = 0.83;

/**
 * State of one attempt at phase u (0..1). mode: 'ok' | 'miss' | 'slip'.
 * o: {x, z, s, h, dx, dz} object position, size, height and aim error.
 */
export const attempt = (u, mode, o) => {
  const ax = o.x + (o.dx || 0);
  const az = o.z + (o.dz || 0);
  const yaw0 = Math.atan2(ax, az);
  const r0 = Math.hypot(ax, az);
  const yaw1 = Math.atan2(BIN.x + (o.bx || 0), BIN.z + (o.bz || 0));
  const r1 = Math.hypot(BIN.x + (o.bx || 0), BIN.z + (o.bz || 0));
  const h = o.h ?? o.s;
  const low = h * 0.42;
  const yaw = chan([[0, HOME.yaw], [0.2, yaw0], [0.5, yaw0], [0.75, yaw1], [0.87, yaw1], [1, HOME.yaw]], u);
  const r = chan([[0, HOME.r], [0.2, r0], [0.52, r0], [0.74, r1], [0.87, r1], [1, HOME.r]], u);
  const y = chan([[0.02, HOME.y], [0.2, 0.72], [0.35, low], [0.45, low], [0.62, 0.98], [0.7, 0.98], [0.8, 0.5], [0.86, 0.5], [0.98, HOME.y]], u);
  const wide = o.s / 2 + 0.085;
  const shut = mode === 'miss' ? 0.05 : o.s / 2 + 0.025;
  const grip = chan([[0, wide], [0.36, wide], [GRAB, shut], [mode === 'slip' ? 0.6 : 0.82, mode === 'slip' ? shut - 0.04 : shut], [mode === 'slip' ? 0.64 : 0.85, mode === 'slip' ? 0.05 : wide], [0.9, mode === 'ok' ? wide : 0.05], [1, wide]], u);

  const ob = {x: o.x, y: h / 2, z: o.z, yaw: Math.atan2(o.x, o.z), tip: 0, k: 1};
  const SLIP = 0.6;
  const held = (uu) => {
    const yw = chan([[0, 0], [0.2, yaw0], [0.5, yaw0], [0.75, yaw1]], uu);
    const rr = chan([[0.52, r0], [0.74, r1]], uu);
    const yy = chan([[0.45, low], [0.62, 0.98], [0.7, 0.98], [0.8, 0.5]], uu);
    return {x: Math.sin(yw) * rr, z: Math.cos(yw) * rr, y: yy + h / 2 - low, yaw: yw};
  };
  if (mode === 'ok' && u > GRAB) {
    Object.assign(ob, held(Math.min(u, DROP)));
    if (u > DROP) ob.y = Math.max(h / 2 + 0.035 + (o.by || 0), ob.y - 42 * (u - DROP) ** 2 * (o.g ?? 3));
  } else if (mode === 'slip' && u > GRAB) {
    Object.assign(ob, held(Math.min(u, SLIP)));
    if (u > SLIP) {
      const du = u - SLIP;
      const fall = 0.11;
      const k = clamp01(du / fall);
      const y0 = ob.y;
      ob.y = lerp(y0, h / 2, k * k) + (du > fall ? 0.16 * Math.abs(Math.sin(((du - fall) / 0.09) * Math.PI)) * Math.exp(-(du - fall) * 16) : 0);
      ob.x += smooth(du / 0.25) * 0.12;
      ob.z += smooth(du / 0.25) * 0.22;
      ob.tip = smooth(du / 0.2) * Math.PI * 0.5;
      ob.yaw += smooth(du / 0.3) * 0.5;
    }
  }
  return {yaw, r, y, grip, ob};
};

const A = new THREE.Matrix4();
const B = new THREE.Matrix4();
const Y = new THREE.Matrix4();
const E = new THREE.Euler();
const Q = new THREE.Quaternion();
const V = new THREE.Vector3();
const S = new THREE.Vector3();

/** Writes the NP part matrices for a state into `out` (array of Matrix4), in robot space. */
export const pose = (st, o, out) => {
  const wy = st.y + WR - SH;
  const d = Math.min(L1 + L2 - 0.01, Math.hypot(st.r, wy));
  const base = Math.atan2(st.r, wy);
  const a1 = base - Math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d));
  const er = L1 * Math.sin(a1);
  const ey = L1 * Math.cos(a1);
  const a2 = Math.atan2(st.r - er, wy - ey);
  out[0].identity();
  out[1].makeTranslation(BIN.x, 0, BIN.z);
  out[2].identity();
  out[3].identity();
  Y.makeRotationY(st.yaw);
  out[4].copy(Y);
  out[5].copy(Y).multiply(A.makeTranslation(0, SH, 0)).multiply(B.makeRotationX(a1));
  out[6].copy(Y).multiply(A.makeTranslation(0, SH + ey, er)).multiply(B.makeRotationX(a1));
  out[7].copy(Y).multiply(A.makeTranslation(0, SH + ey, er)).multiply(B.makeRotationX(a2));
  out[8].copy(Y).multiply(A.makeTranslation(0, SH + wy, st.r));
  out[9].copy(out[8]);
  out[10].copy(out[8]).multiply(A.makeTranslation(-st.grip, 0, 0));
  out[11].copy(out[8]).multiply(A.makeTranslation(st.grip, 0, 0));
  const ob = st.ob;
  E.set(ob.tip, ob.yaw, 0, 'YXZ');
  const k = Math.max(1e-4, ob.k);
  const shape = o.shape || 0;
  for (let i = 0; i < 3; i++) {
    const s = i === shape ? k : 1e-5;
    out[12 + i].compose(V.set(ob.x, ob.y, ob.z), Q.setFromEuler(E), S.set(o.s * s, (o.h ?? o.s) * s, o.s * s));
  }
};
