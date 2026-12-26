// Draws one 3D world on the HyperFrames seek protocol. Every frame is the average of several
// exposures. Each exposure moves the sun, the sky light, the pixel grid and the clock a little, so
// soft shadows, shade in corners, clean edges and motion blur all come out of one average.
//
//   import { mount } from "./stage.js";
//   mount((env) => ({ scene, camera, pose, light, anchors }));
//
// pose(t) puts everything where it is at t seconds and reads nothing but t. `light` and `anchors`
// may be changed inside pose. How many exposures: the "samples" variable in index.html.
import * as T from "./vendor/three.min.js";

const LIGHT = {
  dir: new T.Vector3(-0.55, 1, 0.62), color: "#fff1dc", power: 3, soft: 0.13, // the sun, and how wide it is
  sky: 1.6, skyColor: "#e6f1ff",
  center: new T.Vector3(), extent: 9, // shadows reach this far around center
};

export function mount(createWorld) {
  const root = document.querySelector('[data-composition-id="main"]');
  const canvas = document.getElementById("world");
  const W = Number(root.dataset.width), H = Number(root.dataset.height), fps = Number(root.dataset.fps) || 30;
  const samples = Math.max(1, Math.round(Number(window.__hyperframes?.getVariables?.().samples) || 24));

  const renderer = new T.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.toneMapping = T.NoToneMapping; // done once, on the average

  const target = (type, options) => new T.WebGLRenderTarget(W, H, { type, colorSpace: T.LinearSRGBColorSpace, ...options });
  const one = target(T.HalfFloatType, { samples: 4 });
  const sum = target(T.FloatType, { depthBuffer: false, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
  const vertexShader = "varying vec2 v; void main() { v = uv; gl_Position = vec4(position.xy, 0., 1.); }";
  const add = new T.FullScreenQuad(new T.ShaderMaterial({
    uniforms: { frame: { value: one.texture }, weight: { value: 1 } }, vertexShader,
    fragmentShader: "varying vec2 v; uniform sampler2D frame; uniform float weight; void main() { gl_FragColor = vec4(min(texture2D(frame, v).rgb, vec3(8.)) * weight, weight); }",
    blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, depthTest: false, depthWrite: false, transparent: true,
  }));
  // Neutral tone curve (keeps the hue of the materials), a light vignette, sRGB, and a dither against bands on plain walls.
  const show = new T.FullScreenQuad(new T.ShaderMaterial({
    uniforms: { frame: { value: sum.texture } }, vertexShader, depthTest: false, depthWrite: false,
    fragmentShader: `varying vec2 v; uniform sampler2D frame;
      vec3 neutral(vec3 c) { float x = min(c.r, min(c.g, c.b)), o = x < .08 ? x - 6.25 * x * x : .04; c -= o; float p = max(c.r, max(c.g, c.b));
        if (p < .76) return c; float n = 1. - .0576 / (p - .52); c *= n / p; return mix(c, vec3(n), 1. - 1. / (.15 * (p - n) + 1.)); }
      void main() { vec3 c = neutral(texture2D(frame, v).rgb); vec2 q = v - .5; c *= 1. - .2 * dot(q, q);
        c = mix(c * 12.92, 1.055 * pow(max(c, 0.), vec3(1. / 2.4)) - .055, step(.0031308, c));
        float h = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); gl_FragColor = vec4(c + (h - .5) * 2.2 / 255., 1.); }`,
  }));

  // The world is built under a fixed seed, so every page load (every render worker) builds the same one.
  const random = Math.random;
  let state = 7;
  Math.random = () => (state = (state * 16807) % 2147483647) / 2147483647;
  const env = new T.PMREMGenerator(renderer).fromScene(new T.RoomEnvironment(), 0.04).texture;
  const world = createWorld(env);
  Math.random = random;
  const { scene, camera, anchors = {} } = world;
  scene.environment ??= env;

  const lamp = () => {
    const l = new T.DirectionalLight("#fff", 1);
    l.castShadow = true;
    l.shadow.mapSize.set(2048, 2048);
    l.shadow.bias = -0.0004;
    l.shadow.normalBias = 0.025;
    l.shadow.camera.near = 1;
    l.shadow.camera.far = 90;
    scene.add(l, l.target);
    return l;
  };
  const sun = lamp(), sky = lamp(), X = new T.Vector3(1, 0, 0), dir = new T.Vector3(), a = new T.Vector3(), b = new T.Vector3();
  function aim(l, toward, L) {
    l.target.position.copy(L.center);
    l.position.copy(L.center).addScaledVector(toward.normalize(), 40);
    l.target.updateMatrixWorld();
    const c = l.shadow.camera;
    if (c.right === L.extent) return;
    c.left = c.bottom = -L.extent;
    c.right = c.top = L.extent;
    c.updateProjectionMatrix();
  }
  function lightFor(i) {
    const L = { ...LIGHT, ...world.light }, turn = i * 2.399963, r = Math.sqrt((i + 0.5) / samples) * L.soft;
    dir.copy(L.dir).normalize();
    a.crossVectors(X, dir).normalize();
    b.crossVectors(dir, a);
    sun.color.set(L.color);
    sun.intensity = L.power;
    sky.color.set(L.skyColor);
    sky.intensity = L.sky;
    aim(sun, dir.addScaledVector(a, r * Math.cos(turn)).addScaledVector(b, r * Math.sin(turn)), L);
    const v = ((i * 0.618034) % 1) * 0.9, q = Math.sqrt(v), s = turn * 1.7 + 0.5; // one point of the sky per exposure
    aim(sky, dir.set(q * Math.cos(s), Math.sqrt(1 - v), Math.abs(q * Math.sin(s)) * 0.9 + 0.1), L);
  }

  // Labels: <div class="tag" data-anchor="gate" data-from="1" data-to="3" data-dx="150" data-dy="-120">text</div>
  // stand (dx, dy) pixels from anchors.gate, a point of the world, with a line to it.
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("class", "tag-lines");
  svg.setAttribute("aria-hidden", "true");
  const tags = [...document.querySelectorAll(".tag[data-anchor]")].map((el) => {
    const line = svg.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "line")), d = el.dataset;
    return { el, line, name: d.anchor, from: Number(d.from), to: Number(d.to), dx: Number(d.dx), dy: Number(d.dy), w: 0, h: 0 };
  });
  if (tags.length) tags[0].el.before(svg);
  const point = new T.Vector3(), within = (x) => Math.min(1, Math.max(0, x));
  function placeTags(t) {
    for (const g of tags) {
      const k = within((t - g.from) / 0.2) * within((g.to - t) / 0.15);
      g.el.style.opacity = g.line.style.opacity = k;
      if (!k) continue;
      if (!anchors[g.name]) throw new Error(`the world has no anchor "${g.name}"`);
      point.copy(anchors[g.name]).project(camera);
      const x = (point.x * 0.5 + 0.5) * W, y = (0.5 - point.y * 0.5) * H, cx = x + g.dx, cy = y + g.dy;
      g.el.style.transform = `translate(${cx - g.w / 2}px, ${cy - g.h / 2}px)`;
      const near = (p, c, half) => Math.min(c + half, Math.max(c - half, p)); // the closest point of the label
      const ends = { x1: x, y1: y, x2: near(x, cx, g.w / 2 + 10), y2: near(y, cy, g.h / 2 + 4) };
      for (const name in ends) g.line.setAttribute(name, ends[name]);
    }
  }

  const pixel = new Uint8Array(4), gl = renderer.getContext();
  let shown = null;
  function draw(t) {
    if (t === shown) return;
    renderer.setRenderTarget(sum);
    renderer.setClearColor(0, 0);
    renderer.clear();
    for (let i = 0; i < samples; i++) {
      world.pose(t + 1e-4 + (((i + 0.5) / samples) * 0.5) / fps); // the shutter is open for half a frame
      scene.updateMatrixWorld(true);
      lightFor(i);
      camera.setViewOffset(W, H, ((i * 0.754877666) % 1) - 0.5, ((i * 0.569840291) % 1) - 0.5, W, H);
      renderer.setRenderTarget(one);
      renderer.autoClear = true;
      renderer.render(scene, camera);
      camera.clearViewOffset();
      add.material.uniforms.weight.value = 1 / samples;
      renderer.autoClear = false;
      renderer.setRenderTarget(sum);
      add.render(renderer);
      renderer.autoClear = true;
    }
    renderer.setRenderTarget(null);
    show.render(renderer);
    world.pose(t);
    camera.updateMatrixWorld();
    placeTags(t);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); // waits until the GPU has finished
    shown = t;
  }

  async function setup() {
    await document.fonts.ready;
    for (const g of tags) [g.w, g.h] = [g.el.offsetWidth, g.el.offsetHeight];
    world.pose(0);
    lightFor(0);
    await renderer.compileAsync(scene, camera);
    draw(0); // the first frame a renderer draws can differ from later ones
    shown = null;
  }
  const ready = setup();
  window.__hf = window.__hf || {};
  window.__hf.buildReady = window.__hf.buildReady || {};
  window.__hf.buildReady.world = ready;
  let queue = ready;
  window.addEventListener("hf-seek", (event) => {
    const t = event.detail.time;
    queue = queue.catch(() => {}).then(() => ready).then(() => draw(t));
    event.detail.waitUntil(queue);
  });
}
