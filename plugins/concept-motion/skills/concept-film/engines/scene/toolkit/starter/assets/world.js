// The starter world. A press stamps the boxes a belt brings. While they arrive more slowly than it
// stamps there is no queue; when they arrive faster the queue grows; a second press doubles the rate
// and the queue clears. Replace all of it with the system your film explains, and keep the shape:
// build once, then pose(t).
import * as T from "./vendor/three.min.js";
import { mount } from "./stage.js";
import { Copies, V, clamp, cyl, inOut3, keys, lerp, matte, merge, mesh, out3, outBack, paint, part, rbox, seg, smooth } from "./kit.js";
import times from "./times.js";

const INK = "#2b2f32", ORANGE = "#f0641e", STEEL = "#b4babd", YELLOW = "#ffc233", MINT = "#2fae84", RED = "#e5383b";
const SIZE = 0.66, GAP = 0.78, SPEED = 5, TOP = 0.62; // box size, closest spacing, belt speed, belt height
const START = -12, GATES = [1.6, 3.5], FORK = GATES[0] - 4 * GAP, LANE = 2.4; // along the belt; the second belt is LANE in front
const STEP = 1 / 120, HOLD = 0.14, OPEN = times.secondPress + 0.5;

// ── The boxes move once, here, at load. pose(t) only looks the result up. ──
function simulate() {
  const { presses, duration } = times;
  const count = Math.ceil((duration + 1) / STEP), travel = (GATES[0] - START) / SPEED;
  // The first three come one by one, the rest come in a crowd.
  const boxes = presses.map(([at, lane], k) => ({ at, lane, enter: (k < 3 ? at : 3.2 + (k - 3) * 0.16) - travel, x: START, track: new Float32Array(count) }));
  for (let s = -Math.ceil(5 / STEP); s < count; s++) {
    const now = s * STEP;
    boxes.forEach((box, k) => {
      let next = now < box.enter ? START : box.x + SPEED * STEP;
      if (box.x <= GATES[box.lane] && now < box.at + HOLD) next = Math.min(next, GATES[box.lane]);
      if (box.x <= FORK && box.lane === 1 && now < OPEN) next = Math.min(next, FORK);
      // Before the fork everyone is in one line; after it a box follows only its own line.
      for (const ahead of boxes.slice(0, k)) if (ahead.lane === box.lane || ahead.x <= FORK) next = Math.min(next, ahead.x - GAP);
      box.x = Math.max(box.x, next);
      if (s >= 0) box.track[s] = box.x;
    });
  }
  // Picture and sound both use times.presses, so a box that is late for its press is a mistake.
  for (const box of boxes) {
    const away = GATES[box.lane] - box.track[Math.round(box.at / STEP)];
    if (Math.abs(away) > 0.05) throw new Error(`no box is under the press at ${box.at} s (it is ${away.toFixed(2)} away)`);
  }
  return boxes;
}

const beltShape = (from, to) => merge([
  part(rbox(to - from, 0.16, 1.05, 0.05), "#3a4043", (from + to) / 2, TOP - 0.08),
  part(rbox(to - from, 0.2, 0.09, 0.03), STEEL, (from + to) / 2, TOP - 0.06, 0.57), part(rbox(to - from, 0.2, 0.09, 0.03), STEEL, (from + to) / 2, TOP - 0.06, -0.57),
  ...Array.from({ length: Math.floor((to - from) / 1.5) }, (_, i) => part(rbox(0.12, TOP - 0.1, 0.9, 0.03), INK, from + 0.7 + i * 1.5, (TOP - 0.1) / 2)),
]);

function press(parent, x) {
  const group = new T.Group();
  group.position.x = x;
  parent.add(group);
  // One post behind the belt, so nothing stands in front of the stamping.
  mesh(group, merge([
    part(rbox(0.62, 2.9, 0.46, 0.08), ORANGE, 0, 1.45, -0.92), part(rbox(1.0, 0.64, 1.62, 0.13), ORANGE, 0, 2.72, -0.28),
    part(rbox(1.04, 0.1, 1.3, 0.03), "#d44f10", 0, 2.46, -0.2), part(rbox(1.2, 0.14, 0.9, 0.04), INK, 0, 0.07, -0.95), part(cyl(0.2, 0.24, 0.14), INK, 0, 3.1),
  ]), paint());
  const head = mesh(group, merge([part(cyl(0.13, 0.13, 1.0), STEEL, 0, 0.62), part(rbox(0.74, 0.16, 0.74, 0.04), INK, 0, 0.08), part(rbox(0.62, 0.05, 0.62, 0.01), MINT, 0, -0.01)]), paint());
  const lamp = mesh(group, new T.SphereGeometry(0.2, 32, 20), matte({ roughness: 0.35, emissiveIntensity: 0.9 }), 0, 3.2);
  return { head, lamp };
}

