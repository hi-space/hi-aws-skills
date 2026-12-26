// Small helpers for a world: time, keyframes, shapes, materials and many copies of one shape.
// All of them are pure functions of their arguments.
import * as T from "./vendor/three.min.js";

export const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);

// ── time ──
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
/** 0 before a, 1 after b, straight in between. */
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const smooth = (x) => x * x * x * (x * (6 * x - 15) + 10); // machines, objects
export const inOut3 = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2); // cameras
export const out3 = (x) => 1 - (1 - x) ** 3; // arrivals
export const outBack = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.5 * (x - 1) ** 3 + 1.5 * (x - 1) ** 2); // something appearing
/** The same number between 0 and 1 for the same n, in every render. Use it instead of Math.random. */
export const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

/** Keyframes [[seconds, [values], ease], …]. The ease belongs to the move that ends at that key. */
export function keys(t, list) {
  if (t <= list[0][0]) return list[0][1];
  for (let i = 1; i < list.length; i++) {
    const [end, values, ease = smooth] = list[i];
    if (t >= end) continue;
    const [start, from] = list[i - 1], k = ease(seg(t, start, end));
    return values.map((v, j) => lerp(from[j], v, k));
  }
  return list.at(-1)[1];
}

// ── shapes ──
export const cyl = (top, bottom, height, sides = 40) => new T.CylinderGeometry(top, bottom, height, sides);
/** A box with rounded edges. Real things have no knife edges, and the rounding catches the light. */
export const rbox = (x, y, z, radius = 0.04) => new T.RoundedBoxGeometry(x, y, z, 3, radius);
/** One coloured piece of a bigger shape, moved and turned. Join pieces with merge(); draw them with paint(). */
export function part(geometry, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
  const g = geometry.index ? geometry.toNonIndexed() : geometry.clone();
  g.applyMatrix4(new T.Matrix4().compose(V(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz)), V(1, 1, 1)));
  const c = new T.Color(color), colors = new Float32Array(g.attributes.position.count * 3);
  for (let i = 0; i < colors.length; i += 3) colors.set([c.r, c.g, c.b], i);
  g.setAttribute("color", new T.BufferAttribute(colors, 3));
  for (const name of Object.keys(g.attributes)) if (!["position", "normal", "color"].includes(name)) g.deleteAttribute(name);
  return g;
}
export const merge = (pieces) => T.mergeGeometries(pieces);

// ── materials ──
export const matte = (options) => new T.MeshStandardMaterial({ roughness: 0.55, metalness: 0, ...options });
/** The material for shapes made of part()s. */
export const paint = (options) => matte({ vertexColors: true, roughness: 0.42, ...options });

export function mesh(parent, geometry, material, x = 0, y = 0, z = 0) {
  const m = new T.Mesh(geometry, material);
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  parent.add(m);
  return m;
}

/** A texture drawn with canvas 2D: draw(context, width, height). */
export function texture(width, height, draw, repeat = 0) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 16;
  if (repeat) {
    map.wrapS = map.wrapT = T.RepeatWrapping;
    map.repeat.set(repeat, repeat);
  }
  return map;
}

/** Many copies of one shape in one draw call. put() each copy in every pose, then flush(). */
export class Copies {
  constructor(parent, geometry, material, count) {
    this.mesh = new T.InstancedMesh(geometry, material, count);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.matrix = new T.Matrix4();
    this.turn = new T.Quaternion();
    this.euler = new T.Euler();
    this.color = new T.Color();
    for (let i = 0; i < count; i++) this.mesh.setColorAt(i, this.color.set("#ffffff"));
    parent.add(this.mesh);
  }
  /** size is a number or a Vector3; 0 hides the copy. */
  put(i, position, size = 1, color = null, rx = 0, ry = 0, rz = 0) {
    this.turn.setFromEuler(this.euler.set(rx, ry, rz));
    this.mesh.setMatrixAt(i, this.matrix.compose(position, this.turn, size.isVector3 ? size : V(size, size, size)));
    if (color) this.mesh.setColorAt(i, this.color.set(color));
  }
  flush() {
    this.mesh.instanceMatrix.needsUpdate = true;
    this.mesh.instanceColor.needsUpdate = true;
  }
}
