// The film's two worlds, a sunlit workshop and its simulated copy: the robot, its table and cups, hundreds of copies at
// once, and one pick-and-place movement. Every function sets positions from the values it is given and remembers nothing.
import * as THREE from "three";
import { RoundedBoxGeometry } from "/node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { createPhysicalWorld, PhysicalMaterials } from "/core/runtime/physical-world.js";
import { clamp, lerp, smootherstep, createRng } from "/core/runtime/motion.js";
export { THREE };

export const V = (x, y, z) => new THREE.Vector3(x, y, z);
const L1 = 1.95, L2 = 1.8, HAND = 1.12, SH = 1.0, BASE = V(0, 0, -1.0);
export const GRAB = 0.42;
export const BELT_Y = 0.3, TRAY_Y = 0.12;
export const HOME = [0, 1.75, 0.75];

const PAL = {
  real: { body: "#FBF7F0", accent: "#F08A4B", dark: "#2B2A33", slab: "#D9A772", slabEdge: "#C9A877", belt: "#4B4A55", tray: "#F6EEDF", goal: "#9CC9A8", eye: "#8CF5E4" },
  virtual: { body: "#E7E9FF", accent: "#8D93FF", dark: "#23255C", slab: "#8086EE", slabEdge: "#C9CDFF", belt: "#3E429F", tray: "#A9AEFF", goal: "#7CF3D4", eye: "#8CF5E4" },
};
export const BG = {
  real: ["#FFF6E8", "#F6D9BC"],
  virtual: ["#3A3E9E", "#7278E6"],
};

function roundCyl(r, h, b = 0.08, seg = 40) {
  const p = [[0, 0], [r - b, 0]];
  for (let i = 1; i <= 6; i++) { const a = (i / 6) * Math.PI / 2; p.push([r - b + Math.sin(a) * b, b - Math.cos(a) * b]); }
  for (let i = 0; i <= 6; i++) { const a = (i / 6) * Math.PI / 2; p.push([r - b + Math.cos(a) * b, h - b + Math.sin(a) * b]); }
  p.push([0, h]);
  return new THREE.LatheGeometry(p.map(([x, y]) => new THREE.Vector2(x, y)), seg);
}
const M = (geo, mat, shadow = true) => { const m = new THREE.Mesh(geo, mat); m.castShadow = shadow; m.receiveShadow = shadow; return m; };

