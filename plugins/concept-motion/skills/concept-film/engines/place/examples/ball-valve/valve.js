/**
 * A full-bore ball valve in the drain line of a tank, built from its sections. The pipe runs along x, the stem along y,
 * and the saw cuts at z = 0. The middle of the ball is the origin of everything here; HEIGHT lifts it off the floor.
 */
import { arc, arrow, dress, hatch, Kit, streaks, stream, THREE } from "/core/runtime/kit.js";
import { PhysicalMaterials } from "/core/runtime/physical-world.js";
import { lerp, smoothstep } from "/core/runtime/motion.js";

export const HEIGHT = 4.6;
export const R = 1.2, BORE = 0.8; // the ball and its hole, as wide as the inside of the pipe
const CUT = 4.4; // the pipe is sawn open as far as this on both sides
const PIPE = 1.1, THREAD = [1.6, 2.95]; // outer radius of the pipe, and where it is screwed in
const TANK = -10, TAP = { x: 8.1, bend: 1.5, mouth: -2.7 }; // the tank's wall, and the elbow with its open end

// ---------- sections: [radius, place along the axis] ----------
const degrees = (radius) => (Math.acos(radius / R) * 180) / Math.PI; // where a circle of this radius lies on the ball
const mirror = (section) => section.map(([r, x]) => [r, -x]);
const ball = arc(0, 0, R, -degrees(BORE), degrees(BORE), 24);
const seat = [...arc(0, 0, R, degrees(BORE), degrees(1.07), 8), [1.25, 0.56], [1.25, 1.2], [BORE, 1.2]]; // it lies on the ball
const thread = Array.from({ length: 21 }, (_, i) => [i % 2 ? PIPE - 0.09 : PIPE, lerp(...THREAD, i / 20)]); // one line for both parts
const pipe = [[BORE, THREAD[0]], ...thread, [PIPE, CUT], [BORE, CUT]];
const inside = [[1.42, 0.5], [1.25, 0.56], [1.25, 1.2], [BORE, 1.2], [BORE, THREAD[0]], ...thread]; // of the body, from the middle to one end
const shoulder = Array.from({ length: 13 }, (_, i) => [lerp(1.4, 1.85, smoothstep(0, 12, i)), lerp(1.85, 0.95, i / 12)]);
const body = [...mirror(inside).reverse(), ...inside, [1.34, 2.95], [1.4, 2.89], ...shoulder, ...mirror(shoulder).reverse(), [1.4, -2.89], [1.34, -2.95]];
const neck = [[0.36, 1.42], [0.86, 1.42], [0.86, 2.78], [0.8, 2.84], [0.62, 2.84], [0.62, 1.95], [0.36, 1.95]];
const gland = [[0.35, 2.5], [0.61, 2.5], [0.61, 2.9], [0.92, 2.9], [0.92, 3.08], [0.87, 3.13], [0.35, 3.13]];
const spanner = arc(0, 0, 1.88, 0, 360, 6); // the hexagon on both ends of the body, seen along the pipe

// ---------- materials: what is sawn has the colour of its part, lighter, and the lines of a drawing ----------
const enamel = (color, roughness = 0.4) => new THREE.MeshPhysicalMaterial({ color, roughness, clearcoat: 0.5, clearcoatRoughness: 0.35 });
const matt = (color, roughness = 0.75) => new THREE.MeshStandardMaterial({ color, roughness });
const zinc = PhysicalMaterials.brushedMetal("#8D969E", 0.7, 0.42);
const materials = {
  body: PhysicalMaterials.brushedMetal("#C8983F", 0.62, 0.44), bodyCut: hatch("#EBC673"),
  pipe: zinc, pipeCut: hatch("#A3ADB6", { flip: true }),
  gland: zinc, glandCut: hatch("#A3ADB6", { flip: true }),
  seat: matt("#F6F6F2", 0.6), seatCut: hatch("#FFFFFF", { flip: true, size: 0.3, line: "#B9BEC4" }),
  packing: matt("#3B3F45"), packingCut: hatch("#5A6068", { flip: true, size: 0.26, line: "#23262A" }),
  ball: new THREE.MeshPhysicalMaterial({ color: "#A7B3BF", metalness: 0.55, roughness: 0.24, clearcoat: 0.6, clearcoatRoughness: 0.12 }),
  ballCut: hatch("#F0A493", { line: "#B53D30" }), // the red of the lever: what is red turns
  steel: PhysicalMaterials.brushedMetal("#AEB6BE", 0.85, 0.3), dark: enamel("#3C434B", 0.55), red: enamel("#D4342A", 0.38),
  tank: enamel("#E9ECEE", 0.45), pit: matt("#1B1D20", 0.95),
};

