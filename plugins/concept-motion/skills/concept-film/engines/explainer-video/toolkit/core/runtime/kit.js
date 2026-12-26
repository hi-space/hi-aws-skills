/**
 * concept-film, explainer-video engine · core/runtime/kit.js
 * Modelling kit: build a machine from a few primitives, merge the parts that share a material, and dress the same
 * geometry as solid enamel, as a wireframe twin, or as both.
 *
 *   const kArm = new Kit().cyl("body", 0, 0.3, 0, 0.5, 0.6).bolts("steel", 0, 0.62, 0, 0.4, 8).bake();
 *   const arm = dress(kArm, { body: enamel, steel }, scene);          // solid
 *   dress(kArm, { body: shade, steel: shade, edge: outline }, scene); // the same arm with its edges drawn
 *   const kPump = new Kit().turned("body", section, { open: "z" });   // cut open towards the camera
 *   const water = stream(4, 1, "#2B86E0", { arrows: 4 });             // what runs through it
 *
 * The page needs the import map from the starter film ("three"), because three's own add-ons import it by name.
 */

import * as THREE from "/node_modules/three/build/three.module.js";
import { RoundedBoxGeometry } from "/node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "/node_modules/three/examples/jsm/utils/BufferGeometryUtils.js";
import { LineSegments2 } from "/node_modules/three/examples/jsm/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "/node_modules/three/examples/jsm/lines/LineSegmentsGeometry.js";
import { LineMaterial } from "/node_modules/three/examples/jsm/lines/LineMaterial.js";
import { clamp, createRng, lerp, smootherstep, smoothstep, TAU } from "./motion.js";

export { THREE, LineMaterial, LineSegments2, LineSegmentsGeometry };

const PI = Math.PI;
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

// ---------- parts --------------------------------------------------------
const dummy = new THREE.Object3D();
/** A copy of `geo` moved and turned into place, with what every part of a kit has: corners, normals and uv, no index. */
export function place(geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
  dummy.position.set(x, y, z);
  dummy.rotation.set(rx, ry, rz);
  dummy.scale.set(1, 1, 1);
  dummy.updateMatrix();
  const g = (geo.index ? geo.toNonIndexed() : geo.clone()).applyMatrix4(dummy.matrix);
  for (const k of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(k)) g.deleteAttribute(k);
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
  return g;
}

/**
 * Points on a circle round `x, y`, from one angle to another in degrees: a fillet or a ball in a section, a round hole
 * or a hexagon (`n` 6) in an outline.
 */
export const arc = (x, y, r, from = 0, to = 360, n = 24) =>
  Array.from({ length: n + 1 }, (_, i) => { const a = (lerp(from, to, i / n) * PI) / 180; return [x + r * Math.cos(a), y + r * Math.sin(a)]; });

const SMOOTH = Math.cos(PI / 5.6); // two sides that meet at less than 32 degrees are a curve, not a corner; the outline has the same limit
/** Corners of a closed list of points, without doubles, and for each side the way it faces at its two ends. `turn` 1 when the list runs anticlockwise. */
function sidesOf(points) {
  const list = points.map(([x, y]) => new THREE.Vector2(x, y)).filter((p, i, all) => p.distanceTo(all[(i + 1) % all.length]) > 1e-6);
  const turn = THREE.ShapeUtils.area(list) < 0 ? -1 : 1, next = (i) => (i + 1) % list.length;
  const flat = list.map((a, i) => new THREE.Vector2(list[next(i)].y - a.y, a.x - list[next(i)].x).multiplyScalar(turn).normalize());
  const soft = (i, k) => (flat[i].dot(flat[k]) > SMOOTH ? flat[i].clone().add(flat[k]).normalize() : flat[i]);
  return { list, turn, sides: list.map((a, i) => ({ a, b: list[next(i)], na: soft(i, (i || list.length) - 1), nb: soft(i, next(i)) })) };
}

