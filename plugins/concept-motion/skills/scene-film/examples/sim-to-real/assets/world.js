// The real workshop and the virtual practice floor. Only pose(t) moves anything, and it reads nothing but t.
import * as T from "./vendor/three.min.js";
import { clamp, lerp, seg, smooth, inOut3, out3, outBack, hash, keys, H, robotLinks, LINKS, Fleet, part, cyl, rbox, merge, gripFrame, at, fall, horiz } from "./lib.js";

const V = (x, y, z) => new T.Vector3(x, y, z), UP = V(0, 1, 0), Q0 = new T.Quaternion();
const M0 = new T.Matrix4();
const qy = (a) => new T.Quaternion().setFromAxisAngle(UP, a);

// ── Timetable (seconds) ──
export const DIVE1 = [5.9, 7.0], OUT1 = [23.2, 24.3], DIVE2 = [32.5, 33.5], OUT2 = [35.8, 36.8];
export const inVirtual = (t) => (t >= DIVE1[1] && t < OUT1[0]) || (t >= DIVE2[1] && t < OUT2[0]);
const DR = 14.4;

// ── Shared poses ──
const TA = -156, TB = -24, R = 1.97, YA = 0.5 + H, YB = 0.2 + H, OPEN = 0.44, GRAB = H;
const HOME = [-118, 1.6, 1.75, 0, OPEN];

const REAL = { body: "#f0641e", dark: "#2b2d30", panel: "#d94f10", metal: "#aeb4b8", pad: "#17181a" };
const SIM = { body: "#f3f1e8", dark: "#2f4a44", panel: "#f0641e", metal: "#cfd8d4", pad: "#20332e" };

function crush(g) { // crush it while it is still indexed, or the faces come out rough
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), up = (y + 0.31) / 0.62, n = Math.sin(x * 7 + z * 4) * Math.cos(z * 6 - y * 5);
    p.setXYZ(i, x * (1 + 0.14 * n) + up * up * 0.13, -0.31 + up * (0.6 - 0.26 * (0.5 + 0.5 * Math.sin(x * 6 + 1) * Math.cos(z * 5))), z * (1 + 0.13 * Math.sin(y * 8 + x * 5)));
  }
  g.computeVertexNormals(); return g;
}
function boxGeo(bad) {
  if (bad) return merge([part(crush(new T.BoxGeometry(0.62, 0.62, 0.62, 16, 16, 16)), "#ffffff"), part(crush(new T.BoxGeometry(0.13, 0.645, 0.645, 4, 16, 16)), "#d8d2c4")]);
  return merge([part(rbox(0.62, 0.62, 0.62, 0.025), "#ffffff"), part(new T.BoxGeometry(0.13, 0.628, 0.628), "#d8d2c4"), part(new T.BoxGeometry(0.2, 0.16, 0.632), "#fffdf4", 0.17, -0.12)]);
}
const padGeo = () => merge([part(rbox(4.7, 0.06, 4.3, 0.03), "#ffffff", 0, 0.0, 0.1)]);
const standGeo = (c1, c2) => merge([part(rbox(0.96, 0.08, 0.96, 0.02), c1, 0, 0.46), part(rbox(0.8, 0.4, 0.8, 0.02), c2, 0, 0.21)]);
function palletGeo(c) {
  const a = []; for (let i = 0; i < 5; i++) a.push(part(rbox(1.1, 0.05, 0.18, 0.01), c, 0, 0.175, -0.44 + i * 0.22));
  for (const x of [-0.45, 0, 0.45]) a.push(part(rbox(0.12, 0.13, 1.06, 0.01), c, x, 0.085)); return merge(a);
}
const wedgeGeo = (c) => { const s = new T.Shape(); s.moveTo(-0.34, 0); s.lineTo(0.34, 0); s.lineTo(0.34, 0.68 * Math.tan(24 * Math.PI / 180)); s.closePath(); const g = new T.ExtrudeGeometry(s, { depth: 0.7, bevelEnabled: false }); g.translate(0, 0, -0.35); return merge([part(g, c)]); };
export const TILT = 24, YT = 0.5 + 0.34 * Math.tan(TILT * Math.PI / 180) + H / Math.cos(TILT * Math.PI / 180);

const std = (o) => new T.MeshStandardMaterial({ roughness: 0.55, metalness: 0, ...o });
function mesh(scene, geo, mat, x = 0, y = 0, z = 0, cast = true) { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; scene.add(m); return m; }

function canvasTex(w, h, draw, rep) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 16; if (rep) { t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(rep, rep); } return t;
}

// The policy module: a small network inside a clear cube
function policyModule() {
  const g = new T.Group(), shell = new T.Mesh(rbox(1, 1, 1, 0.12, 5), new T.MeshPhysicalMaterial({ color: "#0c6b50", roughness: 0.12, transparent: true, opacity: 0.88, clearcoat: 1, depthWrite: false, emissive: "#0a5a44", emissiveIntensity: 0.2 }));
  const bar = new T.MeshStandardMaterial({ color: "#eafff6", roughness: 0.4 });
  for (const [a, b] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) for (const ax of [0, 1, 2]) {
    const m = new T.Mesh(rbox(ax === 0 ? 1.04 : 0.07, ax === 1 ? 1.04 : 0.07, ax === 2 ? 1.04 : 0.07, 0.03), bar);
    m.position.set(ax === 0 ? 0 : a * 0.485, ax === 1 ? 0 : (ax === 0 ? a : b) * 0.485, ax === 2 ? 0 : b * 0.485); m.castShadow = true; g.add(m);
  }
  const L = [[-0.28, [-0.26, 0, 0.26]], [0, [-0.33, -0.11, 0.11, 0.33]], [0.28, [-0.17, 0.17]]], nodes = [], pts = [];
  const wire = new T.MeshBasicMaterial({ color: "#8df0cb", transparent: true });
  L.forEach(([x, ys], li) => ys.forEach((y, j) => { const m = new T.Mesh(new T.SphereGeometry(0.075, 20, 14), new T.MeshStandardMaterial({ color: "#ffffff", emissive: "#38e8a8", emissiveIntensity: 0.4, roughness: 0.4, transparent: true })); m.position.set(x, y, 0.0); m.renderOrder = 6; g.add(m); nodes.push([m, li]); pts.push([li, V(x, y, 0)]); }));
  for (const [a, p] of pts) for (const [b, q] of pts) if (b === a + 1) { const m = new T.Mesh(cyl(0.013, 0.013, p.distanceTo(q), 6), wire); m.position.copy(p).lerp(q, 0.5); m.quaternion.setFromUnitVectors(UP, q.clone().sub(p).normalize()); m.renderOrder = 6; g.add(m); }
  g.add(shell); shell.renderOrder = 5;
  g.pulse = (t, amt) => { for (const [m, li] of nodes) m.material.emissiveIntensity = 0.35 + amt * 2.4 * Math.max(0, Math.sin(t * 9 - li * 1.5)) ** 4; };
  return g;
}

