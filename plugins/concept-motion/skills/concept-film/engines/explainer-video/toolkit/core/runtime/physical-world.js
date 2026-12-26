/**
 * concept-film, explainer-video engine · core/runtime/physical-world.js
 * A lit three.js world drawn onto the stage: filmic tone mapping, one motivated sun with soft shadows, reflections
 * from a procedural environment (no image files), materials with grain, large type, and a paper-tear transition.
 *
 * The idea behind it: show each concept as a real place or object, not as a dashboard of glowing rounded boxes.
 */

import * as THREE from "/node_modules/three/build/three.module.js";
import { clamp, createRng, lerp, noise2D, Easing, TAU, withAlpha } from "./motion.js";
import { FONT, withFont } from "./font.js";

export { THREE };

export const WORLD_PRESETS = {
  "gallery-daylight": {
    bgTop: "#FBF9F5",
    bgBottom: "#EAE5DC",
    fogColor: "#EFECE4",
    fogDensity: 0.014,
    exposure: 1.08,
    hemiSky: 0xffffff,
    hemiGround: 0xd6cfc2,
    hemiIntensity: 0.95,
    sunColor: 0xfff6e8,
    sunIntensity: 2.35,
    sunPos: [9, 15, 10],
    rimColor: 0xdbeafe,
    rimIntensity: 0.55,
    rimPos: [-10, 6, -8],
    floorColor: "#ECE7DE",
    isLight: true,
    inkPrimary: "#14161C",
    inkSecondary: "#5A5E6B",
    accent: "#E11D48",
  },
  "stratosphere-noon": {
    bgTop: "#1E4E8C",
    bgBottom: "#DCEAF7",
    fogColor: "#C9DFF2",
    fogDensity: 0.012,
    exposure: 1.12,
    hemiSky: 0xdbeafe,
    hemiGround: 0x94a3b8,
    hemiIntensity: 0.9,
    sunColor: 0xfffbeb,
    sunIntensity: 2.6,
    sunPos: [12, 20, 11],
    rimColor: 0x93c5fd,
    rimIntensity: 0.7,
    rimPos: [-12, 8, -10],
    floorColor: "#E2E8F0",
    isLight: true,
    inkPrimary: "#0F172A",
    inkSecondary: "#334155",
    accent: "#2563EB",
  },
  "desert-monument": {
    bgTop: "#DFC9A6",
    bgBottom: "#F5EDE0",
    fogColor: "#E8D7BC",
    fogDensity: 0.015,
    exposure: 1.10,
    hemiSky: 0xfff3db,
    hemiGround: 0xb89972,
    hemiIntensity: 0.82,
    sunColor: 0xffdf9e,
    sunIntensity: 2.85,
    sunPos: [15, 11, 8],
    rimColor: 0xfde68a,
    rimIntensity: 0.45,
    rimPos: [-10, 5, -9],
    floorColor: "#DECBB1",
    isLight: true,
    inkPrimary: "#1C1917",
    inkSecondary: "#57534E",
    accent: "#C2410C",
  },
  "sunlit-concrete": {
    bgTop: "#F2EFE9",
    bgBottom: "#DDD7CC",
    fogColor: "#E7E2D8",
    fogDensity: 0.013,
    exposure: 1.06,
    hemiSky: 0xfafaf9,
    hemiGround: 0xa8a29e,
    hemiIntensity: 0.78,
    sunColor: 0xfff2d6,
    sunIntensity: 2.75,
    sunPos: [11, 13, 7],
    rimColor: 0xe2e8f0,
    rimIntensity: 0.5,
    rimPos: [-9, 7, -7],
    floorColor: "#E3DED4",
    isLight: true,
    inkPrimary: "#18181B",
    inkSecondary: "#52525B",
    accent: "#DC2626",
  },
  "sunset-ocean": {
    bgTop: "#1A162B",
    bgBottom: "#D97736",
    fogColor: "#2A1F33",
    fogDensity: 0.018,
    exposure: 1.15,
    hemiSky: 0xfdba74,
    hemiGround: 0x091326,
    hemiIntensity: 0.65,
    sunColor: 0xff9e44,
    sunIntensity: 3.1,
    sunPos: [0, 5.5, -18],
    rimColor: 0x38bdf8,
    rimIntensity: 0.65,
    rimPos: [-9, 7, 10],
    floorColor: "#071224",
    isLight: false,
    inkPrimary: "#FAF8F5",
    inkSecondary: "rgba(250,248,245,0.74)",
    accent: "#FDBA74",
  },
  "noir-maquette": {
    bgTop: "#0F1117",
    bgBottom: "#1B1F2A",
    fogColor: "#12151E",
    fogDensity: 0.020,
    exposure: 1.18,
    hemiSky: 0x94a3b8,
    hemiGround: 0x090b10,
    hemiIntensity: 0.42,
    sunColor: 0xfff1d6,
    sunIntensity: 3.2,
    sunPos: [7, 15, 8],
    rimColor: 0x67e8f9,
    rimIntensity: 0.85,
    rimPos: [-10, 6, -9],
    floorColor: "#141720",
    isLight: false,
    inkPrimary: "#F8FAFC",
    inkSecondary: "rgba(226,232,240,0.72)",
    accent: "#F43F5E",
  },
};