/** A geometry from flat triangles, [corner, corner, corner, normal or three of them]. The corners may come in any order. */
function facets(triangles) {
  const position = [], normal = [], side = V(), edge = V();
  for (const [p, q, r, n] of triangles) {
    const [np, nq, nr] = Array.isArray(n) ? n : [n, n, n];
    const seen = side.subVectors(q, p).cross(edge.subVectors(r, p)).dot(np) >= 0;
    for (const [at, way] of seen ? [[p, np], [q, nq], [r, nr]] : [[p, np], [r, nr], [q, nq]]) {
      position.push(at.x, at.y, at.z);
      normal.push(way.x, way.y, way.z);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
  return g;
}

/** Gives a flat face its uv in scene units, upright for whoever looks at it, so that the hatching runs on from part to part. */
function upright(g) {
  const { position, normal, uv } = g.attributes, n = V().fromBufferAttribute(normal, 0), p = V();
  const right = (Math.abs(n.y) > 0.9 ? V(0, 0, -Math.sign(n.y)) : V(0, 1, 0)).cross(n).normalize(), up = n.clone().cross(right);
  for (let i = 0; i < position.count; i++) uv.setXY(i, p.fromBufferAttribute(position, i).dot(right), p.dot(up));
  return g;
}

// Where each side of the axis lies in a turn round it, counted the way `turned` turns.
const TURN_OF = {
  x: { z: 0, "-y": 0.25, "-z": 0.5, y: 0.75 },
  y: { z: 0, x: 0.25, "-z": 0.5, "-x": 0.75 },
  z: { "-y": 0, x: 0.25, y: 0.5, "-x": 0.75 },
};
const ACROSS = { x: ["z", "y"], y: ["x", "z"], z: ["x", "y"] }; // the two directions of an outline, for each axis of its part
function sideOf(axis, open, sides) {
  if (open === null || sides.includes(open)) return;
  throw new Error(`A part along ${axis} cannot open towards "${open}". Choose one of: ${sides.join(", ")}`);
}

/** Sides of a round tube: few for a cable, enough for a pipe that fills the picture. */
const roundness = (r) => Math.round(clamp(r * 60, 10, 40));

/**
 * Collects parts by material slot. Slot names are yours ("body", "steel", "rubber"); two are special:
 * "glow" parts cast no shadow and get no outline, and `edge` is the outline material given to `dress`.
 */
export class Kit {
  constructor() {
    this.slots = {};
  }
  /** Any three.js geometry, for shapes the other methods do not cover, moved and turned into place. */
  add(slot, geo, x, y, z, rx, ry, rz) {
    (this.slots[slot] ||= []).push(place(geo, x, y, z, rx, ry, rz));
    return this;
  }
  /** Box with rounded edges, centred on x, y, z. */
  box(slot, x, y, z, w, h, d, r = 0.03, rx = 0, ry = 0, rz = 0) {
    const rr = Math.min(r, w * 0.45, h * 0.45, d * 0.45);
    return this.add(slot, new RoundedBoxGeometry(w, h, d, 2, rr), x, y, z, rx, ry, rz);
  }
  /** Cylinder along an axis with chamfered rims. `r2` makes it a cone, `sides` 6 a hexagon. */
  cyl(slot, x, y, z, r, h, axis = "y", r2 = r, sides = Math.max(r, r2) > 0.6 ? 72 : 36) {
    const b = Math.min(0.025, h * 0.2, r * 0.2);
    const profile = [[0, -h / 2], [r - b, -h / 2], [r, -h / 2 + b], [r2, h / 2 - b], [r2 - b, h / 2], [0, h / 2]];
    const g = new THREE.LatheGeometry(profile.map(([u, v]) => new THREE.Vector2(u, v)), sides);
    return this.add(slot, g, x, y, z, axis === "z" ? PI / 2 : 0, 0, axis === "x" ? -PI / 2 : 0);
  }
  /**
   * Turned part (shaft, housing, bearing ring, ball) from its half section: a closed list of [radius, place along the axis].
   * `open` saws a wedge of `by` degrees out of it on that side ("x", "-x", "y", "-y", "z", "-z"), so the inside shows and
   * the wall has its thickness. The sawn faces go into the slot `${slot}Cut`: give that a `hatch()` material.
   * `lid: true` makes the wedge itself, the cover that comes off.
   */
  turned(slot, section, { x = 0, y = 0, z = 0, axis = "y", open = null, by = 180, lid = false, sides = 96 } = {}) {
    sideOf(axis, open, Object.keys(TURN_OF[axis]));
    const wedge = open === null ? 0 : (by / 360) * TAU, length = lid ? wedge : TAU - wedge, from = (TURN_OF[axis][open] || 0) * TAU + (lid ? -wedge / 2 : wedge / 2);
    const { list, turn, sides: edges } = sidesOf(section), steps = Math.max(2, Math.ceil((sides * length) / TAU));
    const put = [x, y, z, axis === "z" ? PI / 2 : 0, 0, axis === "x" ? -PI / 2 : 0];
    for (const { a, b, na, nb } of edges) { // one side of the section at a time, so its corners stay sharp
      if (a.x < 1e-6 && b.x < 1e-6) continue;
      const g = new THREE.LatheGeometry(turn > 0 ? [a, b] : [b, a], steps, from, length), normal = g.attributes.normal;
      for (let i = 0; i < normal.count; i++) {
        const n = (i % 2 === 0) === turn > 0 ? na : nb, angle = from + (Math.floor(i / 2) / steps) * length;
        normal.setXYZ(i, n.x * Math.sin(angle), n.y, n.x * Math.cos(angle));
      }
      this.add(slot, g, ...put);
    }
    if (wedge) for (const [angle, out] of [[from, -1], [from + length, 1]]) {
      const s = Math.sin(angle), c = Math.cos(angle), at = list.map((p) => V(p.x * s, p.y, p.x * c)), n = V(out * c, 0, -out * s);
      this.sawn(slot, facets(THREE.ShapeUtils.triangulateShape(list, []).map(([i, j, k]) => [at[i], at[j], at[k], n])), ...put);
    }
    return this;
  }
  /** A flat face that a saw left. It goes into the slot `${slot}Cut`. */
  sawn(slot, geo, ...put) {
    this.add(`${slot}Cut`, geo, ...put);
    upright(this.slots[`${slot}Cut`].at(-1));
    return this;
  }
  /**
   * Part with the same outline over its whole length: nut, key, plate with holes, channel, box housing, gear. `outline`
   * and each of `holes` is a closed list of points across the axis: [x, y] for "z", [z, y] for "x", [x, z] for "y".
   * `open` takes away the half on that side of the axis and `lid: true` makes that half, as in `turned`. Open towards
   * an end of the axis ("z" or "-z" for "z") takes nothing away: that end is the sawn face.
   */
  prism(slot, outline, { holes = [], axis = "z", from = 0, to = 1, open = null, lid = false, x = 0, y = 0, z = 0 } = {}) {
    sideOf(axis, open, ["x", "-x", "y", "-y", "z", "-z"]);
    const [u, v] = ACROSS[axis], key = open?.at(-1), way = open?.startsWith("-") ? -1 : 1, half = key && key !== axis;
    const at = (p, w) => { const q = V(x, y, z); q[u] += p.x; q[v] += p.y; q[axis] += w; return q; };
    const look = (n, w = 0) => { const q = V(); q[u] = n.x; q[v] = n.y; q[axis] = w; return q; };
    const depth = (p) => (key === u ? p.x : p.y) * way * (lid ? 1 : -1); // how far a point lies on the side that stays
    const cross = (p, q) => depth(p) / (depth(p) - depth(q)), stays = (p) => !half || depth(p) >= 0;
    const rings = [outline, ...holes].map(sidesOf), walls = [], ends = { [from]: [], [to]: [] }, marks = [];
    rings.forEach(({ sides }, ring) => {
      for (let { a, b, na, nb } of sides) {
        if (ring) [na, nb] = [na.clone().negate(), nb.clone().negate()]; // a hole looks inwards
        if (stays(a) !== stays(b)) {
          const k = cross(a, b), p = a.clone().lerp(b, k), n = na.clone().lerp(nb, k).normalize();
          marks.push(p);
          if (stays(a)) [b, nb] = [p, n];
          else [a, na] = [p, n];
        } else if (!stays(a)) continue;
        const [n, m] = [look(na), look(nb)];
        walls.push([at(a, from), at(b, from), at(b, to), [n, m, m]], [at(a, from), at(b, to), at(a, to), [n, m, n]]);
      }
    });
    const flat = rings.flatMap(({ list }) => list);
    for (const triangle of THREE.ShapeUtils.triangulateShape(rings[0].list, rings.slice(1).map(({ list }) => list))) {
      const corners = triangle.map((i) => flat[i]), left = [];
      corners.forEach((p, i) => {
        const q = corners[(i + 1) % 3];
        if (stays(p)) left.push(p);
        if (stays(p) !== stays(q)) left.push(p.clone().lerp(q, cross(p, q)));
      });
      for (const w of [from, to]) for (let i = 2; i < left.length; i++) ends[w].push([at(left[0], w), at(left[i - 1], w), at(left[i], w), look({ x: 0, y: 0 }, w === to ? 1 : -1)]);
    }
    this.add(slot, facets(walls));
    for (const w of [from, to]) this[key === axis && w === (way > 0 ? to : from) ? "sawn" : "add"](slot, facets(ends[w]));
    if (half) { // what the saw met, from edge to edge
      const along = key === u ? "y" : "x", n = V();
      n[key] = way * (lid ? -1 : 1);
      marks.sort((p, q) => p[along] - q[along]);
      const strips = [];
      for (let i = 0; i + 1 < marks.length; i += 2) {
        const [a, b, c, d] = [at(marks[i], from), at(marks[i + 1], from), at(marks[i + 1], to), at(marks[i], to)];
        strips.push([a, b, c, n], [a, c, d, n]);
      }
      if (strips.length) this.sawn(slot, facets(strips));
    }
    return this;
  }
  ring(slot, x, y, z, r, tube, axis = "x") {
    return this.add(slot, new THREE.TorusGeometry(r, tube, roundness(tube), r > 0.6 ? 96 : 48), x, y, z, axis === "y" ? PI / 2 : 0, axis === "x" ? PI / 2 : 0, 0);
  }
  /** Hose, cable or pipe through the points, with open ends. */
  tube(slot, pts, r) {
    const c = new THREE.CatmullRomCurve3(pts.map((p) => V(...p)));
    return this.add(slot, new THREE.TubeGeometry(c, pts.length * 12, r, roundness(r)));
  }
  /** `n` hexagonal bolt heads on a circle of radius `r` round the axis. `s` is the radius of a head, `h` its height; x, y, z is the middle of the circle, half way up the heads. */
  bolts(slot, x, y, z, r, n, axis = "y", s = 0.028, h = s * (0.03 / 0.028)) {
    for (let i = 0; i < n; i++) {
      const a = (TAU * i) / n, c = Math.cos(a) * r, q = Math.sin(a) * r;
      const [dx, dy, dz] = { x: [0, c, q], y: [c, 0, q], z: [c, q, 0] }[axis];
      this.cyl(slot, x + dx, y + dy, z + dz, s, h, axis, s, 6);
    }
    return this;
  }
  /** Tapered casting: two circles joined by tangents, `w` thick along x, running from the origin along +y. */
  casting(slot, len, r0, r1, w, x = 0) {
    const s = new THREE.Shape(), k = Math.asin((r0 - r1) / len);
    s.absarc(0, 0, r0, k, PI - k, true);
    s.absarc(0, len, r1, PI - k, k, true);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, { depth: w - 0.06, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 3, curveSegments: 24 });
    g.translate(0, 0, -(w - 0.06) / 2);
    return this.add(slot, g, x, 0, 0, 0, PI / 2, 0);
  }
  /** Merges the parts into one geometry per slot, plus the outline of everything except "glow". */
  bake() {
    const out = {};
    for (const [s, list] of Object.entries(this.slots)) out[s] = mergeGeometries(list);
    const all = mergeGeometries(Object.entries(this.slots).filter(([k]) => k !== "glow").flatMap(([, l]) => l));
    out._edges = new LineSegmentsGeometry().fromEdgesGeometry(new THREE.EdgesGeometry(all, 32));
    return out;
  }
}

/** Puts a baked kit into the scene with `mats[slot]` on each slot. A slot without a material is left out. */
export function dress(baked, mats, parent) {
  const g = new THREE.Group();
  for (const [slot, geo] of Object.entries(baked)) {
    if (slot === "_edges") {
      if (mats.edge) {
        const l = new LineSegments2(geo, mats.edge);
        l.renderOrder = 2;
        g.add(l);
      }
      continue;
    }
    if (!mats[slot]) continue;
    const m = new THREE.Mesh(geo, mats[slot]);
    m.castShadow = m.receiveShadow = slot !== "glow";
    g.add(m);
  }
  parent.add(g);
  return g;
}

/** Material for sawn faces: lines that rise to the right, the sign for cut metal in a drawing. `flip` turns them, for the part next to it. */
export function hatch(color, { line, flip = false, size = 0.45, roughness = 0.75, metalness = 0.05 } = {}) {
  const canvas = document.createElement("canvas"), n = 128;
  canvas.width = canvas.height = n;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = color;
  ctx.fillRect(0, 0, n, n);
  ctx.strokeStyle = line || `#${new THREE.Color(color).multiplyScalar(0.45).getHexString()}`;
  ctx.lineWidth = 9;
  for (let k = -2 * n; k <= 2 * n; k += n / 4) { // from beyond the edges, so the lines run on from tile to tile
    ctx.beginPath();
    ctx.moveTo(k - n, flip ? -n : 2 * n);
    ctx.lineTo(k + 2 * n, flip ? 2 * n : -n);
    ctx.stroke();
  }
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(1 / size, 1 / size);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  return new THREE.MeshStandardMaterial({ map, roughness, metalness });
}

/** A flat arrow in the plane of the picture that points along x, its tip at 0: a force, or the way something goes. */
export function arrow(length, width = length * 0.5, color = "#FFFFFF") {
  const head = -Math.min(length * 0.6, width * 0.9), h = width / 2, bar = h * 0.36;
  const shape = new THREE.Shape([[0, 0], [head, h], [head, bar], [-length, bar], [-length, -bar], [head, -bar], [head, -h]].map((p) => new THREE.Vector2(...p)));
  return new THREE.Mesh(new THREE.ShapeGeometry(shape), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, toneMapped: false }));
}