export function buildRobot(pal) {
  const g = new THREE.Group();
  const body = PhysicalMaterials.matteCeramic(pal.body);
  const acc = PhysicalMaterials.matteCeramic(pal.accent);
  const dark = new THREE.MeshPhysicalMaterial({ color: pal.dark, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.12 });
  const eyeM = new THREE.MeshBasicMaterial({ color: pal.eye, toneMapped: false });
  g.position.copy(BASE);
  g.add(M(roundCyl(0.74, 0.24, 0.09), body));
  const yaw = new THREE.Group(); g.add(yaw);
  const tur = M(roundCyl(0.5, 0.62, 0.14), acc); tur.position.y = 0.24; yaw.add(tur);
  const joint = (r, w, mat) => { const m = M(roundCyl(r, w, 0.07), mat); m.rotation.x = Math.PI / 2; m.position.z = -w / 2; const q = new THREE.Group(); q.add(m); return q; };
  const sh = joint(0.4, 0.74, body); sh.position.y = SH; yaw.add(sh);
  const upper = new THREE.Group(); upper.position.y = SH; yaw.add(upper);
  const ua = M(new THREE.CapsuleGeometry(0.235, L1, 10, 24), acc); ua.rotation.z = -Math.PI / 2; ua.position.x = L1 / 2; upper.add(ua);
  const fore = new THREE.Group(); yaw.add(fore);
  const el = joint(0.33, 0.62, body); fore.add(el);
  const fa = M(new THREE.CapsuleGeometry(0.185, L2, 10, 24), body); fa.rotation.z = -Math.PI / 2; fa.position.x = L2 / 2; fore.add(fa);
  // hand
  const hand = new THREE.Group(); g.add(hand);
  hand.add(M(new THREE.SphereGeometry(0.25, 24, 18), acc));
  const head = M(new RoundedBoxGeometry(1.06, 0.66, 0.62, 6, 0.2), body); head.position.y = -0.42; hand.add(head);
  const face = M(new RoundedBoxGeometry(0.86, 0.45, 0.1, 5, 0.05), dark, false); face.position.set(0, -0.42, 0.285); hand.add(face);
  const eyes = { open: [], happy: [], sad: [] };
  for (const s of [-1, 1]) {
    const o = M(new THREE.CapsuleGeometry(0.058, 0.09, 6, 14), eyeM, false); o.position.set(s * 0.2, -0.42, 0.335); o.scale.z = 0.4; hand.add(o); eyes.open.push(o);
    const h = M(new THREE.TorusGeometry(0.095, 0.03, 8, 20, Math.PI), eyeM, false); h.position.set(s * 0.2, -0.46, 0.34); hand.add(h); eyes.happy.push(h);
    const d = M(new THREE.CapsuleGeometry(0.036, 0.15, 6, 12), eyeM, false); d.position.set(s * 0.2, -0.42, 0.34); d.rotation.z = Math.PI / 2 + s * -0.42; hand.add(d); eyes.sad.push(d);
  }
  const bar = M(new RoundedBoxGeometry(1.0, 0.12, 0.3, 4, 0.05), acc); bar.position.y = -0.79; hand.add(bar);
  const fingers = [-1, 1].map((s) => {
    const f = new THREE.Group();
    const a = M(new RoundedBoxGeometry(0.11, 0.52, 0.24, 4, 0.045), dark); a.position.y = -1.06; f.add(a);
    hand.add(f); f.userData.s = s; return f;
  });
  return {
    group: g, hand, eyeM,
    pose({ tip, grip = 1, tilt = 0, headYaw = 0, eyes: mode = "open", blink = 0, half = 0.4 }) {
      const w = V(tip[0], tip[1] + HAND, tip[2]).sub(BASE);
      const r = Math.max(0.35, Math.hypot(w.x, w.z)), dy = w.y - SH;
      const D = clamp(Math.hypot(r, dy), 0.6, L1 + L2 - 0.01);
      yaw.rotation.y = -Math.atan2(w.z, w.x);
      const a = Math.atan2(dy, r) + Math.acos(clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1));
      upper.rotation.z = a;
      const ex = Math.cos(a) * L1, ey = Math.sin(a) * L1;
      fore.position.set(ex, SH + ey, 0);
      fore.rotation.z = Math.atan2(dy - ey, r - ex);
      hand.position.copy(w); hand.rotation.set(0, headYaw, tilt);
      fingers.forEach((f) => (f.position.x = f.userData.s * (half + 0.055 + grip * 0.17)));
      for (const k of ["open", "happy", "sad"]) eyes[k].forEach((m) => { m.visible = k === mode; if (k === "open") m.scale.y = Math.max(0.12, 1 - blink); });
    },
  };
}

function cupGeo(kind) {
  const prof = { cup: [[0, 0], [0.27, 0], [0.31, 0.04], [0.385, 0.8], [0.37, 0.83], [0.345, 0.8], [0.28, 0.1], [0, 0.08]],
    tall: [[0, 0], [0.24, 0], [0.27, 0.04], [0.33, 1.2], [0.315, 1.23], [0.295, 1.2], [0.24, 0.1], [0, 0.08]],
    vase: [[0, 0], [0.22, 0], [0.27, 0.05], [0.37, 0.34], [0.37, 0.5], [0.28, 0.72], [0.15, 0.95], [0.14, 1.1], [0.2, 1.22], [0.17, 1.22], [0.11, 1.08], [0, 1.0]] }[kind];
  let pts = prof.map(([x, y]) => new THREE.Vector2(x, y));
  if (kind === "vase") pts = new THREE.SplineCurve(pts.slice(2, 9)).getPoints(36).concat([pts[9], pts[10], pts[11]]), pts.unshift(new THREE.Vector2(0, 0), new THREE.Vector2(0.22, 0));
  return new THREE.LatheGeometry(pts, 48);
}
const handleGeo = new THREE.TorusGeometry(0.19, 0.055, 12, 28);
export function buildCup() {
  const g = new THREE.Group();
  const mat = new THREE.MeshPhysicalMaterial({ color: "#F2545B", roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.2, side: THREE.DoubleSide });
  const kinds = {};
  for (const k of ["cup", "tall", "vase"]) {
    const q = new THREE.Group(); q.add(M(cupGeo(k), mat));
    if (k === "cup") { const h = M(handleGeo, mat); h.rotation.y = -0.95; h.position.set(0.25, 0.42, 0.32); q.add(h); }
    kinds[k] = q; g.add(q);
  }
  return {
    group: g, mat,
    set({ p, tilt = 0, color = "#F2545B", kind = "cup", metal = 0, rough = 0.35, visible = true, s = 1 }) {
      g.visible = visible; if (!visible) return;
      for (const k in kinds) kinds[k].visible = k === kind;
      g.position.set(p[0], p[1] + 0.33 * Math.abs(Math.sin(tilt)), p[2]);
      g.rotation.set(0, 0, tilt); g.scale.setScalar(s);
      mat.color.set(color); mat.metalness = metal; mat.roughness = rough;
    },
  };
}

