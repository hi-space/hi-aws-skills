// Shared geometry of the film: one robot cell, built once and dressed twice (real enamel / virtual wireframe).
// The modelling kit, the keyframes and the falling box come from the toolkit; what is here is this robot and its job.
import { THREE as T, V, Kit, dress, keys, fall, LineMaterial, LineSegments2, LineSegmentsGeometry } from "/core/runtime/kit.js";
import { clamp, lerp, smootherstep, noise2D } from "/core/runtime/motion.js";
export { T, V, LineMaterial, keys, fall };

const PI = Math.PI;

// ---------- robot arm ----------------------------------------------------
export const L1 = 1.75, L2 = 1.62, SH_Y = 1.18, SH_R = 0.24, HAND = 0.98;
const kBase = new Kit()
  .box("dark", 0, 0.05, 0, 1.36, 0.1, 1.36, 0.03)
  .cyl("body", 0, 0.34, 0, 0.56, 0.5, "y", 0.45)
  .cyl("dark", 0, 0.62, 0, 0.47, 0.08)
  .bolts("steel", 0, 0.11, 0, 0.62, 8)
  .box("dark", 0, 0.3, -0.52, 0.42, 0.3, 0.26, 0.04).bake();
const kTurret = new Kit()
  .cyl("body", 0, 0.75, 0, 0.45, 0.2)
  .box("body", -0.36, 1.06, SH_R - 0.06, 0.17, 0.62, 0.62, 0.08)
  .box("body", 0.36, 1.06, SH_R - 0.06, 0.17, 0.62, 0.62, 0.08)
  .box("body", 0, 0.88, 0.02, 0.8, 0.2, 0.72, 0.06)
  .cyl("dark", -0.56, SH_Y, SH_R, 0.25, 0.24, "x").cyl("dark", 0.54, SH_Y, SH_R, 0.27, 0.2, "x")
  .bolts("steel", 0.65, SH_Y, SH_R, 0.19, 8, "x")
  .cyl("steel", 0.66, SH_Y, SH_R, 0.09, 0.05, "x")
  .cyl("dark", 0, 1.08, -0.38, 0.17, 0.4).cyl("steel", 0, 1.3, -0.38, 0.12, 0.05)
  .ring("glow", 0.645, SH_Y, SH_R, 0.245, 0.022).bake();
const kUpper = new Kit()
  .casting("body", L1, 0.31, 0.235, 0.4)
  .box("dark", 0.205, L1 * 0.5, 0, 0.03, L1 * 0.52, 0.2, 0.012)
  .box("dark", -0.205, L1 * 0.5, 0, 0.03, L1 * 0.52, 0.2, 0.012)
  .tube("rubber", [[-0.27, 0.12, -0.18], [-0.34, 0.6, -0.3], [-0.34, 1.2, -0.29], [-0.27, L1 + 0.02, -0.17]], 0.042).bake();
const kFore = new Kit()
  .cyl("dark", 0.31, 0, 0, 0.23, 0.22, "x").cyl("dark", -0.31, 0, 0, 0.21, 0.22, "x")
  .cyl("steel", 0.43, 0, 0, 0.08, 0.04, "x").bolts("steel", 0.415, 0, 0, 0.155, 6, "x", 0.024)
  .box("body", 0, -0.03, -0.06, 0.4, 0.5, 0.52, 0.11)
  .box("body", 0, 0.5, 0, 0.33, 0.8, 0.36, 0.09)
  .cyl("body", 0, 1.08, 0, 0.17, 0.5, "y", 0.135)
  .cyl("dark", 0, 1.33, 0, 0.15, 0.06)
  .box("body", -0.16, 1.5, 0, 0.09, 0.42, 0.22, 0.04).box("body", 0.16, 1.5, 0, 0.09, 0.42, 0.22, 0.04)
  .box("dark", 0, 0.5, -0.19, 0.2, 0.5, 0.03, 0.012)
  .ring("glow", 0.425, 0, 0, 0.21, 0.02).bake();
const kWrist = new Kit()
  .cyl("dark", 0, 0, 0, 0.135, 0.52, "x").cyl("steel", 0.27, 0, 0, 0.07, 0.03, "x")
  .cyl("steel", 0, 0.17, 0, 0.115, 0.14).cyl("dark", 0, 0.27, 0, 0.16, 0.08)
  .box("dark", 0, 0.39, 0, 0.62, 0.18, 0.28, 0.04)
  .box("steel", 0, 0.49, 0, 0.94, 0.05, 0.1, 0.012)
  .box("dark", 0, 0.3, 0.22, 0.2, 0.15, 0.17, 0.03).cyl("steel", 0, 0.39, 0.22, 0.055, 0.05)
  .ring("glow", 0.265, 0, 0, 0.12, 0.016).bake();