const _texCache = new Map();

/**
 * Generates a deterministic procedural bump/roughness grain texture for physical materials.
 */
export function getProceduralGrainTexture(kind = "paper", seed = 101) {
  const key = `${kind}:${seed}`;
  if (_texCache.has(key)) return _texCache.get(key);

  const size = 256;
  const c = document.createElement("canvas");
  c.width = size;
  c.height = size;
  const g = c.getContext("2d");
  const img = g.createImageData(size, size);
  const d = img.data;
  const rng = createRng(seed);

  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = (y * size + x) * 4;
      let v = 128;
      if (kind === "paper") {
        const n1 = noise2D(x * 0.14, y * 0.14, seed) * 24;
        const fiber = noise2D(x * 0.65, y * 0.08, seed + 7) * 14;
        v = clamp(198 + n1 + fiber + (rng() - 0.5) * 12, 0, 255);
      } else if (kind === "concrete") {
        const n1 = noise2D(x * 0.07, y * 0.07, seed) * 34;
        const pit = rng() > 0.96 ? -38 : 0;
        v = clamp(176 + n1 + pit + (rng() - 0.5) * 18, 0, 255);
      } else if (kind === "brushed") {
        const streak = noise2D(x * 0.03, y * 0.85, seed) * 28;
        v = clamp(185 + streak + (rng() - 0.5) * 8, 0, 255);
      }
      d[i] = v;
      d[i + 1] = v;
      d[i + 2] = v;
      d[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  _texCache.set(key, tex);
  return tex;
}

/**
 * Builds a procedural studio environment cubemap/PMREM so glass, brass, water & paper
 * exhibit realistic specular & diffuse light response without external HDRI files.
 */
function buildProceduralEnvironment(renderer, preset) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(preset.bgTop);

  // Soft overhead softbox panel
  const topPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(30, 30),
    new THREE.MeshBasicMaterial({ color: preset.sunColor, side: THREE.DoubleSide })
  );
  topPanel.position.set(preset.sunPos[0] * 0.6, 14, preset.sunPos[2] * 0.6);
  topPanel.lookAt(0, 0, 0);
  envScene.add(topPanel);

  // Side cool fill bounce card
  const sidePanel = new THREE.Mesh(
    new THREE.PlaneGeometry(24, 16),
    new THREE.MeshBasicMaterial({ color: preset.rimColor, side: THREE.DoubleSide })
  );
  sidePanel.position.set(-14, 5, -8);
  sidePanel.lookAt(0, 0, 0);
  envScene.add(sidePanel);

  // Ground bounce plane
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(40, 40),
    new THREE.MeshBasicMaterial({ color: preset.floorColor, side: THREE.DoubleSide })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -6;
  envScene.add(ground);

  const rt = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return rt.texture;
}