// A recorded failure: a box in a red frame
function ghost(scene) {
  const g = new T.Group(), b = new T.MeshBasicMaterial({ color: "#ff3b45" });
  for (const [a, c] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) for (const ax of [0, 1, 2]) {
    const m = new T.Mesh(new T.BoxGeometry(ax === 0 ? 0.68 : 0.045, ax === 1 ? 0.68 : 0.045, ax === 2 ? 0.68 : 0.045), b);
    m.position.set(ax === 0 ? 0 : a * 0.33, ax === 1 ? 0 : (ax === 0 ? a : c) * 0.33, ax === 2 ? 0 : c * 0.33); g.add(m);
  }
  g.add(new T.Mesh(new T.BoxGeometry(0.62, 0.62, 0.62), new T.MeshBasicMaterial({ color: "#ff5a5f", transparent: true, opacity: 0.35, depthWrite: false })));
  scene.add(g); return g;
}

function lights(scene, size) {
  const mkL = () => { const l = new T.DirectionalLight("#fff", 1); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.025; const c = l.shadow.camera; c.left = c.bottom = -size; c.right = c.top = size; c.near = 1; c.far = 90; scene.add(l, l.target); return l; };
  const key = mkL(), sky = mkL();
  const set = (l, dir, c) => { l.target.position.copy(c); l.position.copy(c).addScaledVector(dir, 40); l.target.updateMatrixWorld(); };
  return {
    key, sky,
    // Per exposure, one point on the sun's disc and one on the sky -> averaged: soft shadows and shade in corners
    sample(i, n, dir, center, soft, extent) {
      const u = (i + 0.5) / n, a = i * 2.399963, r = Math.sqrt(u);
      const x = V(1, 0, 0).cross(dir).normalize(), y = dir.clone().cross(x);
      set(key, dir.clone().addScaledVector(x, r * Math.cos(a) * soft).addScaledVector(y, r * Math.sin(a) * soft).normalize(), center);
      const v = ((i * 0.618034) % 1) * 0.9, rr = Math.sqrt(v), b = i * 2.399963 * 1.7 + 0.5;
      set(sky, V(rr * Math.cos(b), Math.sqrt(1 - v), Math.abs(rr * Math.sin(b)) * 0.9 + 0.1).normalize(), center);
      for (const l of [key, sky]) { const c = l.shadow.camera; if (c.right !== extent) { c.left = c.bottom = -extent; c.right = c.top = extent; c.updateProjectionMatrix(); } }
    },
  };
}

// ── One attempt to pick a box up ──
// kind: ok | slip | push | tiltslip | tiltok. u is 0..1, D is seconds
const A0 = at(TA, R, YA), B0 = at(TB, R, YB), AT = at(TA, R, YT, TILT);
function attempt(kind, u, D, topY = YB) {
  const tilt = kind.startsWith("tilt"), good = kind === "ok" || kind === "tiltok", ph = kind === "tiltok" ? TILT : 0, ya = tilt ? YT : YA;
  let K, us = 0.5;
  if (kind === "push") K = [[0, HOME], [0.2, [TA, 1.1, 1.25, 0, 0.2]], [0.3, [TA, 1.12, YA, 0, 0.2]], [0.48, [TA, 1.62, YA, 0, 0.2]], [0.62, [TA, 1.5, 1.15, 0, 0.3]], [0.75, [TA, 1.5, 1.1, 0, 0.3]], [1, HOME]];
  else if (good) K = [[0, HOME], [0.15, [TA, R, 1.6, ph, OPEN]], [0.27, [TA, R, ya, ph, OPEN]], [0.33, [TA, R, ya, ph, GRAB]], [0.46, [TA + 6, 1.92, 1.75, ph, GRAB]], [0.67, [TB, R, Math.max(1.4, topY + 0.5), 0, GRAB]], [0.78, [TB, R, topY, 0, GRAB]], [0.83, [TB, R, topY, 0, OPEN]], [0.9, [TB, R, topY + 0.7, 0, OPEN]], [1, HOME]];
  else K = [[0, HOME], [0.15, [TA, R, 1.6, 0, OPEN]], [0.27, [TA, R, ya, 0, OPEN]], [0.33, [TA, R, ya, 0, GRAB]], [0.46, [TA + 10, 1.95, 1.7, 0, GRAB]], [0.55, [TA + 32, 1.95, 1.8, 0, GRAB - 0.1]], [0.68, [TA + 36, 1.9, 1.35, 0, 0.2]], [0.8, [TA + 36, 1.9, 1.35, 0, 0.2]], [1, HOME]];
  const pose = keys(u, K);
  let b = tilt ? { p: AT.p.clone(), q: AT.q.clone() } : { p: A0.p.clone(), q: A0.q.clone() }, flash = 0;
  if (kind === "push") {
    const uc = 0.42;
    if (u > 0.36) {
      const r = R + Math.max(0, keys(Math.min(u, uc + 0.02), K)[1] - 1.45 + 0.02) * 1.0;
      b = at(TA, r, YA);
      if (u > uc) { const d = V(Math.cos(TA * Math.PI / 180), 0, -Math.sin(TA * Math.PI / 180)); b = fall(b.p, b.q, d.clone().multiplyScalar(1.5).setY(0.7), horiz(d), 1, (u - uc) * D); flash = b.hit > 0 ? -Math.exp(-b.hit * 1.6) : 0; }
    }
  } else if (u >= 0.33) {
    if (good) { b = u < 0.83 ? gripFrame(pose) : at(TB, R, topY); if (u >= 0.8) flash = Math.exp(-(u - 0.8) * D * 1.3); }
    else {
      const off = tilt ? TILT * (1 + seg(u, 0.4, us)) : 0;
      const g = gripFrame([...keys(Math.min(u, us), K).slice(0, 3), off, 0]);
      b = g;
      if (u > us) { const th = pose[0] * Math.PI / 180, d = V(Math.cos(th) * 0.4 + 0.5, 0, -Math.sin(th) * 0.4 + 0.7); b = fall(g.p, g.q, d.clone().setY(0.4), horiz(d), 1 + (tilt ? 0 : 1), (u - us) * D); flash = b.hit > 0 ? -Math.exp(-b.hit * 1.6) : 0; }
    }
  }
  return { pose, b, flash };
}