const kFinger = new Kit()
  .box("steel", 0.05, 0.55, 0, 0.1, 0.14, 0.2, 0.02)
  .box("steel", 0.06, 0.8, 0, 0.055, 0.5, 0.17, 0.018)
  .box("rubber", 0.018, 0.93, 0, 0.036, 0.26, 0.19, 0.01).bake();

export function buildArm(mats, parent) {
  const root = new T.Group(); parent.add(root);
  dress(kBase, mats, root);
  const turret = dress(kTurret, mats, root);
  const upper = dress(kUpper, mats, turret); upper.position.set(0, SH_Y, SH_R);
  const fore = dress(kFore, mats, upper); fore.position.y = L1;
  const wrist = dress(kWrist, mats, fore); wrist.position.y = L2;
  const f1 = dress(kFinger, mats, wrist), f2 = dress(kFinger, mats, wrist); f2.rotation.y = PI;
  return {
    root, turret, upper, fore, wrist,
    // pose: a = yaw, r = reach, y = grasp height, g = half opening
    pose({ a, r, y, g, tilt = 0 }) {
      turret.rotation.y = a;
      const dz = r - SH_R, dy = y + HAND - SH_Y;
      const d = clamp(Math.hypot(dz, dy), 0.7, L1 + L2 - 0.02);
      const phi = Math.atan2(dz, dy);
      const th = phi - Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1));
      const be = Math.atan2(d * Math.sin(phi) - L1 * Math.sin(th), d * Math.cos(phi) - L1 * Math.cos(th));
      upper.rotation.x = th; fore.rotation.x = be - th; wrist.rotation.x = PI - be + tilt;
      f1.position.x = g; f2.position.x = -g;
    },
  };
}

// ---------- conveyors ----------------------------------------------------
export const DECK = 0.52, AA = -1.13, AB = 1.13, REACH = 2.2;
const kConv = new Kit();
for (const s of [-1, 1]) {
  kConv.box("steel", s * 0.5, DECK - 0.1, 0, 0.07, 0.17, 2.6, 0.015);
  for (const z of [-1.05, 1.05]) { kConv.box("dark", s * 0.47, 0.21, z, 0.09, 0.42, 0.09, 0.012); kConv.box("dark", s * 0.47, 0.02, z, 0.2, 0.04, 0.2, 0.01); }
}
for (let i = 0; i < 15; i++) kConv.cyl("roller", 0, DECK - 0.075, -1.2 + i * 0.171, 0.072, 0.93, "x", 0.072, 16);
const bConv = kConv.bake();
export function conveyor(mats, parent, a) {
  const g = dress(bConv, mats, parent);
  g.position.set(Math.sin(a) * (REACH + 0.85), 0, Math.cos(a) * (REACH + 0.85)); g.rotation.y = a;
  return g;
}

// ---------- boxes --------------------------------------------------------
const unit = new T.BoxGeometry(1, 1, 1);
const unitEdge = new LineSegmentsGeometry().fromEdgesGeometry(new T.EdgesGeometry(unit));
export const crushedGeo = (() => {
  const g = new T.BoxGeometry(1, 1, 1, 12, 12, 12), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const top = clamp(y + 0.5, 0, 1);
    const dent = Math.exp(-((x - 0.12) ** 2 + (z - 0.1) ** 2) * 7);
    const n = noise2D(x * 4.1 + y * 2, z * 4.3 - y * 1.6, 5);
    const bulge = Math.sin(top * PI) * 0.1;
    y = y - top * (0.2 + 0.2 * dent) + n * 0.05 * top;
    x = x * (1 + bulge) + n * 0.05 + top * 0.09;
    z = z * (1 + bulge * 0.9) + noise2D(x * 5, y * 5, 9) * 0.05;
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals();
  return g;
})();
export function buildBox(mat, parent, edgeMat = null) {
  const g = new T.Group(); parent.add(g); g.rotation.order = "YXZ";
  const m = new T.Mesh(unit, mat); m.castShadow = m.receiveShadow = true; g.add(m);
  let e = null;
  if (edgeMat) { e = new LineSegments2(unitEdge, edgeMat); e.renderOrder = 3; g.add(e); }
  return {
    g, m, e,
    set({ p, yaw = 0, pitch = 0, roll = 0, s = [0.62, 0.6, 0.62], show = true, crushed = false }) {
      g.visible = show; if (!show) return;
      g.position.set(...p); g.rotation.set(pitch, yaw, roll); g.scale.set(...s);
      m.geometry = crushed ? crushedGeo : unit;
    },
  };
}