const STREAKS = [1024, 192];
/** Texture of something that flows along x: streaks, darker towards the walls, so that a flat strip looks round. It repeats along x. */
export function streaks(color, { light = "#FFFFFF", seed = "stream" } = {}) {
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d"), rng = createRng(seed), [w, h] = STREAKS;
  Object.assign(canvas, { width: w, height: h });
  const shade = ctx.createLinearGradient(0, 0, 0, h);
  for (const [at, k] of [[0, 0.42], [0.22, 0.8], [0.5, 1.1], [0.78, 0.8], [1, 0.36]]) shade.addColorStop(at, `#${new THREE.Color(color).multiplyScalar(k).getHexString()}`);
  ctx.fillStyle = shade;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = light;
  ctx.lineCap = "round";
  for (let i = 0; i < 46; i++) {
    const x = rng() * w, y = 14 + rng() * (h - 28), run = 50 + rng() * 150;
    ctx.globalAlpha = 0.12 + rng() * 0.3;
    ctx.lineWidth = 2 + rng() * 5;
    for (const tile of [-w, 0, w]) { ctx.beginPath(); ctx.moveTo(x + tile, y); ctx.lineTo(x + tile + run, y); ctx.stroke(); }
  }
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = THREE.RepeatWrapping;
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}

/**
 * What runs through a channel that is cut open (water, oil, air, current): a strip from 0 along x, `width` high, with
 * streaks and arrows that go along with it. Put it a little behind the sawn faces. In `draw` call `run(moved, from, to, show)`:
 * how far it has gone in scene units, which part of the length it fills, from 0 to 1, and the size of the arrows (0 while it stands).
 */