/**
 * Creates the world. Set `camera` each frame, then call `renderToStage(stage)`; `projectWorldToStage(stage, v)` gives
 * the canvas position of a 3D point, so a label can stay on a moving part.
 * Options: fov, exposure, fogDensity (0 turns fog off), shadowSpan (half width of the shadow area; `shadowAround` moves
 * and resizes it), floor: false, floorColor, floorY.
 */
export function createPhysicalWorld(presetName = "gallery-daylight", opts = {}) {
  const preset = WORLD_PRESETS[presetName];
  if (!preset) throw new Error(`There is no world "${presetName}". Choose from: ${Object.keys(WORLD_PRESETS).join(", ")}`);
  const canvas = document.createElement("canvas");

  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = opts.exposure ?? preset.exposure;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.environment = buildProceduralEnvironment(renderer, preset);
  if ((opts.fogDensity ?? preset.fogDensity) > 0) {
    scene.fog = new THREE.FogExp2(preset.fogColor, opts.fogDensity ?? preset.fogDensity);
  }

  const camera = new THREE.PerspectiveCamera(opts.fov || 38, 16 / 9, 0.1, 300);
  camera.position.set(0, 3.2, 11.5);

  const hemi = new THREE.HemisphereLight(preset.hemiSky, preset.hemiGround, preset.hemiIntensity);
  scene.add(hemi);

  const sun = new THREE.DirectionalLight(preset.sunColor, preset.sunIntensity);
  sun.position.set(...preset.sunPos);
  sun.castShadow = true;
  const shadowSpan = opts.shadowSpan || 14;
  sun.shadow.mapSize.width = 4096;
  sun.shadow.mapSize.height = 4096;
  sun.shadow.camera.near = 0.5;
  sun.shadow.camera.far = 85;
  sun.shadow.camera.left = -shadowSpan;
  sun.shadow.camera.right = shadowSpan;
  sun.shadow.camera.top = shadowSpan;
  sun.shadow.camera.bottom = -shadowSpan;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  scene.add(sun);

  const rim = new THREE.DirectionalLight(preset.rimColor, preset.rimIntensity);
  rim.position.set(...preset.rimPos);
  scene.add(rim);

  let floor = null;
  if (opts.floor !== false) {
    const concreteTex = getProceduralGrainTexture("concrete", 204);
    floor = new THREE.Mesh(
      new THREE.PlaneGeometry(160, 160),
      new THREE.MeshStandardMaterial({
        color: opts.floorColor || preset.floorColor,
        roughness: 0.88,
        metalness: 0.04,
        bumpMap: concreteTex,
        bumpScale: 0.015,
      })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = opts.floorY ?? 0;
    floor.receiveShadow = true;
    scene.add(floor);
  }

  let lastW = 0;
  let lastH = 0;
  const sunWay = new THREE.Vector3(), sunSet = new THREE.Vector3(NaN); // from the subject to the sun, and where it was put

  return {
    THREE,
    preset,
    canvas,
    renderer,
    scene,
    camera,
    sun,
    hemi,
    rim,
    floor,
    /**
     * Paints the backdrop gradient and draws the 3D world over it.
     */
    renderToStage(st, bgOverride = null) {
      const { W, H } = st;
      if (W !== lastW || H !== lastH) {
        lastW = W;
        lastH = H;
        renderer.setSize(W, H, false);
        camera.aspect = W / H;
        camera.updateProjectionMatrix();
      }

      const { ctx } = st;
      ctx.save();
      const topC = bgOverride?.bgTop || preset.bgTop;
      const botC = bgOverride?.bgBottom || preset.bgBottom;
      const g = ctx.createLinearGradient(0, 0, 0, H);
      g.addColorStop(0, topC);
      g.addColorStop(1, botC);
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);

      renderer.render(scene, camera);
      ctx.drawImage(canvas, 0, 0, W, H);
      ctx.restore();
    },
    /**
     * Gives shadows to what lies within `span` of `point`. The same shadow map spent on less is sharper, so a close-up
     * gets a small span and a wide shot a large one. The light keeps its direction. Call it in `draw`, before the picture.
     */
    shadowAround(point, span) {
      if (!sunSet.equals(sun.position)) sunWay.copy(sun.position).setLength(42); // the film has placed the sun
      sun.target.position.copy(point);
      sun.target.updateMatrixWorld();
      sunSet.copy(sun.position.copy(point).add(sunWay));
      Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span });
      sun.shadow.camera.updateProjectionMatrix();
    },
    /** Puts the camera `distance` from `point` and looks at it: `turn` degrees round it (0 the front, 90 the right), `lift` degrees up. */
    lookFrom(point, turn, lift, distance) {
      camera.position.setFromSphericalCoords(distance, ((90 - lift) * Math.PI) / 180, (turn * Math.PI) / 180).add(point);
      camera.lookAt(point);
      camera.updateMatrixWorld();
    },
    /** Canvas position of a 3D point. Call it after the camera is set and its matrices are up to date. */
    projectWorldToStage(st, vec3) {
      const v = vec3.clone().project(camera);
      return {
        x: (v.x * 0.5 + 0.5) * st.W,
        y: (-v.y * 0.5 + 0.5) * st.H,
        visible: v.z >= -1 && v.z <= 1,
      };
    },
  };
}