// ═════════════ virtual ═════════════
export function virtualWorld(env) {
  const scene = new T.Scene(), BG = new T.Color("#1c7a64");
  scene.background = BG.clone(); scene.fog = new T.Fog(BG.clone(), 26, 62); scene.environment = env; scene.environmentIntensity = 0.32;
  const camera = new T.PerspectiveCamera(30, 16 / 9, 0.1, 200), L = lights(scene, 12);
  const grid = canvasTex(1024, 1024, (c, w) => {
    c.fillStyle = "#1f7f68"; c.fillRect(0, 0, w, w); c.strokeStyle = "#5fb8a0"; c.lineWidth = 5;
    for (let i = 0; i <= 5; i++) { const p = i * w / 5; c.beginPath(); c.moveTo(p, 0); c.lineTo(p, w); c.moveTo(0, p); c.lineTo(w, p); c.stroke(); }
    c.strokeStyle = "#a6e0cf"; c.lineWidth = 12; c.strokeRect(0, 0, w, w);
  }, 50);
  const floor = mesh(scene, new T.PlaneGeometry(200, 200), std({ map: grid, roughness: 0.85 }), 0, 0, 0, false); floor.rotation.x = -Math.PI / 2;

  const CO = 11, RO = 8, N = CO * RO, DX = 5.2, DZ = 5.0, mat = std({ vertexColors: true, roughness: 0.42 });
  const geos = { ...robotLinks(SIM), box: boxGeo(), pad: padGeo(), stand: standGeo("#e8f2ee", "#7fb8a8"), pallet: palletGeo("#dcebe5"), wedge: wedgeGeo("#5f7d76") };
  const F = new Fleet(geos, mat, N, scene, [...LINKS, "box", "pad", "stand", "pallet", "wedge"]);
  const cells = []; for (let r = 0; r < RO; r++) for (let c = 0; c < CO; c++) cells.push({ x: (c - 5) * DX, z: -r * DZ, c: c - 5, r });
  cells.sort((a, b) => Math.hypot(a.c, a.r) - Math.hypot(b.c, b.r));  // number 0 is the one we follow
  const col = new T.Color(), YEL = new T.Color("#ffc233"), PAD = new T.Color("#3f9f88"), RED = new T.Color("#e5383b"), OK = new T.Color("#e9fff5");
  const PAL = ["#ffc233", "#ff8f3a", "#f7f3e3", "#c98c4a", "#6b7780"].map((c) => new T.Color(c));
  // The surface of its stand (friction)
  const ice = mesh(scene, rbox(1.75, 0.09, 1.35, 0.03), new T.MeshPhysicalMaterial({ color: "#bfeaff", roughness: 0.04, clearcoat: 1 }));
  const rough = mesh(scene, rbox(1.75, 0.09, 1.35, 0.03), std({ roughness: 1, map: canvasTex(512, 512, (c, w) => { c.fillStyle = "#3b3f42"; c.fillRect(0, 0, w, w); c.fillStyle = "#8b9296"; for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { c.beginPath(); c.arc(32 + i * 64, 32 + j * 64, 19, 0, 7); c.fill(); } }) }));
  for (const m of [ice, rough]) { m.position.copy(at(TA, R + 0.16, 0.485).p); m.quaternion.copy(at(TA, R, 0.5).q); }
  const iron = mesh(scene, merge([part(rbox(0.66, 0.66, 0.66, 0.05), "#3c4248"), part(rbox(0.68, 0.1, 0.68, 0.02), "#23272b", 0, 0.2), part(rbox(0.68, 0.1, 0.68, 0.02), "#23272b", 0, -0.2)]), std({ vertexColors: true, metalness: 0.55, roughness: 0.4 }));
  const foam = mesh(scene, boxGeo(), std({ vertexColors: true, color: "#ffffff", roughness: 0.9 }));
  const mod = policyModule(); scene.add(mod);
  const motes = new T.InstancedMesh(new T.SphereGeometry(0.13, 14, 10), new T.MeshBasicMaterial({ color: "#d6ffee" }), N * 2); motes.frustumCulled = false; scene.add(motes);
  const ghosts = [0, 1, 2].map(() => ghost(scene));

  const cam = [
    [0, [0, 3.0, 11.6, 0, 2.05, 0]], [9.8, [0.5, 2.8, 10.6, 0, 1.95, 0]], [11.7, [-3.6, 7.6, 17.5, 0.2, 4.7, -6.5]], [13.15, [-2.6, 7.4, 17, 0.3, 4.55, -6.5]],
    [14.2, [-0.4, 2.9, 10.2, -1.2, 2.02, 0]], [20.4, [-1.5, 2.8, 10.0, -1.2, 2.02, 0]], [21.3, [4.4, 6.2, 15.5, -0.2, 3.7, -3.5]], [22.0, [3.9, 6.1, 15.4, -0.2, 3.7, -3.5]],
    [23.0, [0, 5.0, 14.2, 0, 2.9, 0]], [24.4, [0, 5.0, 14.2, 0, 2.9, 0]], [26.5, [-3.4, 8.2, 17, 0.2, 1.8, -6.5]], [32.3, [-3.0, 8.0, 17, 0.2, 1.8, -6.5]],
    [33.5, [0, 5.0, 14.8, 0, 3.0, 0]], [35.7, [0, 4.9, 14.4, 0, 2.95, 0]], [37.4, [-3.0, 6.0, 13.5, 0.2, 1.2, -3]], [40, [-2.8, 5.9, 13.3, 0.2, 1.2, -3]]].map(([t, v]) => [t, v, inOut3]);
  const HUB = V(0, 3.55, 0.9), EXIT = V(0.9, 4.0, 9.2);
  const center = V(0, 0, 0), dir = V(0, 1, 0), pm = new T.Matrix4();

  // Domain randomisation: the one robot picks once every 0.75 s
  const LIGHTS = [{ d: [-0.9, 0.55, 0.5], c: "#ffb067", k: 3.6, s: 0.5, bg: "#8f5637" }, { d: [0.95, 0.5, -0.15], c: "#9fc4ff", k: 2.6, s: 0.35, bg: "#3f6f9c" }, { d: [0.05, 1, 0.35], c: "#fff6df", k: 4.6, s: 1.5, bg: "#2f8a74" }];
  function heroDR(t) {
    const s = t - DR; let th = TA, r = R, y = YA, top = 1.75, u, look = "std", light = null, sag = 0;
    if (s < 4.5) { u = (s % 0.75) / 0.75; const n = Math.floor(s / 0.75 + 1e-6);
      if (n < 2) light = LIGHTS[Math.min(2, Math.floor(s / 0.5 + 1e-6))];
      else if (n === 2) look = "ice"; else if (n === 3) look = "rough"; else if (n === 4) { look = "iron"; top = 1.2; } else { look = "foam"; top = 2.0; }
    } else { const n = Math.min(2, Math.floor((s - 4.5) / 0.5 + 1e-6)); u = clamp(((s - 4.5) - n * 0.5) / 0.5); th = [-172, -118, -62][n]; r = [2.15, 1.75, 2.05][n]; look = "pos"; }
    const slide = look === "ice" ? 0.42 * out3(seg(u, 0.3, 0.55)) : 0;
    const y0 = 1.55, K = [[0, [th, r, y0, 0, OPEN]], [0.3, [th, r, y, 0, OPEN]], [0.42, [th, r, y, 0, look === "ice" ? OPEN : GRAB]], [0.58, [th, r + (look === "ice" ? 0.42 : 0), y, 0, look === "ice" ? OPEN - 0.02 : GRAB]], [0.64, [th, r + (look === "ice" ? 0.42 : 0), y, 0, GRAB]], [1, [th, r + (look === "ice" ? 0.2 : 0), look === "pos" ? 1.35 : top, 0, GRAB]]];
    let pose = keys(u, K); const tg = look === "ice" ? 0.64 : 0.42;
    if (look === "iron" && u > 0.58) pose[2] += 0.035 * Math.sin(t * 60) * (1 - u); // heavy, so it trembles
    const b = u < tg ? at(th, r + slide, y) : gripFrame(pose);
    return { pose, b, look, light, th, r };
  }

  const hidden = V(0, 0, 0);
  function pose(t, i, n) {
    const c = keys(t, cam); camera.position.set(c[0], c[1], c[2]); camera.lookAt(c[3], c[4], c[5]); camera.updateMatrixWorld();
    const wide = smooth(seg(t, 9.8, 11.4)) * (1 - smooth(seg(t, 13.5, 14.4))) + smooth(seg(t, 20.4, 21.3));
    const dr = t >= DR && t < DR + 6 ? heroDR(t) : null, vary = t >= DR + 6 && t < 33.2, tiltPhase = t >= 33.0 && t < 36.4;
    let kd = [-0.55, 1, 0.62], kc = "#fff1d8", ki = 3.0, si = 1.55, bg = "#1c7a64";
    if (dr?.light) { kd = dr.light.d; kc = dr.light.c; ki = dr.light.k; si = dr.light.s; bg = dr.light.bg; }
    dir.set(...kd).normalize(); L.key.color.set(kc); L.key.intensity = ki; L.sky.intensity = si; L.sky.color.set("#dffaf2");
    scene.background.set(bg); scene.fog.color.set(bg); scene.environmentIntensity = dr?.light ? 0.16 : 0.32;
    center.set(c[3], 0, c[5] - wide * 3); L.sample(i, n, dir, center, 0.13, wide > 0.02 ? 24 : 9);

    const only = t < 10.0;
    for (let k = 0; k < N; k++) {
      const ce = cells[k], h = hash(k + 1), born = k === 0 ? 0 : 10.0 + Math.hypot(ce.c, ce.r) * 0.13 + h * 0.15;
      const back = DR + 5.85 + Math.hypot(ce.c, ce.r) * 0.05, grow = k === 0 ? 1 : t < 13.9 ? outBack(seg(t, born, born + 0.5)) * (1 - smooth(seg(t, 13.5, 13.95))) : outBack(seg(t, back, back + 0.4));
      if ((only && k) || grow <= 0) { for (const key in F.m) F.put(key, k, hidden, Q0, 0); continue; }
      const root = V(ce.x, 0.03, ce.z); let st, bs = 1, bc = YEL, build = null, boxOn = true, surf = null, showStd = true;
      if (k === 0 && t < 8.7) {
        build = LINKS.map((_, j) => seg(t, 6.95 + j * 0.13, 7.4 + j * 0.13)); boxOn = t >= 8.1;
        st = { pose: HOME, b: { p: A0.p.clone().add(V(0, 1.6 * (1 - seg(t, 8.1, 8.42) ** 2), 0)), q: A0.q }, flash: 0 };
      } else if (k === 0 && t < 13.9) {
        const E = [[8.7, 1.55, "push"], [10.25, 1.75, "slip"], [12.0, 1.9, "ok"]], e = E.findLast((x) => t >= x[0]); st = attempt(e[2], clamp((t - e[0]) / e[1]), e[1]);
      } else if (k === 0 && t < DR) st = { pose: HOME.map((v, j) => lerp(v, [TA, R, 1.55, 0, OPEN][j], smooth(seg(t, 13.9, DR)))), b: { p: A0.p, q: A0.q }, flash: 0 };
      else if (k === 0 && dr) { st = { pose: dr.pose, b: dr.b, flash: 0 }; surf = dr; showStd = !(dr.look === "iron" || dr.look === "foam"); }
      else if (tiltPhase) {
        // The failure that came back: every robot practises the tilted box
        const s = t - 33.55 - (k % 3) * 0.06, first = s < 0.95;
        st = first ? attempt("tiltslip", clamp(0.2 + s / 1.35, 0.2, 1), 1.35) : attempt("tiltok", clamp(0.0 + (s - 0.95) / 1.45), 1.45);
        if (first && s > 0.8) { const m = smooth(seg(s, 0.8, 0.95)); st.pose = st.pose.map((v, j) => lerp(v, HOME[j], m)); }
        st.tilt = true;
        if (s < 0) { st.b.p.y += 2.2 * seg(-s, 0, 0.5); }
      } else {
        const D = 2.3 + h * 0.7, tt = t - (k === 0 ? DR + 6 : born) + (k ? h * D : 0), cyc = Math.floor(tt / D), u = tt / D - cyc, z = hash(k * 13.7 + cyc * 7.3);
        const p = t < 14 ? 0.12 + 0.6 * seg(t, 10.5, 13.5) : t < 33 ? 0.75 : 0.3;
        st = attempt(z < p ? "ok" : hash(z * 91) < 0.5 ? "slip" : "push", u, D);
        bs = Math.min(1, u / 0.07, (1 - u) / 0.07); bs = Math.max(0, bs);
        if (vary) { const v = hash(k * 3.1 + cyc * 5.7), w = hash(k * 8.3 + cyc * 2.9); bc = PAL[Math.floor(v * 5)]; bs *= 0.78 + 0.22 * w; }
      }
      const dy = k === 0 ? 0 : 0;
      pm.compose(root, Q0, V(grow, grow, grow));
      F.robot(k, pm, st.pose, build);
      const place = (key, p, q, s) => F.put(key, k, V(root.x + p.x * grow, root.y + p.y * grow + dy, root.z + p.z * grow), q, s);
      const g2 = k === 0 ? outBack(seg(t, 6.9, 7.3)) : grow, g3 = k === 0 ? outBack(seg(t, 7.75, 8.1)) : grow;
      const sp = surf && surf.look === "pos" ? at(surf.th, surf.r, 0) : at(TA, R, 0);
      place("pad", V(0, 0, 0), Q0, V(g2, g2, g2)); place("stand", sp.p, sp.q, g3); place("pallet", at(TB, R, 0).p, at(TB, R, 0).q, g3);
      place("wedge", at(TA, R, 0.5).p, at(TA, R, 0).q, st.tilt ? grow : 0);
      place("box", st.b.p, st.b.q, boxOn && showStd ? grow * bs : 0);
      col.copy(PAD); if (st.flash < 0) col.lerp(RED, Math.min(1, -st.flash * 1.9)); else if (st.flash > 0) col.lerp(OK, st.flash); F.m.pad.setColorAt(k, col); F.m.box.setColorAt(k, bc);
    }
    F.flush();
    const lk = dr?.look; ice.visible = lk === "ice"; rough.visible = lk === "rough"; iron.visible = lk === "iron"; foam.visible = lk === "foam";
    for (const m of [iron, foam]) if (m.visible) { m.position.copy(dr.b.p); m.position.y += 0.03; m.quaternion.copy(dr.b.q); }

    // Experience gathers into a policy
    const on = t > 21.9 && t < 23.6; motes.visible = on;
    if (on) for (let k = 0; k < N * 2; k++) {
      const ce = cells[k % N], h = hash(k * 2.3), a = 21.95 + h * 0.5, u = smooth(seg(t, a, a + 0.75)), p = V(ce.x, 1.6, ce.z).lerp(HUB, u); p.y += Math.sin(u * Math.PI) * 1.6;
      const s = u <= 0 || u >= 1 ? 0 : 0.6 + 0.8 * Math.sin(u * Math.PI); motes.setMatrixAt(k, pm.compose(p, Q0, V(s, s, s)));
    }
    motes.instanceMatrix.needsUpdate = true;
    mod.visible = t > 22.2 && t < 23.9;
    if (mod.visible) { const e = smooth(seg(t, 23.15, 23.9)); mod.position.copy(HUB).lerp(EXIT, e); mod.scale.setScalar(1.15 * outBack(seg(t, 22.25, 22.85)) * lerp(1, 0.75, e) + 0.001); mod.rotation.set(0.12, -0.5 + (t - 22.2) * 0.75, 0); mod.pulse(t, 1); }
    ghosts.forEach((g, k) => { const s = 33.15 + k * 0.07; g.visible = t > s && t < 33.62; if (g.visible) { const e = smooth(seg(t, s, 33.6)), x = [0, -1, 1][k] * DX, a = AT.p; g.position.set(lerp(x * 0.3 + 0.5, x + a.x, e), lerp(3.2, a.y + 0.03, e), lerp(9, a.z, e)); g.quaternion.copy(qy(t * 5)).slerp(AT.q, e); } });
    scene.updateMatrixWorld(true);
  }
  return { scene, camera, pose, EXIT, mod };
}