function buildStation(pal, virtual) {
  const g = new THREE.Group();
  const slabM = virtual ? PhysicalMaterials.matteCeramic(pal.slab) : PhysicalMaterials.paper(pal.slab);
  const slab = M(new RoundedBoxGeometry(8.8, 0.34, 4.6, 6, 0.16), slabM); slab.position.y = -0.17; g.add(slab);
  const beltG = new THREE.Group(); g.add(beltG);
  const bed = M(new RoundedBoxGeometry(3.3, BELT_Y - 0.02, 1.5, 5, 0.12), PhysicalMaterials.matteCeramic(pal.body)); bed.position.set(-2.6, (BELT_Y - 0.02) / 2, 0.55); beltG.add(bed);
  const c = document.createElement("canvas"); c.width = 256; c.height = 64; const x = c.getContext("2d");
  x.fillStyle = pal.belt; x.fillRect(0, 0, 256, 64); x.fillStyle = "rgba(255,255,255,.16)"; for (let i = 0; i < 4; i++) x.fillRect(i * 64, 0, 7, 64);
  const tex = new THREE.CanvasTexture(c); tex.wrapS = THREE.RepeatWrapping; tex.repeat.x = 2; tex.colorSpace = THREE.SRGBColorSpace;
  const top = M(new RoundedBoxGeometry(3.1, 0.04, 1.24, 2, 0.02), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 })); top.position.set(-2.6, BELT_Y - 0.02, 0.55); beltG.add(top);
  // tunnel hood the cups come out of
  const hoodM = PhysicalMaterials.matteCeramic(pal.accent), hood = new THREE.Group(); beltG.add(hood);
  const hs = new THREE.Shape(); hs.moveTo(-0.86, 0); hs.lineTo(-0.86, 1.1); hs.quadraticCurveTo(-0.86, 1.5, -0.46, 1.5); hs.lineTo(0.46, 1.5); hs.quadraticCurveTo(0.86, 1.5, 0.86, 1.1); hs.lineTo(0.86, 0); hs.lineTo(0.64, 0); hs.lineTo(0.64, 1.06); hs.quadraticCurveTo(0.64, 1.3, 0.42, 1.3); hs.lineTo(-0.42, 1.3); hs.quadraticCurveTo(-0.64, 1.3, -0.64, 1.06); hs.lineTo(-0.64, 0); hs.closePath();
  const hm = M(new THREE.ExtrudeGeometry(hs, { depth: 0.75, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 3 }), hoodM); hm.rotation.y = Math.PI / 2; hm.position.set(-4.3, 0, 0.55); hood.add(hm);
  const back = M(new THREE.BoxGeometry(0.06, 1.35, 1.35), new THREE.MeshStandardMaterial({ color: pal.dark })); back.position.set(-4.27, 0.68, 0.55); hood.add(back);
  const tray = M(new RoundedBoxGeometry(2.5, TRAY_Y, 2.2, 4, 0.055), PhysicalMaterials.matteCeramic(pal.tray)); tray.position.set(1.9, TRAY_Y / 2, 0.4); g.add(tray);
  const goalM = new THREE.MeshBasicMaterial({ color: pal.goal, toneMapped: false });
  const goals = SLOTS.map((s) => { const r = M(new THREE.TorusGeometry(0.43, 0.03, 8, 48), goalM, false); r.rotation.x = Math.PI / 2; r.position.set(s[0], TRAY_Y + 0.01, s[2]); g.add(r); return r; });
  const lines = [];
  if (virtual) {
    const lm = new THREE.LineBasicMaterial({ color: "#DDE0FF", transparent: true, opacity: 0.75 });
    const add = (w, h, d, px, py, pz) => { const l = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d)), lm); l.position.set(px, py, pz); g.add(l); lines.push(l); };
    add(8.9, 0.4, 4.7, 0, -0.17, 0); add(2.58, 0.2, 2.28, 1.9, 0.08, 0.4); add(3.36, 0.34, 1.56, -2.6, 0.15, 0.55);
  }
  return { group: g, slabM, tex, goals, goalM, lines, trayM: tray.material };
}
export const SLOTS = [[1.3, TRAY_Y, 0.95], [2.5, TRAY_Y, 0.95], [1.3, TRAY_Y, -0.12], [2.5, TRAY_Y, -0.12]];

function gridTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 2048; const x = c.getContext("2d");
  x.strokeStyle = "rgba(255,255,255,0.9)";
  for (let i = 0; i <= 64; i++) { x.lineWidth = i % 4 === 0 ? 3 : 1.2; x.globalAlpha = i % 4 === 0 ? 0.5 : 0.24; const p = i * 32; x.beginPath(); x.moveTo(p, 0); x.lineTo(p, 2048); x.moveTo(0, p); x.lineTo(2048, p); x.stroke(); }
  x.globalAlpha = 1; x.globalCompositeOperation = "destination-in";
  const g = x.createRadialGradient(1024, 1024, 100, 1024, 1024, 1010); g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(0.5, "rgba(0,0,0,.6)"); g.addColorStop(1, "rgba(0,0,0,0)");
  x.fillStyle = g; x.fillRect(0, 0, 2048, 2048);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function makeWorld(kind, st) {
  const virtual = kind === "virtual", pal = PAL[kind];
  const w = createPhysicalWorld("gallery-daylight", { floor: false, fogDensity: 0, shadowSpan: 9, fov: 30, exposure: virtual ? 1.0 : 1.06 });
  const { scene, camera, renderer, sun, hemi, rim } = w;
  renderer.setSize(st.W, st.H, false); camera.aspect = st.W / st.H;
  scene.environmentIntensity = virtual ? 0.5 : 0.55;
  const L0 = virtual ? { sun: 0xeef0ff, si: 1.9, pos: [5, 13, 8], hs: 0xc9ccff, hg: 0x5a5fd0, hi: 1.0, rim: 0x7cf3d4 } : { sun: 0xffe9c9, si: 2.5, pos: [-7, 12, 9], hs: 0xffffff, hg: 0xf0cda8, hi: 0.85, rim: 0xffd9b0 };
  const resetLight = () => { sun.color.set(L0.sun); sun.intensity = L0.si; sun.position.set(...L0.pos); hemi.color.set(L0.hs); hemi.groundColor.set(L0.hg); hemi.intensity = L0.hi; rim.color.set(L0.rim); };
  resetLight();
  const floorM = new THREE.ShadowMaterial({ opacity: virtual ? 0.34 : 0.2, color: virtual ? 0x14164f : 0x7a4a25 });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), floorM); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.34; floor.receiveShadow = true; scene.add(floor);
  let grid = null;
  if (virtual) { grid = new THREE.Mesh(new THREE.PlaneGeometry(64, 64), new THREE.MeshBasicMaterial({ map: gridTexture(), transparent: true, depthWrite: false, toneMapped: false })); grid.rotation.x = -Math.PI / 2; grid.position.y = -0.33; scene.add(grid); }
  const root = new THREE.Group(); scene.add(root);
  const station = buildStation(pal, virtual); root.add(station.group);
  const robot = buildRobot(pal); root.add(robot.group);
  const cups = Array.from({ length: 5 }, () => { const c = buildCup(); root.add(c.group); return c; });
  let crowd = null;
  return {
    kind, w, scene, camera, station, robot, root, sun, pal, bg: BG[kind].slice(), resetLight, floorM,
    apply(s) {
      robot.pose(s.robot);
      cups.forEach((c, i) => c.set(s.cups[i] || { visible: false, p: [0, 0, 0] }));
      station.tex.offset.x = -(s.belt || 0) / 1.55;
      const gl = s.goal ?? 0;
      station.goals.forEach((g, i) => { g.scale.setScalar(1 + (i === (s.goalIdx ?? 0) ? gl * 0.16 : 0)); });
      this.bg = (s.bg || BG[kind]).slice();
      resetLight(); station.slabM.color.set(s.slab || pal.slab);
      if (s.light) { sun.color.set(s.light.c); sun.intensity = s.light.i; sun.position.set(...s.light.p); hemi.intensity = s.light.h ?? L0.hi; }
      root.visible = true; if (crowd) crowd.group.visible = false;
      if (grid) grid.material.opacity = 1;
    },
    crowd(t, prog, tr, age) { // hundreds of stations at once
      if (!crowd) crowd = buildCrowd(this, pal);
      root.visible = false; crowd.group.visible = true; crowd.update(t, prog, tr, age);
      this.bg = BG[kind].slice(); resetLight();
    },
    shadow(span, map) {
      const c = sun.shadow.camera; if (c.right !== span) { c.left = c.bottom = -span; c.right = c.top = span; c.far = 200; c.updateProjectionMatrix(); }
      if (span > 20) sun.position.multiplyScalar(5);
    },
    tubes: [],
    tube(f, t0, t1, color, r, a) {
      if (t1 - t0 < 0.05 || a <= 0.01) return; const pts = []; for (let i = 0; i <= 60; i++) pts.push(V(...f(lerp(t0, t1, i / 60))));
      const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 90, r, 8), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: a, toneMapped: false })); scene.add(m); this.tubes.push(m);
    },
    draw(cam, clip = null, off = [0, 0]) {
      const k = st.isPortrait ? cam.pk ?? 1.95 : 1;
      const sh = st.isPortrait ? 0 : cam.dy ?? 0.32, look = V(...cam.look), pos = V(...cam.pos).sub(look).multiplyScalar(k).add(look);
      look.y -= sh; pos.y -= sh; camera.position.copy(pos); camera.lookAt(look);
      camera.setViewOffset(st.W, st.H, off[0], off[1], st.W, st.H); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
      const { ctx } = st; ctx.save();
      if (clip) { ctx.beginPath(); ctx.rect(...clip); ctx.clip(); }
      const g = ctx.createLinearGradient(0, 0, 0, st.H); g.addColorStop(0, this.bg[0]); g.addColorStop(1, this.bg[1]); ctx.fillStyle = g; ctx.fillRect(0, 0, st.W, st.H);
      renderer.render(scene, camera); ctx.drawImage(w.canvas, 0, 0, st.W, st.H); ctx.restore();
      this.tubes.forEach((m) => { scene.remove(m); m.geometry.dispose(); m.material.dispose(); }); this.tubes = [];
    },
    project(p) { const v = V(...p).project(camera); return { x: (v.x * 0.5 + 0.5) * st.W, y: (-v.y * 0.5 + 0.5) * st.H }; },
  };
}