function createWorld() {
  const scene = new T.Scene(), ground = "#ccd6d8";
  scene.background = new T.Color(ground);
  scene.fog = new T.Fog(ground, 24, 46);
  scene.environmentIntensity = 0.34;
  const camera = new T.PerspectiveCamera(30, 16 / 9, 0.1, 100);
  const floor = mesh(scene, new T.PlaneGeometry(120, 120), matte({ color: "#c3ced0", roughness: 0.9 }));
  floor.rotation.x = -Math.PI / 2;

  mesh(scene, beltShape(-13, 13), paint());
  const first = press(scene, GATES[0]), second = new T.Group(), other = press(second, GATES[1]);
  mesh(second, beltShape(FORK + 1.2, 13), paint());
  mesh(second, part(rbox(2.9, 0.16, 0.95, 0.05), "#3a4043", FORK + 0.75, TOP - 0.09, -LANE / 2 + 0.05, 0, -0.95), paint());
  scene.add(second);

  const boxes = simulate();
  const copies = new Copies(scene, rbox(SIZE, SIZE, SIZE, 0.05), matte({ roughness: 0.6 }), boxes.length);
  const anchors = { press: V(GATES[0] + 0.5, 2.75, 0.3), queue: V() };
  const [jam, clear] = times.jam, yellow = new T.Color(YELLOW), mint = new T.Color(MINT), color = new T.Color();
  const lampOk = new T.Color("#19b37d"), lampBad = new T.Color(RED);
  const shots = [
    [0, [-1.6, 3.6, 11.4, 0.55, 1.75, 0]], [2.6, [-1.6, 3.6, 11.4, 0.55, 1.75, 0]], // near: the press at work
    [3.9, [-4.4, 5.2, 14.4, -1.5, 1.7, 0]], [5.8, [-4.4, 5.2, 14.4, -1.5, 1.7, 0]], // back: the whole queue
    [7.2, [-3.4, 6.6, 15.2, 0.9, 1.75, 0.8]], // higher: both presses
  ].map(([t, view]) => [t, view, inOut3]);

  function pose(t) {
    const [x, y, z, tx, ty, tz] = keys(t, shots);
    camera.position.set(x, y, z);
    camera.lookAt(tx, ty, tz);

    const open = outBack(seg(t, times.secondPress, times.secondPress + 0.7));
    second.position.set(0, lerp(-3.6, 0, open), LANE);
    second.visible = open > 0;

    const at = clamp(t / STEP, 0, boxes[0].track.length - 2), i = Math.floor(at);
    boxes.forEach((box, k) => {
      const along = lerp(box.track[i], box.track[i + 1], at - i), done = seg(t, box.at, box.at + 0.06);
      const across = box.lane * LANE * smooth(seg(along, FORK - 0.2, FORK + 1.7)), hit = 1 - Math.abs(seg(t, box.at - 0.05, box.at + 0.13) * 2 - 1);
      copies.put(k, V(along, TOP + (SIZE / 2) * (1 - 0.16 * hit), across), V(1 + 0.07 * hit, 1 - 0.16 * hit, 1 + 0.07 * hit), color.copy(yellow).lerp(mint, done));
      if (k === 13) anchors.queue.set(along, TOP + SIZE, 0);
    });
    copies.flush();

    const trouble = seg(t, jam, jam + 0.25) * (1 - seg(t, clear, clear + 0.25));
    [first, other].forEach(({ head, lamp }, lane) => {
      const near = Math.min(...times.presses.filter((p) => p[1] === lane).map((p) => Math.abs(t - p[0])));
      head.position.y = lerp(TOP + SIZE - 0.08, 1.95, out3(clamp((near - 0.02) / 0.2)));
      lamp.material.color.copy(lampOk).lerp(lampBad, lane ? 0 : trouble);
      lamp.material.emissive.copy(lamp.material.color);
    });
  }
  return { scene, camera, pose, anchors, light: { extent: 11 } };
}

mount(createWorld);