/**
 * Ready-made tactile PBR materials so objects feel physical (paper, stone, glass, gold, water).
 */
export const PhysicalMaterials = {
  paper(color = "#FAF7F0") {
    const tex = getProceduralGrainTexture("paper", 11);
    return new THREE.MeshStandardMaterial({
      color,
      roughness: 0.86,
      metalness: 0.02,
      bumpMap: tex,
      bumpScale: 0.018,
    });
  },
  stone(color = "#E5E0D5") {
    const tex = getProceduralGrainTexture("concrete", 37);
    return new THREE.MeshStandardMaterial({
      color,
      roughness: 0.78,
      metalness: 0.05,
      bumpMap: tex,
      bumpScale: 0.028,
    });
  },
  brushedMetal(color = "#D4AF37", metalness = 0.86, roughness = 0.24) {
    const tex = getProceduralGrainTexture("brushed", 73);
    return new THREE.MeshStandardMaterial({
      color,
      metalness,
      roughness,
      bumpMap: tex,
      bumpScale: 0.008,
    });
  },
  glass(color = "#E0F2FE", opacity = 0.36) {
    return new THREE.MeshPhysicalMaterial({
      color,
      transparent: true,
      opacity,
      roughness: 0.06,
      metalness: 0.05,
      transmission: 0.72,
      ior: 1.48,
      thickness: 1.2,
      clearcoat: 1.0,
      clearcoatRoughness: 0.05,
    });
  },
  matteCeramic(color = "#FFFFFF") {
    return new THREE.MeshPhysicalMaterial({
      color,
      roughness: 0.32,
      metalness: 0.02,
      clearcoat: 0.35,
      clearcoatRoughness: 0.25,
    });
  },
};

/**
 * One large word or number standing in the scene, with an optional quiet line under it.
 */
export function drawMonumentType(st, {
  text,
  subtext = "",
  x,
  y,
  size = 96,
  subSize = 26,
  serif = false,
  italic = false,
  align = "left",
  color = "#14161C",
  subColor = "#52525B",
  alpha = 1,
  maxWidth = null,
}) {
  if (alpha <= 0.01 || !text) return;
  const { ctx } = st;
  ctx.save();
  ctx.globalAlpha = clamp(alpha, 0, 1);

  st.drawText(text, x, y, {
    size,
    weight: serif ? (italic ? 400 : 700) : 800,
    style: italic ? "italic" : "normal",
    family: serif ? withFont('Georgia, "Times New Roman", serif') : FONT,
    color,
    align,
    baseline: "top",
    maxWidth: maxWidth || st.safe.w * 0.88,
    letterSpacing: size * (serif ? -0.02 : -0.03),
  });

  if (subtext) {
    st.drawText(subtext, x, y + size * 1.08, {
      size: subSize,
      weight: 500,
      color: subColor,
      align,
      baseline: "top",
      maxWidth: maxWidth || st.safe.w * 0.78,
    });
  }
  ctx.restore();
}

/**
 * A caption with no box: dark text on bright worlds, light text on dark ones. One line, or two when it is long.
 * `?nocap=1` leaves it out.
 */