const easeBack = (u) => { const x = clamp(u); return x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.3 * Math.pow(x - 1, 3) + 1.3 * Math.pow(x - 1, 2); };
function buildCrowd(W, pal) {
  const NX = 17, NZ = 17, N = NX * NZ, SX = 10.6, SZ = 7.4;
  const group = new THREE.Group(); W.scene.add(group);
  const pr = buildRobot(pal), pc = buildCup(); const ps = buildStation(pal, false);
  const parts = [];
  const collect = (root, tag) => root.traverse((o) => { if (o.isMesh) { let mat = o.material; if (o.material === ps.slabM) { mat = o.material.clone(); mat.color.set("#ffffff"); } const im = new THREE.InstancedMesh(o.geometry, mat, N); im.castShadow = o.castShadow; im.receiveShadow = o.receiveShadow; im.frustumCulled = false; group.add(im); parts.push({ src: o, im, tag, slab: o.material === ps.slabM }); } });
  collect(ps.group, "s"); collect(pr.group, "r"); collect(pc.group, "c");
  const rng = createRng(9), info = [];
  for (let i = 0; i < N; i++) { const gx = (i % NX) - 8, gz = Math.floor(i / NX) - 8; info.push({ x: gx * SX, z: gz * SZ, ph: gx || gz ? rng() * 4.4 : 0.6, r: rng(), d: Math.hypot(gx, gz) / 11.3, slot: Math.floor(rng() * 4) }); }
  const bad = new THREE.Color("#FF8E8A"), ok = new THREE.Color("#63E0BE"), col = new THREE.Color(), zero = new THREE.Matrix4().makeScale(0, 0, 0), m = new THREE.Matrix4(), T = new THREE.Matrix4();
  const vis = (o) => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
  return { group, update(t, prog, pickFn, age) { let all = true;
    ps.group.updateMatrixWorld(true);
    info.forEach((q, i) => {
      const learn = clamp((prog * 1.55 - q.d * 0.55 - q.r * 0.35) / 0.18), tt = (t * 1.6 + q.ph) % 4.6;
      const s = pickFn(tt, q.slot, learn > 0.5); pr.pose({ ...s.robot, eyes: learn > 0.5 ? "happy" : s.robot.eyes }); pc.set(s.cup);
      pr.group.updateMatrixWorld(true); pc.group.updateMatrixWorld(true);
      const ap = q.x || q.z ? easeBack((age - 0.35 - q.d * 1.9 - (q.z > 0 ? 1.0 : 0)) / 0.5) : 1; if (ap < 1) all = false; T.makeScale(ap, ap, ap).setPosition(q.x, (1 - ap) * -0.4, q.z);
      for (const p of parts) { if (p.tag === "s" && !p.slab && p.done) continue; if (p.tag !== "s" && !vis(p.src)) { p.im.setMatrixAt(i, zero); continue; } p.im.setMatrixAt(i, m.multiplyMatrices(T, p.src.matrixWorld)); if (p.slab) p.im.setColorAt(i, col.copy(bad).lerp(ok, learn)); }
    });
    for (const p of parts) { p.im.instanceMatrix.needsUpdate = true; if (p.im.instanceColor) p.im.instanceColor.needsUpdate = true; if (p.tag === "s") p.done = all; }
  } };
}