/** What the saw goes through: the half behind it, or with `lid` the half in front of it. */
function housing(lid, parent) {
  const kit = new Kit(), cut = { open: "z", lid };
  kit.turned("body", body, { axis: "x", ...cut }).turned("body", neck, cut).turned("gland", gland, cut);
  for (const side of [(section) => section, mirror]) {
    kit.turned("seat", side(seat), { axis: "x", ...cut }).turned("pipe", side(pipe), { axis: "x", ...cut });
    const [from, to] = side([[0, 1.98], [0, 2.8]]).map(([, x]) => x).sort((a, b) => a - b);
    kit.prism("body", spanner, { holes: [arc(0, 0, 1.38, 0, 360, 48)], axis: "x", from, to, ...cut });
  }
  for (let i = 0; i < 3; i++) kit.turned("packing", [[0.35, 0], [0.61, 0], [0.61, 0.16], [0.35, 0.16]], { y: 1.97 + i * 0.175, ...cut });
  return dress(kit.bake(), materials, parent);
}

/** Lever, stem and ball: one rigid piece that turns round y. At 0 the hole and the lever lie along the pipe. */
function rotor(parent) {
  const group = new THREE.Group();
  parent.add(group);
  const lever = new Kit()
    .box("steel", 0, 1.12, 0, 0.3, 0.5, 0.74, 0.03) // the tongue that turns the ball
    .cyl("steel", 0, 1.335, 0, 0.52, 0.13)
    .cyl("steel", 0, 2.35, 0, 0.34, 1.95)
    .cyl("steel", 0, 3.66, 0, 0.2, 0.5)
    .cyl("steel", 0, 3.56, 0, 0.42, 0.26, "y", 0.42, 6)
    .box("steel", 0, 3.34, 0, 1.05, 0.16, 1.0, 0.04)
    .box("steel", -0.92, 3.58, 0, 1.05, 0.16, 0.86, 0.04, 0, 0, -0.5)
    .box("steel", -2.2, 3.82, 0, 1.9, 0.16, 0.86, 0.04)
    .box("red", -4.25, 3.82, 0, 4.9, 0.44, 1.06, 0.2);
  dress(lever.bake(), materials, group);
  // A sawn ball would take its cut along when it turns. So the whole one turns, and the sawn one stands in for it at rest.
  const [whole, back, front] = [{}, { open: "z" }, { open: "z", lid: true }].map((cut) => dress(new Kit().turned("ball", ball, { axis: "x", ...cut }).bake(), materials, group));
  return { group, whole, back, front };
}