export function stream(length, width, color, { arrows = 0, light = "#FFFFFF", opacity = 0.94, seed } = {}) {
  const map = streaks(color, { light, seed }), period = (width * STREAKS[0]) / STREAKS[1];
  const strip = new THREE.Mesh(new THREE.PlaneGeometry(1, width).translate(0.5, 0, 0), new THREE.MeshStandardMaterial({ map, roughness: 0.25, transparent: opacity < 1, opacity }));
  strip.receiveShadow = true;
  const size = width * 0.5, marks = Array.from({ length: arrows }, () => arrow(size, size * 0.5, light)), group = new THREE.Group().add(strip, ...marks);
  group.run = (moved, from = 0, to = 1, show = 1) => {
    const start = from * length, fill = Math.max(0, to - from) * length;
    strip.visible = fill > 1e-3;
    strip.position.x = start;
    strip.scale.x = Math.max(fill, 1e-3);
    map.repeat.x = fill / period;
    map.offset.x = (start - moved) / period;
    marks.forEach((mark, i) => { // each comes up at the start and goes at the front, whole
      const x = ((((i * length) / arrows + moved) % length) + length) % length, k = show * smoothstep(0, size, Math.min(x - size - start, start + fill - x));
      mark.visible = k > 0.02;
      mark.scale.setScalar(Math.max(k, 0.02));
      mark.position.set(x, 0, 0.006);
    });
  };
  group.run(0);
  return group;
}