/* ---- motion ---- */
export function track(keys) {
  const raw = (t) => {
    if (t <= keys[0][0]) return keys[0]; const n = keys.length - 1; if (t >= keys[n][0]) return keys[n];
    let i = 0; while (t > keys[i + 1][0]) i++; const a = keys[i], b = keys[i + 1], u = smootherstep(a[0], b[0], t);
    return a.map((v, k) => (k ? lerp(v, b[k], u) : t));
  };
  return (t) => { const o = [0, 0, 0]; for (let j = -3; j <= 3; j++) { const r = raw(t + j * 0.035); o[0] += r[1]; o[1] += r[2]; o[2] += r[3]; } return { p: o.map((v) => v / 7), g: raw(t)[4] }; };
}
// one full pick and place. A, B = cup bottoms. returns tip/grip/cup at time t (s = speed)
export function pick(t, A, B, { s = 1, from = HOME, to = HOME, gh = GRAB, slip = null } = {}) {
  t *= s; const up = 1.15;
  const f = track([[0, ...from, 1], [0.75, A[0], A[1] + gh + up, A[2], 1], [1.3, A[0], A[1] + gh, A[2], 1], [1.42, A[0], A[1] + gh, A[2], 1], [1.62, A[0], A[1] + gh, A[2], 0], [1.75, A[0], A[1] + gh, A[2], 0], [2.3, A[0] * 0.86, A[1] + gh + up, A[2], 0],
    [3.0, B[0], B[1] + gh + up * 0.9, B[2], 0], [3.5, B[0], B[1] + gh, B[2], 0], [3.62, B[0], B[1] + gh, B[2], 0], [3.8, B[0], B[1] + gh, B[2], 1], [3.92, B[0], B[1] + gh, B[2], 1], [4.35, B[0], B[1] + gh + up, B[2], 1], [4.6, ...to, 1]]);
  const r = f(t); let cup = { p: A.slice(), tilt: 0 }, held = false;
  if (t >= 1.62 && t < 3.66) { const q = f(t).p; cup.p = [q[0], q[1] - gh, q[2]]; held = true; } else if (t >= 3.66) cup.p = B.slice();
  if (slip !== null && t > slip) {
    const q = f(slip).p, d = t - slip, y0 = q[1] - gh, tf = Math.sqrt((2 * y0) / 9); held = false;
    const v = 0.9; let y, x = q[0] + v * Math.min(d, tf + 0.55) * 0.8;
    if (d < tf) y = y0 - 4.5 * d * d; else { const e = d - tf, T1 = 0.42, T2 = 0.24; y = e < T1 ? 4 * 0.42 * (e / T1) * (1 - e / T1) : e < T1 + T2 ? 4 * 0.12 * ((e - T1) / T2) * (1 - (e - T1) / T2) : 0; }
    cup.p = [x, Math.max(0, y), q[2]]; cup.tilt = -(Math.PI / 2) * smootherstep(0, tf + 0.5, d);
  }
  return { tip: r.p, grip: r.g, cup, held, t };
}