/** The line round the valve: tank, supports, elbow, floor drain and the wall behind. */
function surroundings(parent) {
  const kit = new Kit(), tube = (from, to, outer = PIPE) => [[BORE, from], [BORE, to], [outer, to], [outer, from]];
  kit.turned("pipe", tube(TANK, -CUT), { axis: "x" }).turned("pipe", tube(CUT, TAP.x - TAP.bend), { axis: "x" });
  kit.add("pipe", new THREE.TorusGeometry(TAP.bend, PIPE, 48, 32, Math.PI / 2), TAP.x - TAP.bend, -TAP.bend, 0);
  kit.turned("pipe", tube(TAP.mouth, -TAP.bend), { x: TAP.x });
  const collar = [[PIPE - 0.05, -0.3], [1.3, -0.3], [1.36, -0.24], [1.36, 0.24], [1.3, 0.3], [PIPE - 0.05, 0.3]];
  kit.turned("pipe", collar, { axis: "x", x: TAP.x - TAP.bend }).turned("pipe", collar, { x: TAP.x, y: -TAP.bend });
  kit.turned("tank", [[0, 0.9 - HEIGHT], [6.5, 0.9 - HEIGHT], [7, 1.4 - HEIGHT], [7, 16], [0, 16]], { x: TANK - 7, sides: 180 });
  kit.turned("dark", [[6.1, -HEIGHT], [6.1, 0.95 - HEIGHT], [6.4, 0.95 - HEIGHT], [6.4, -HEIGHT]], { x: TANK - 7, sides: 180 });
  kit.turned("pipe", tube(-0.3, 0.3, 2.16), { axis: "x", x: TANK + 0.25 }).bolts("steel", TANK + 0.63, 0, 0, 1.65, 8, "x", 0.2);
  for (const x of [-6.3, 5.0]) {
    kit.box("dark", x, 0.08 - HEIGHT, 0, 1.5, 0.16, 1.9, 0.04).cyl("dark", x, (-HEIGHT - 1.1) / 2, 0, 0.24, HEIGHT - 1.1);
    kit.turned("dark", [[PIPE, -0.3], [1.27, -0.3], [1.27, 0.3], [PIPE, 0.3]], { axis: "x", x });
    for (const z of [-0.7, 0.7]) kit.cyl("steel", x, 0.2 - HEIGHT, z, 0.14, 0.14, "y", 0.14, 6);
  }
  kit.box("pit", TAP.x, 0.012 - HEIGHT, 0, 3.5, 0.02, 3.5, 0.005);
  for (const s of [-1.82, 1.82]) kit.box("dark", TAP.x + s, 0.05 - HEIGHT, 0, 0.2, 0.1, 3.84, 0.02).box("dark", TAP.x, 0.05 - HEIGHT, s, 3.84, 0.1, 0.2, 0.02);
  for (let i = -4; i <= 4; i++) kit.box("dark", TAP.x + i * 0.37, 0.045 - HEIGHT, 0, 0.13, 0.08, 3.6, 0.02);
  dress(kit.bake(), materials, parent);
  const wall = new Kit().box("wall", 0, 9, -9.3, 90, 18, 0.4, 0.01).box("paint", 0, 2.6, -9.06, 90, 5.2, 0.1, 0.01).box("base", 0, 0.35, -8.98, 90, 0.7, 0.16, 0.03);
  dress(wall.bake(), { wall: PhysicalMaterials.stone("#E4E0D7"), paint: PhysicalMaterials.stone("#A9B5AE"), base: PhysicalMaterials.stone("#5E6864") }, parent).position.y = -HEIGHT;
}

/** The water: in the cut, in the pipe that is still whole on both sides of it, and out of the elbow. */
function water(parent) {
  const blue = "#2B86E0", line = stream(2 * CUT, 2 * BORE, blue, { arrows: 6 });
  line.position.set(-CUT, 0, -0.012);
  const [, far] = [-1, 1].map((k) => { // a disc where the water goes on
    const m = new THREE.Mesh(new THREE.CircleGeometry(BORE, 48), matt(k < 0 ? blue : "#1D62B0", 0.25));
    m.position.x = k * (CUT - 0.004);
    m.rotation.y = (-k * Math.PI) / 2;
    parent.add(m);
    return m;
  });
  const push = [-0.46, 0, 0.46].map((y) => { const m = arrow(0.74, 0.38); m.position.set(-Math.sqrt(R * R - y * y) - 0.05, y, -0.006); return m; }); // the tips touch the ball
  const drops = streaks(blue);
  drops.wrapT = THREE.RepeatWrapping;
  drops.rotation = Math.PI / 2;
  drops.repeat.set(0.35, 1.6);
  const falling = [[0.74, TAP.mouth + 0.3], [0.72, TAP.mouth], [0.62, TAP.mouth - 0.7], [0.55, 0.5 - HEIGHT], [0.62, 0.16 - HEIGHT], [0.95, 0.09 - HEIGHT], [0, 0.09 - HEIGHT], [0, TAP.mouth + 0.3]];
  const jet = dress(new Kit().turned("jet", falling, { x: TAP.x }).bake(), { jet: new THREE.MeshPhysicalMaterial({ map: drops, roughness: 0.12, clearcoat: 1, transparent: true, opacity: 0.88 }) }, parent);
  parent.add(line, ...push);

  return {
    /** `gone`: how far the water has run. `front`: how much of the sawn line it fills. `running`, `pressing`: its arrows, 0 to 1. */
    set({ gone, front, running, pressing }) {
      line.run(gone, 0, front, running);
      far.visible = front > 0.99;
      jet.visible = gone > 2 * CUT;
      drops.offset.y = gone * 0.4;
      for (const m of push) { m.visible = pressing > 0.02; m.scale.setScalar(Math.max(pressing, 0.02)); }
    },
    SHUT: (CUT - 0.92) / (2 * CUT), // as far as the ball's metal
  };
}

export function buildValve(scene) {
  const rig = new THREE.Group();
  rig.position.y = HEIGHT;
  scene.add(rig);
  surroundings(rig);
  return { back: housing(false, rig), cover: housing(true, rig), turn: rotor(rig), water: water(rig) };
}