export function drawPhysicalCaption(st, text, preset, opts = {}) {
  if (!text || !st.showCaptions) return;
  const isLight = opts.isLight ?? (preset ? preset.isLight : true);
  const { ctx } = st;
  const y = opts.y ?? (st.isPortrait ? st.safe.bottom - 64 : st.safe.bottom - 44); // middle of the last line
  const size = opts.size ?? (st.isPortrait ? 42 : 36);
  const style = opts.italic ? "italic" : "normal";
  const family = opts.serif ? withFont('Georgia, "Times New Roman", serif') : FONT;
  const maxWidth = st.safe.w * 0.96;

  ctx.save();
  ctx.font = `${style} 600 ${size}px ${family}`;
  const lines = st.captionLines(text, maxWidth);
  if (!isLight) {
    ctx.shadowColor = "rgba(0,0,0,0.68)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetY = 3;
  } else {
    ctx.shadowColor = "rgba(255,255,255,0.85)";
    ctx.shadowBlur = 14;
  }
  lines.forEach((line, i) =>
    st.drawText(line, st.W / 2, y - (lines.length - 1 - i) * size * 1.36, {
      size,
      weight: 600,
      style,
      family,
      color: isLight ? "#14161C" : "#F8FAFC",
      align: "center",
      baseline: "middle",
      maxWidth,
      role: "caption",
    })
  );
  ctx.restore();
}

/**
 * A calm band in the colour of the place along the lower edge, for close-ups in which the machine lies behind the
 * captions. Draw it in every frame of the film, before the caption, so it does not come and go.
 */
export function drawCaptionBand(st, preset, { opacity = 0.94, height } = {}) {
  if (!st.showCaptions) return;
  const top = st.H - (height ?? (st.isPortrait ? 400 : 230)), soft = 64;
  const g = st.ctx.createLinearGradient(0, top, 0, top + soft);
  g.addColorStop(0, withAlpha(preset.fogColor, 0));
  g.addColorStop(1, withAlpha(preset.fogColor, opacity));
  st.ctx.save();
  st.ctx.fillStyle = g;
  st.ctx.fillRect(0, top, st.W, st.H - top);
  st.ctx.restore();
}

/**
 * A name beside its part: the name, the original term or an addition under it, and a line that ends in a dot on `point`,
 * a Vector3 in the scene. Set the camera first. x, y is where the name begins and stands (`align: "left"`, the line
 * leaves on its left), where it ends (`"right"`), or its middle (`"center"`, the line leaves below or above it).
 * With `alpha` it fades in while the line grows.
 */