/** Outline material for `dress`, `width` pixels wide at the stage's size. */
export function outline(stage, color, width = 2, opacity = 1) {
  const m = new LineMaterial({ color, linewidth: width, transparent: true, opacity, fog: true, depthWrite: false });
  m.resolution.set(stage.W, stage.H);
  return m;
}

// ---------- motion -------------------------------------------------------
/** Eased values between keyframes: keys(t, [[0, [x, y]], [1.5, [x, y]], ...]). */
export function keys(t, frames) {
  if (t <= frames[0][0]) return frames[0][1].slice();
  for (let i = 1; i < frames.length; i++)
    if (t < frames[i][0]) {
      const u = smootherstep(frames[i - 1][0], frames[i][0], t);
      return frames[i][1].map((v, k) => lerp(frames[i - 1][1][k], v, u));
    }
  return frames[frames.length - 1][1].slice();
}

const euler = new THREE.Euler(0, 0, 0, "YXZ"), matrix = new THREE.Matrix4();
/** Height of a turned box's centre above the floor it rests on. `size` is [w, h, d]; the order of turns is YXZ. */
export function support(pitch, yaw, roll, size) {
  const e = matrix.makeRotationFromEuler(euler.set(pitch, yaw, roll)).elements;
  return (Math.abs(e[1]) * size[0] + Math.abs(e[5]) * size[1] + Math.abs(e[9]) * size[2]) / 2;
}