// ---------- motion -------------------------------------------------------
export const HOME = [0, 1.75, 1.75, 0.46]; // yaw, reach, height, opening
export const polar = (a, r, y) => [Math.sin(a) * r, y, Math.cos(a) * r];
// One practice attempt. Returns the arm pose, the box pose and an outcome (-1 fail, 0 pending, 1 success).
export function attempt(tau, D, o = {}) {
  const { mode = "ok", s = [0.62, 0.6, 0.62], a0 = AA, r0 = REACH, a1 = AB, r1 = REACH, deck = DECK, go = 0, sag = 0, slide = 0, seed = 1 } = o;
  const u = tau / D, y0 = deck + s[1] / 2 + go, y1 = DECK + s[1] / 2 + go, w = s[0] / 2, up = y0 + 0.95;
  const pick = [[0, HOME], [0.17, [a0, r0, y0 + 0.75, 0.46]], [0.29, [a0, r0, y0, 0.46]], [0.35, [a0, r0, y0, w]]];
  const homeEnd = [1, HOME];
  let k, box = { p: polar(a0, r0, y0 - go), yaw: a0, s }, out = 0;
  if (mode === "miss") {
    // Closes short of the box, then shoves it off the deck.
    const m = r0 - 0.62;
    k = [[0, HOME], [0.17, [a0 + 0.1, m, y0 + 0.7, 0.3]], [0.3, [a0 + 0.1, m, y0 + 0.05, 0.3]], [0.36, [a0 + 0.1, m, y0 + 0.05, 0.08]],
      [0.47, [a0 + 0.42, r0 + 0.12, y0 + 0.12, 0.08]], [0.66, [a0 + 0.42, r0 - 0.2, up, 0.3]], homeEnd];
    const th = 0.4 * D;
    if (tau > th) {
      const dir = [Math.cos(a0) * 1.25, 0.9, -Math.sin(a0) * 1.25];
      const f = fall(tau - th, box.p, dir, a0, s, { roll: -PI / 2, pitch: 0, yaw: 0.5 });
      box = { ...f, s }; out = f.hit ? -1 : 0;
    }
  } else if (mode === "slip") {
    k = [...pick, [0.47, [a0, r0, up, w]], [0.6, [lerp(a0, a1, 0.3), r0, up + 0.1, w * 0.86]], [0.74, [lerp(a0, a1, 0.3), r0, up + 0.05, 0.46]], homeEnd];
    const ts = 0.5 * D;
    if (tau > 0.32 * D) {
      const q = keys(Math.min(tau, ts) / D, k);
      box.p = polar(q[0], q[1], q[2] - go - 0.16 * smootherstep(0.42, 0.5, u)); box.yaw = q[0]; box.roll = 0.2 * smootherstep(0.42, 0.5, u);
      if (tau > ts) {
        const av = 0.95, f = fall(tau - ts, box.p, [Math.cos(q[0]) * av, 0, -Math.sin(q[0]) * av], q[0], s, { pitch: PI / 2, yaw: 0.25 + 0.3 * Math.sin(seed * 9) });
        box = { ...f, roll: 0.2 * (1 - clamp((tau - ts) * 4)), s }; out = f.hit ? -1 : 0;
      }
    }
  } else {
    k = [...pick, [0.49, [a0, r0, up - sag, w]], [0.7, [a1, r1, y1 + 0.75 - sag, w]], [0.8, [a1, r1, y1, w]], [0.86, [a1, r1, y1, 0.46]], homeEnd];
    if (tau > 0.32 * D) {
      const q = keys(Math.min(u, 0.83), k);
      const sl = slide * smootherstep(0.37, 0.44, u) * (1 - smootherstep(0.72, 0.79, u));
      box.p = polar(q[0], q[1], q[2] - go - sl); box.yaw = q[0];
      if (u > 0.83) out = 1;
    }
  }
  const q = keys(u, k);
  return { pose: { a: q[0], r: q[1], y: q[2], g: q[3] }, box, out };
}