// ═════════════ real ═════════════
export function realWorld(env, screenTex, vw) {
  const scene = new T.Scene(); scene.background = new T.Color("#c4d0d3"); scene.environment = env; scene.environmentIntensity = 0.34;
  const camera = new T.PerspectiveCamera(30, 16 / 9, 0.05, 200), L = lights(scene, 9), mat = std({ vertexColors: true, roughness: 0.42 });
  const X = Math.PI / 2;
  // The room
  const conc = canvasTex(1024, 1024, (c, w) => { c.fillStyle = "#b3b0a8"; c.fillRect(0, 0, w, w); for (let i = 0; i < 5000; i++) { c.fillStyle = `rgba(${hash(i) > 0.5 ? "255,255,255" : "70,66,60"},${0.02 + hash(i + 9) * 0.035})`; const r = 2 + hash(i * 3) * 16; c.beginPath(); c.arc(hash(i * 1.7) * w, hash(i * 2.9) * w, r, 0, 7); c.fill(); } }, 5);
  const fl = mesh(scene, new T.PlaneGeometry(60, 60), std({ map: conc, roughness: 0.7 }), 0, 0, 0, false); fl.rotation.x = -X;
  mesh(scene, new T.BoxGeometry(60, 14, 0.3), std({ color: "#c2ced1", roughness: 0.95 }), 0, 7, -3.65);
  mesh(scene, new T.BoxGeometry(60, 1.25, 0.06), std({ color: "#7f999d", roughness: 0.8 }), 0, 0.625, -3.48);
  mesh(scene, new T.BoxGeometry(60, 0.05, 0.1), std({ color: "#e9efef" }), 0, 1.27, -3.46);
  const tape = std({ color: "#f5c518", roughness: 0.7 });
  for (const [w, d, x, z] of [[6, 0.12, 0, 2.05], [6, 0.12, 0, -1.6], [0.12, 3.77, -3, 0.22], [0.12, 3.77, 3, 0.22]]) mesh(scene, new T.BoxGeometry(w, 0.012, d), tape, x, 0.006, z, false);
  // Shelf
  const wood = "#8d6a45", sh = [];
  for (const y of [0.1, 1.05, 2.0]) sh.push(part(rbox(2.4, 0.07, 0.8, 0.01), "#d9dedd", 0, y)); for (const x of [-1.15, 1.15]) for (const z of [-0.35, 0.35]) sh.push(part(rbox(0.07, 2.1, 0.07, 0.01), "#4b575b", x, 1.05, z));
  const shelf = mesh(scene, merge(sh), mat, -5.0, 0, -2.8);
  // Clock
  const clock = new T.Group(); clock.position.set(5.15, 4.12, -3.42); scene.add(clock);
  const cm = (g, c, z, o = {}) => { const m = new T.Mesh(g, std({ color: c, ...o })); m.position.z = z; m.castShadow = true; clock.add(m); return m; };
  const rim = cm(cyl(0.6, 0.6, 0.12, 64), "#2b2d30", 0); rim.rotation.x = X; const face = cm(cyl(0.53, 0.53, 0.13, 64), "#fbfbf7", 0.005); face.rotation.x = X;
  for (let i = 0; i < 12; i++) { const m = cm(new T.BoxGeometry(0.03, i % 3 ? 0.06 : 0.12, 0.01), "#2b2d30", 0.075); const a = i * X / 3; m.position.x = Math.sin(a) * 0.44; m.position.y = Math.cos(a) * 0.44; m.rotation.z = -a; }
  const hand = (l, w, c, z) => { const g = new T.BoxGeometry(w, l, 0.015); g.translate(0, l / 2 - 0.05, 0); return cm(g, c, z); };
  const hh = hand(0.31, 0.05, "#2b2d30", 0.09), mh = hand(0.44, 0.032, "#e5383b", 0.11);
  // Monitor
  const mon = new T.Group(); mon.position.set(4.6, 1.95, -0.7); mon.rotation.y = -0.2; scene.add(mon);
  const add = (g, m, x, y, z) => { const o = new T.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; mon.add(o); return o; };
  const SW = 3.2, SH = 1.8, black = std({ color: "#25282b", roughness: 0.4 });
  add(rbox(SW + 0.14, SH + 0.14, 0.12, 0.04), black, 0, 0, -0.075); add(rbox(0.18, 1.3, 0.1, 0.02), black, 0, -1.25, -0.15); add(rbox(1.7, 0.06, 0.8, 0.02), black, 0, -1.92, -0.1);
  const screen = new T.Mesh(new T.PlaneGeometry(SW, SH), new T.MeshBasicMaterial({ map: screenTex })); screen.position.z = 0.0; mon.add(screen); mon.updateMatrixWorld(true);
  // Robot and props
  const geos = { ...robotLinks(REAL), box: boxGeo(), bad: boxGeo(true), stand: standGeo("#dfe4e4", "#6d7b80"), pallet: palletGeo("#c39a63"), wedge: wedgeGeo("#5b676b"), debris: robotLinks(REAL).fr };
  const F = new Fleet(geos, mat, 14, scene, [...LINKS, "box", "bad", "stand", "pallet", "wedge", "debris"]); for (const k of LINKS) F.m[k].count = 1; for (const k of ["stand", "pallet", "wedge", "debris"]) F.m[k].count = 1;
  const CARD = new T.Color("#d9a566"), white = new T.Color("#fff"); for (let i = 0; i < 14; i++) { F.m.box.setColorAt(i, i > 7 ? new T.Color(["#cf9a5c", "#e0b47a", "#c48d52"][i % 3]) : CARD); F.m.bad.setColorAt(i, CARD); }
  const cone = new T.Group(), cg = [part(rbox(0.56, 0.05, 0.56, 0.02), "#26282a", 0, 0.025), part(cyl(0.05, 0.21, 0.72), "#ff6a1a", 0, 0.41), part(cyl(0.098, 0.137, 0.17), "#ffffff", 0, 0.47)]; const cmesh = new T.Mesh(merge(cg), mat); cmesh.castShadow = cmesh.receiveShadow = true; cmesh.position.y = 0; cone.add(cmesh); scene.add(cone);
  // The camera (sensor)
  const tri = [part(cyl(0.035, 0.035, 1.0), "#33383b", 0, 1.8)]; for (let i = 0; i < 3; i++) { const a = i * X * 4 / 3 + 0.5, g = cyl(0.03, 0.03, 1.55); tri.push(part(g, "#33383b", Math.cos(a) * 0.27, 0.72, Math.sin(a) * 0.27, Math.sin(a) * 0.36, 0, -Math.cos(a) * -0.36)); }
  const CAMP = V(-3.35, 2.5, -0.75); mesh(scene, merge(tri), mat, CAMP.x, 0, CAMP.z);
  const eye = new T.Group(); eye.position.copy(CAMP); scene.add(eye);
  const em = new T.Mesh(merge([part(rbox(0.46, 0.4, 0.6, 0.05), "#f4f6f6", 0, 0, -0.1), part(cyl(0.16, 0.18, 0.2), "#25282b", 0, 0, 0.28, X), part(cyl(0.12, 0.12, 0.02), "#7ea9c4", 0, 0, 0.385, X), part(rbox(0.1, 0.05, 0.02, 0.005), "#e5383b", 0.14, 0.13, 0.2)]), mat); em.castShadow = true; eye.add(em);
  const cone4 = new T.ConeGeometry(0.62, 1, 4, 1, true); cone4.rotateY(Math.PI / 4); cone4.translate(0, -0.5, 0); cone4.rotateX(-X);
  const beam = new T.Mesh(cone4, new T.MeshBasicMaterial({ color: "#3fe0a5", transparent: true, opacity: 0.26, side: T.DoubleSide, depthWrite: false })); eye.add(beam);
  const beads = new T.InstancedMesh(new T.SphereGeometry(0.05, 12, 8), new T.MeshBasicMaterial({ color: "#0fb57c" }), 60); beads.frustumCulled = false; scene.add(beads);
  // The policy module and its dock
  const DOCK = V(0.0, 0.44, 0.98); mesh(scene, merge([part(rbox(0.74, 0.16, 0.66, 0.03), "#2b2d30", 0, 0.09, 0.98), part(rbox(0.3, 0.12, 0.4, 0.02), "#2b2d30", 0, 0.08, 0.6)]), mat);
  const mod = policyModule(); scene.add(mod);
  const ring = mesh(scene, new T.TorusGeometry(0.535, 0.04, 12, 64), std({ color: "#5a5f63", emissive: "#25e59c", emissiveIntensity: 0 }), 0, 0.475, 0); ring.rotation.x = X;
  const ghosts = [0, 1].map(() => ghost(scene));

  // ── Acting ──
  const A = (th, r, y, tl = 0, g = OPEN) => [th, r, y, tl, g], lin = (x) => x, fast = (x) => x * x, S = [];
  const K1 = [[0, A(-152, 1.96, 1.18)], [0.3, A(TA, R, YA)], [0.5, A(TA, R, YA, 0, GRAB)], [1.05, A(-134, 1.95, 1.75, 0, GRAB)], [1.3, A(-122, 1.95, 1.9, 0, 0.2)], [1.75, A(-121, 1.9, 1.5, 0, 0.2)], [2.1, A(-121, 1.9, 1.5, 0, 0.26)], [3.0, A(TA, R, 1.75)], [3.3, A(TA, R + 0.12, 0.98, 0, OPEN), fast], [3.48, A(TA, R, 1.5, 0, OPEN), out3], [3.95, A(TA, R, 1.42)], [4.3, A(TA, R + 0.2, YA, 0, 0.36)], [4.5, A(TA, R + 0.16, YA + 0.03, 0, 0.27)], [4.72, A(-164, 1.95, 1.25, 0, 0.27)], [5.12, A(-8, 2.2, 1.65, 12, 0.3), (x) => x * x * (1.6 - 0.6 * x)], [5.45, A(16, 2.1, 1.75, 0, OPEN), out3], [6.4, A(-60, 1.5, 1.75)]];
  const K2 = [[23, HOME], [25.1, HOME], [25.35, A(-112, 1.5, 2.0)], [25.75, HOME]];
  const run = (kind, t, a, D, top) => attempt(kind, clamp((t - a) / D), D, top);
  // When each real pick happens
  const P1 = [27.1, 2.6], F1 = [29.9, 1.65], F2 = [31.2, 1.3], P2 = [36.3, 2.6];
  const slip0 = gripFrame(keys(1.02, K1)), v0 = V(0.75, 0.5, 0.95), smash = 3.27, rel = 5.02, g5 = gripFrame(keys(rel, K1)), v5 = V(2.6, 0.6, 2.6);
  const CONE0 = V(2.62, 0, 2.3);

  const monN = V(0, 0, 1).applyQuaternion(mon.quaternion), dist = SH / 2 / Math.tan((15 * Math.PI) / 180), scr = screen.getWorldPosition(V());
  const SC = [...scr.clone().addScaledVector(monN, dist).toArray(), ...scr.toArray()];
  const W0 = [0.95, 2.7, 11.0, 0.95, 1.93, 0], W1 = [-0.75, 2.6, 10.3, -0.55, 2.12, 0], W2 = [0.95, 2.6, 11.2, 0.95, 1.98, 0], W3 = [1.15, 2.2, 11.5, 1.05, 2.05, 0];
  const cam = [[0, W0], [DIVE1[0], W0], [DIVE1[1], SC], [OUT1[0], SC], [OUT1[1] + 0.1, W0], [25.0, W0], [25.9, W1], [29.7, W1], [30.7, W2], [DIVE2[0], W2], [DIVE2[1], SC], [OUT2[0], SC], [OUT2[1] + 0.1, W3], [40, W3]].map(([t, v]) => [t, v, inOut3]);
  const center = V(0.6, 0, 0), dir = V(0, 1, 0), pm = new T.Matrix4(), hid = V(0, 0, 0);
  // A crushed box rests on its lowest real vertex
  const BP = geos.bad.attributes.position, bv = V(), be = new T.Matrix4();
  const settle = (b) => { be.makeRotationFromQuaternion(b.q); const e = be.elements; let lo = 9; for (let i = 0; i < BP.count; i += 3) lo = Math.min(lo, e[1] * BP.getX(i) + e[5] * BP.getY(i) + e[9] * BP.getZ(i)); b.p.y += -lo - H * (Math.abs(e[1]) + Math.abs(e[5]) + Math.abs(e[9])); return b; };
  const nowhere = (k, i) => F.put(k, i, hid, Q0, 0);
  const anchors = { cam: CAMP.clone().add(V(0, 0.32, 0)), pol: DOCK.clone().add(V(-0.3, -0.08, 0.28)), mot: V(0, 0, 0) };

  // Where the module leaves the screen: same place and size as the virtual camera saw
  function exitPoint() {
    vw.pose(23.9, 0, 1); const v = vw.EXIT.clone().project(vw.camera), d = vw.EXIT.clone().sub(vw.camera.position).dot(vw.camera.getWorldDirection(V()));
    const s = (0.8625 / (2 * d * Math.tan((15 * Math.PI) / 180))) * SH;
    return { p: screen.localToWorld(V((v.x * SW) / 2, (v.y * SH) / 2, 0.02)), s };
  }
  const EXIT = exitPoint();

  function pose(t, i, n) {
    const shake = (a, k) => (t > a && t < a + 0.4 ? k * Math.exp(-(t - a) * 11) * Math.sin((t - a) * 70) : 0);
    const c = keys(t, cam), sk = shake(smash, 0.05) + shake(5.38, 0.06);
    camera.position.set(c[0], c[1] + sk, c[2]); camera.lookAt(c[3], c[4] + sk, c[5]); camera.updateMatrixWorld();
    // Slow: the sun passes and the clock runs
    const day = smooth(seg(t, 1.45, 3.05)), sun = lerp(-0.62, 0.85, day) * (t < 7 ? 1 : 0) + (t < 7 ? 0 : -0.55);
    dir.set(sun, 0.95 - 0.3 * Math.abs(sun), 0.75).normalize(); L.key.color.set("#fff0d6").lerp(new T.Color("#ffc58a"), t < 7 ? Math.abs(day - 0.5) * 0 + day * 0.55 : 0); L.key.intensity = 2.75; L.sky.intensity = 1.75; L.sky.color.set("#e6f1ff");
    L.sample(i, n, dir, center, 0.12, 9);
    const hr = t < 7 ? 9 + day * 8.5 + t * 0.002 : 10 + t * 0.01; hh.rotation.z = -hr * X / 3; mh.rotation.z = -hr * 4 * X;

    let pz, hide = null; const boxes = [], bads = []; let wedge = 0;
    
    if (t < 23) {
      pz = keys(t, K1); if (t > smash && t < 20) hide = "fr";
      if (t < 1.02) boxes.push(t < 0.5 ? A0 : gripFrame(pz)); else { const b = fall(slip0.p, slip0.q, v0, horiz(v0), 2, t - 1.02); b.hit > 0 ? bads.push(settle(b)) : boxes.push(b); }
      if (t > 2.15) {
        const d = seg(t, 2.15, 2.5), b = { p: A0.p.clone().add(V(0, 2.6 * (1 - d * d), 0)), q: A0.q };
        if (t < smash) boxes.push(b);
        else if (t < rel) { const e = t < 4.5 ? { p: A0.p.clone(), q: A0.q.clone() } : gripFrame(pz); if (t < 4.5) e.s = V(1 + 0.12 * Math.exp(-(t - smash) * 9), 0.92 - 0.25 * Math.exp(-(t - smash) * 9), 1.05), e.p.y -= (1 - e.s.y) * 0.31; bads.push(e); }
        else bads.push(settle(fall(g5.p, g5.q, v5, horiz(v5), 3, t - rel)));
      }
    } else if (t < 27.0) { pz = keys(t, K2); if (t > 24) boxes.push(A0); }
    else if (t < F1[0]) { const a = run("ok", t, P1[0], P1[1]); pz = a.pose; boxes.push(a.b); }
    else if (t < 33.8) {
      boxes.push(at(TB, R, YB)); const second = t >= F2[0];
      const a1 = run("tiltslip", second ? 99 : t, F1[0], F1[1]), drop = (s) => 2.4 * (1 - seg(t, s, s + 0.28) ** 2);
      if (!second) { pz = a1.pose; if (t < F1[0] + 0.28) a1.b.p.y += drop(F1[0]); boxes.push(a1.b); wedge = 1; }
      else {
        const u = clamp((t - F2[0]) / F2[1]), a2 = attempt("tiltslip", 0.06 + 0.94 * u, F2[1]); pz = a2.pose; boxes.push(a1.b);
        const m = 1 - smooth(seg(t, F2[0], F2[0] + 0.2)), p1 = attempt("tiltslip", (F2[0] - F1[0]) / F1[1], F1[1]).pose; pz = pz.map((v, j) => lerp(v, p1[j], m));
        if (t < F2[0] + 0.3) a2.b.p.x -= 3.4 * (1 - out3(seg(t, F2[0], F2[0] + 0.3)));
        if (u > 0.5) { const s = seg(u, 0.5, 0.75); a2.b.p.x += -0.8 * s; a2.b.p.z += 0.5 * s; } // lands beside the first box
        boxes.push(a2.b); wedge = 1;
      }
    } else { boxes.push(at(TB, R, YB)); const a = run("tiltok", t, P2[0], P2[1], YB + 0.62); pz = a.pose; boxes.push(a.b); wedge = 1; }
    F.robot(0, M0, pz, null, hide);
    for (let k = 0; k < 8; k++) { const b = boxes[k]; b ? F.put("box", k, b.p, b.q, 1) : nowhere("box", k); const d = bads[k]; d ? F.put("bad", k, d.p, d.q, d.s || 1) : nowhere("bad", k); }
    [[-5.6, 1.4, 0.2], [-4.8, 1.4, -0.3], [-5.5, 2.35, 0.1], [-4.3, 2.35, 0.4], [-5.5, 0.45, 0], [-4.5, 0.45, 0.2]].forEach(([x, y, r], k) => F.put("box", 8 + k, V(x, y, -2.8), qy(r), 1));
    F.put("stand", 0, at(TA, R, 0).p, at(TA, R, 0).q, 1); F.put("pallet", 0, at(TB, R, 0).p, at(TB, R, 0).q, 1); wedge ? F.put("wedge", 0, at(TA, R, 0.5).p, at(TA, R, 0).q, 1) : nowhere("wedge", 0);
    if (t > smash && t < 20) { const g = gripFrame([TA, R + 0.5, 1.0, 0, 0]), d = V(0.55, 1.9, 1.5), b = fall(g.p, g.q, d, horiz(d), 3, t - smash, 0, 0.09); F.put("debris", 0, b.p.clone().add(V(0, 0.69, 0).applyQuaternion(b.q)), b.q, 1); } else nowhere("debris", 0);
    F.flush();
    // Cone
    const hit = t - 5.38, cv = V(1.3, 2.4, 0.6); cone.position.copy(CONE0); cone.quaternion.copy(Q0); cone.visible = true;
    if (hit > 0 && t < 20) { const b = fall(CONE0.clone().add(V(0, 0.21, 0)), Q0, cv, horiz(cv), 3, hit, 0, 0.2); cone.position.copy(b.p); cone.position.add(V(0, -0.21, 0).applyQuaternion(b.q)); cone.quaternion.copy(b.q); }

    // Policy module
    mod.visible = t >= 23.9; const live = seg(t, 25.05, 25.25);
    if (mod.visible) {
      const u = smooth(seg(t, 23.9, 24.75)), d = seg(t, 24.75, 25.05) ** 2, hov = DOCK.clone().add(V(0, 0.85, 0.15));
      const p = EXIT.p.clone().lerp(hov, u); p.z += Math.sin(u * Math.PI) * 1.2; p.y += Math.sin(u * Math.PI) * 0.5; p.lerp(DOCK, d); mod.position.copy(p);
      mod.scale.setScalar(lerp(EXIT.s, 0.56, smooth(seg(t, 23.9, 24.5)))); mod.rotation.set(0.12 * (1 - u), (0.775 - 0.2) * (1 - u), 0);
      const think = Math.max(seg(t, 26.45, 26.6) * (1 - seg(t, 29.6, 29.8)), t > 36.3 ? 0.7 : 0); mod.pulse(t, t < 25.3 ? 0.8 : think);
    }
    ring.material.emissiveIntensity = live * (1.1 + 0.9 * Math.exp(-Math.max(0, t - 25.05) * 3)); ring.material.color.set(live > 0 ? "#7ff0c4" : "#5a5f63");

    // See -> decide -> move
    const act = seg(t, 25.95, 26.2) * (1 - seg(t, 29.55, 29.8)), tgt = (boxes[t < F1[0] ? 0 : boxes.length - 1] || A0).p.clone();
    eye.lookAt(tgt); const len = eye.position.distanceTo(tgt) - 0.15, open = act * smooth(seg(t, 25.95, 26.35)); beam.visible = open > 0.01; beam.scale.set(open, open, len * Math.max(open, 0.01)); beam.position.z = 0.36; beam.material.opacity = 0.26 * act;
    const F_ = F.m.fore, el = V().setFromMatrixPosition(F.tmp.fore); anchors.mot.copy(el);
    const c1 = new T.QuadraticBezierCurve3(CAMP.clone().add(V(0.25, -0.1, 0.3)), V(-1.5, 3.1, 1.6), DOCK.clone().add(V(-0.1, 0.32, 0))), c2 = new T.QuadraticBezierCurve3(DOCK.clone().add(V(0.1, 0.32, 0)), V(1.15, 1.6, 1.4), el.clone().add(V(0, 0, 0.42)));
    const g1 = seg(t, 26.2, 26.55), g2 = seg(t, 26.75, 27.1); beads.visible = act > 0;
    for (let k = 0; k < 60; k++) { const f = k < 30, x = (k % 30) / 29, g = f ? g1 : g2, w = Math.max(0, Math.sin(x * 9 - t * 10 + (f ? 0 : -9))) ** 6; const s = x <= g ? act * (0.62 + 1.3 * w) : 0; beads.setMatrixAt(k, pm.compose((f ? c1 : c2).getPoint(x), Q0, V(s, s, s))); }
    beads.instanceMatrix.needsUpdate = true;

    // The failures go back to the monitor
    ghosts.forEach((g, k) => { const s = 32.05 + k * 0.16, b = boxes[1 + k]; g.visible = t > s && t < 33.3 && !!b; if (g.visible) { const up = out3(seg(t, s, s + 0.3)), go = smooth(seg(t, s + 0.28, s + 0.85)); const p = b.p.clone().add(V(0, 0.75 * up, 0)).lerp(scr.clone().add(V(-0.4 + k * 0.8, 0.1, 0.05)), go); p.y += Math.sin(go * Math.PI) * 0.7; g.position.copy(p); g.quaternion.copy(b.q).slerp(qy(t * 4), go); g.scale.setScalar(1.02 * lerp(1, 0.42, go) * (1 - seg(t, s + 0.8, s + 0.9))+1e-4); } });
    scene.updateMatrixWorld(true);
  }
  return { scene, camera, pose, anchors };
}