/**
 * A box dropped at tau = 0 from `p0` with velocity `v`: it falls, bounces once and settles on a face. The contact
 * height follows the turn, so it never sinks into the floor. Give the mesh `rotation.order = "YXZ"`.
 */
export function fall(tau, p0, v, yaw0, size, { pitch = PI / 2, roll = 0, yaw = 0.35, g = 8.5, bounce = 0.17 } = {}) {
  const rest = support(pitch, yaw0 + yaw, roll, size);
  const up = v[1], h = Math.max(0.02, p0[1] - rest);
  const Tf = (up + Math.sqrt(up * up + 2 * g * h)) / g;
  const k = clamp(tau / (Tf * 1.22)), e = k * (2 - k);
  const q = tau < Tf ? tau : Tf + (1 - Math.exp(-6 * (tau - Tf))) / 6;
  let y = p0[1] + up * tau - 0.5 * g * tau * tau;
  if (tau >= Tf) {
    const x = (tau - Tf) / 0.34;
    y = rest + (x < 1 ? 4 * bounce * x * (1 - x) : 0);
  }
  const P = pitch * e, R = roll * e, Y = yaw0 + yaw * e;
  return { p: [p0[0] + v[0] * q, Math.max(y, support(P, Y, R, size)), p0[2] + v[2] * q], pitch: P, roll: R, yaw: Y, hit: tau >= Tf, Tf };
}