export function drawPartName(st, world, point, { name, term = "", x, y, align = "left", size = 40, termSize = st.isPortrait ? 42 : 36, color, alpha = 1 }) {
  if (alpha <= 0.01) return;
  const { ctx } = st, { preset } = world, part = world.projectWorldToStage(st, point);
  const ink = preset.inkPrimary, halo = withAlpha(preset.fogColor, 0.9), foot = term ? termSize * 1.3 : 0;
  const from =
    align === "center"
      ? [x, part.y > y ? y + foot + termSize * 0.5 : y - size * 1.05]
      : [x + (align === "left" ? -20 : 20), y - size * 0.34];
  if (part.visible) {
    const to = [lerp(from[0], part.x, alpha), lerp(from[1], part.y, alpha)];
    ctx.save();
    ctx.globalAlpha *= alpha;
    ctx.lineCap = "round";
    for (const [width, style] of [[8, halo], [3.5, ink]]) {
      ctx.strokeStyle = style;
      ctx.lineWidth = width;
      ctx.beginPath();
      ctx.moveTo(...from);
      ctx.lineTo(...to);
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(part.x, part.y, 9, 0, TAU);
    ctx.fillStyle = ink;
    ctx.fill();
    ctx.strokeStyle = preset.fogColor;
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.restore();
  }
  const text = { align, alpha, strokeColor: halo, strokeWidth: 9 };
  st.drawText(name, x, y, { ...text, size, weight: 800, color: color || ink });
  if (term) st.drawText(term, x, y + foot, { ...text, size: termSize, weight: 600, color: preset.inkSecondary });
}

/**
 * Tears a flat page (`drawCoverFn(ctx, w, h)`) down the middle, with a fibrous edge and a shadow, so the world that is
 * already drawn on `ctx` shows through. tearProgress 0 is the whole page, 1 is gone.
 */
export function drawPaperTearOverlay(ctx, w, h, tearProgress, drawCoverFn, seed = 77) {
  const p = clamp(tearProgress, 0, 1);
  if (p >= 0.999) return;

  // Render the cover slide to an offscreen canvas once per call
  const off = document.createElement("canvas");
  off.width = w;
  off.height = h;
  const octx = off.getContext("2d");
  drawCoverFn(octx, w, h);

  if (p <= 0.001) {
    ctx.drawImage(off, 0, 0);
    return;
  }

  const ease = Easing.easeInOutCubic(p);
  const segs = 44;
  const seamPts = [];
  for (let i = 0; i <= segs; i++) {
    const v = i / segs;
    const jag = noise2D(v * 9.5, seed * 0.13, seed) * (w * 0.038) + noise2D(v * 28.0, 3.1, seed + 5) * (w * 0.012);
    seamPts.push({ x: w * 0.5 + jag, y: v * h });
  }

  const spread = ease * w * 0.78;
  const tilt = ease * 0.16;

  for (const side of [-1, 1]) {
    ctx.save();
    const pivotX = side < 0 ? 0 : w;
    const pivotY = h * 0.85;
    ctx.translate(pivotX + side * spread, pivotY + ease * h * 0.08);
    ctx.rotate(side * tilt);
    ctx.translate(-pivotX, -pivotY);

    // Cast shadow onto the 3D world underneath
    ctx.save();
    ctx.beginPath();
    if (side < 0) {
      ctx.moveTo(-80, -80);
      seamPts.forEach((pt) => ctx.lineTo(pt.x + 18, pt.y + 24));
      ctx.lineTo(-80, h + 80);
    } else {
      ctx.moveTo(w + 80, -80);
      seamPts.forEach((pt) => ctx.lineTo(pt.x - 18, pt.y + 24));
      ctx.lineTo(w + 80, h + 80);
    }
    ctx.closePath();
    ctx.fillStyle = `rgba(10, 14, 24, ${(0.42 * (1 - p * 0.35)).toFixed(3)})`;
    ctx.filter = "blur(18px)";
    ctx.fill();
    ctx.restore();

    // White fibrous torn paper core (extends 11px beyond printed slide edge!)
    ctx.beginPath();
    if (side < 0) {
      ctx.moveTo(0, 0);
      seamPts.forEach((pt, idx) => ctx.lineTo(pt.x + 10 + (idx % 2) * 3, pt.y));
      ctx.lineTo(0, h);
    } else {
      ctx.moveTo(w, 0);
      seamPts.forEach((pt, idx) => ctx.lineTo(pt.x - 10 - (idx % 2) * 3, pt.y));
      ctx.lineTo(w, h);
    }
    ctx.closePath();
    ctx.fillStyle = "#F3EFE6";
    ctx.fill();

    // Clip and draw half of the printed slide
    ctx.save();
    ctx.beginPath();
    if (side < 0) {
      ctx.moveTo(0, 0);
      seamPts.forEach((pt) => ctx.lineTo(pt.x, pt.y));
      ctx.lineTo(0, h);
    } else {
      ctx.moveTo(w, 0);
      seamPts.forEach((pt) => ctx.lineTo(pt.x, pt.y));
      ctx.lineTo(w, h);
    }
    ctx.closePath();
    ctx.clip();
    ctx.drawImage(off, 0, 0);

    // Subtle curled-paper highlight gradient near the tear seam
    const curlGrad = ctx.createLinearGradient(w * 0.5 - side * 90, 0, w * 0.5, 0);
    curlGrad.addColorStop(0, "rgba(0,0,0,0)");
    curlGrad.addColorStop(0.75, "rgba(0,0,0,0.06)");
    curlGrad.addColorStop(1, "rgba(255,255,255,0.55)");
    ctx.fillStyle = curlGrad;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();

    ctx.restore();
  }
}
