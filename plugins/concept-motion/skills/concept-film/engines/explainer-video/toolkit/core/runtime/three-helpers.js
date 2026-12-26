/**
 * concept-film, explainer-video engine · core/runtime/three-helpers.js
 * A three.js layer behind the stage canvas (studio reflections, three lights, resize with the aspect), and a laptop
 * and a phone whose screens are live canvases.
 */

import * as THREE from "/node_modules/three/build/three.module.js";

export { THREE };

/**
 * Studio reflections for metal and glass, painted in a canvas instead of loaded from a file.
 */
function buildProceduralStudioEnv(renderer) {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 256;
  const g = c.getContext("2d");

  const sky = g.createLinearGradient(0, 0, 0, 256);
  sky.addColorStop(0, "#1E293B");
  sky.addColorStop(0.38, "#0F172A");
  sky.addColorStop(0.5, "#334155");
  sky.addColorStop(0.54, "#090D16");
  sky.addColorStop(1, "#020617");
  g.fillStyle = sky;
  g.fillRect(0, 0, 512, 256);

  // Studio softbox highlights
  const boxes = [
    { x: 90, y: 36, w: 120, h: 42, col: "rgba(255,255,255,0.92)" },
    { x: 310, y: 28, w: 140, h: 48, col: "rgba(186,230,253,0.88)" },
    { x: 210, y: 95, w: 90, h: 26, col: "rgba(253,224,71,0.55)" },
  ];
  for (const b of boxes) {
    g.fillStyle = b.col;
    g.fillRect(b.x, b.y, b.w, b.h);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  try {
    const pmrem = new THREE.PMREMGenerator(renderer);
    const rt = pmrem.fromEquirectangular(tex);
    pmrem.dispose();
    tex.dispose();
    return rt.texture;
  } catch {
    return tex;
  }
}

/**
 * Creates a deterministic Three.js WebGL stage synchronized with `ExplainerStage` (16:9 & 9:16).
 */
export function createThreeStage(stage, opts = {}) {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: opts.alpha ?? true,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(1);
  renderer.setSize(stage.W, stage.H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = opts.exposure ?? 1.18;
  if (opts.shadows) {
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  }

  renderer.domElement.style.width = "100%";
  renderer.domElement.style.height = "100%";
  renderer.domElement.style.display = "block";
  stage.glContainer.innerHTML = "";
  stage.glContainer.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  if (opts.background) {
    scene.background = new THREE.Color(opts.background);
  }
  if (opts.fog) {
    scene.fog = new THREE.FogExp2(opts.fog.color || 0x060913, opts.fog.density || 0.032);
  }
  scene.environment = buildProceduralStudioEnv(renderer);

  const camera = opts.orthographic
    ? new THREE.OrthographicCamera(-10, 10, 10 * (stage.H / stage.W), -10 * (stage.H / stage.W), 0.1, 200)
    : new THREE.PerspectiveCamera(opts.fov || 40, stage.W / stage.H, 0.1, 300);

  camera.position.set(...(opts.cameraPos || [0, 3.2, 9.5]));
  camera.lookAt(...(opts.lookAt || [0, 0, 0]));

  // Studio 3-point lighting
  const hemi = new THREE.HemisphereLight(opts.skyLight || 0xe0f2fe, opts.groundLight || 0x0f172a, opts.hemiIntensity ?? 0.9);
  scene.add(hemi);

  const key = new THREE.DirectionalLight(opts.keyColor || 0xffffff, opts.keyIntensity ?? 2.2);
  key.position.set(...(opts.keyPos || [6, 10, 8]));
  if (opts.shadows) {
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
  }
  scene.add(key);

  const rim = new THREE.PointLight(opts.rimColor || 0x38bdf8, opts.rimIntensity ?? 2.6, 35);
  rim.position.set(...(opts.rimPos || [-7, 4, -5]));
  scene.add(rim);

  const fill = new THREE.PointLight(opts.fillColor || 0xa855f7, opts.fillIntensity ?? 1.4, 30);
  fill.position.set(...(opts.fillPos || [7, -3, 4]));
  scene.add(fill);

  const prevResize = stage._onResizeHook;
  stage.onResize((w, h, p) => {
    if (prevResize) prevResize(w, h, p);
    renderer.setSize(w, h, false);
    if (camera.isPerspectiveCamera) {
      camera.aspect = w / h;
    } else {
      const span = opts.orthoSpan || 10;
      camera.left = -span;
      camera.right = span;
      camera.top = span * (h / w);
      camera.bottom = -span * (h / w);
    }
    camera.updateProjectionMatrix();
  });

  return {
    THREE,
    renderer,
    scene,
    camera,
    lights: { hemi, key, rim, fill },
    render() {
      renderer.render(scene, camera);
    },
    project(vec3) {
      const v = vec3.clone().project(camera);
      return {
        x: (v.x * 0.5 + 0.5) * stage.W,
        y: (-v.y * 0.5 + 0.5) * stage.H,
        visible: v.z >= -1 && v.z <= 1,
      };
    },
  };
}

/**
 * A metal laptop. `updateScreen((ctx, w, h) => ...)` draws its screen.
 */
export function build3DLaptop(opts = {}) {
  const group = new THREE.Group();
  const screenCanvas = document.createElement("canvas");
  screenCanvas.width = opts.screenW || 1024;
  screenCanvas.height = opts.screenH || 640;
  const screenCtx = screenCanvas.getContext("2d");
  const screenTex = new THREE.CanvasTexture(screenCanvas);
  screenTex.colorSpace = THREE.SRGBColorSpace;

  const metalMat = new THREE.MeshStandardMaterial({
    color: opts.bodyColor || 0x94a3b8,
    metalness: 0.86,
    roughness: 0.22,
  });
  const darkDeckMat = new THREE.MeshStandardMaterial({
    color: 0x0f172a,
    metalness: 0.35,
    roughness: 0.65,
  });
  const bezelMat = new THREE.MeshStandardMaterial({
    color: 0x05070c,
    metalness: 0.2,
    roughness: 0.18,
  });
  const displayMat = new THREE.MeshBasicMaterial({ map: screenTex });

  // Base chassis
  const baseW = 4.6;
  const baseD = 3.1;
  const baseH = 0.13;
  const base = new THREE.Mesh(new THREE.BoxGeometry(baseW, baseH, baseD), metalMat);
  group.add(base);

  // Keyboard well
  const keys = new THREE.Mesh(new THREE.BoxGeometry(baseW * 0.84, 0.02, baseD * 0.52), darkDeckMat);
  keys.position.set(0, baseH * 0.5 + 0.005, -0.22);
  group.add(keys);

  // Trackpad
  const pad = new THREE.Mesh(
    new THREE.BoxGeometry(1.35, 0.015, 0.82),
    new THREE.MeshStandardMaterial({ color: 0x64748b, metalness: 0.7, roughness: 0.3 })
  );
  pad.position.set(0, baseH * 0.5 + 0.004, 0.92);
  group.add(pad);

  // Hinged Lid Pivot at rear edge
  const lidPivot = new THREE.Group();
  lidPivot.position.set(0, baseH * 0.5, -baseD * 0.5 + 0.06);
  group.add(lidPivot);

  const lidH = 2.95;
  const lidThick = 0.08;
  const lidShell = new THREE.Mesh(new THREE.BoxGeometry(baseW, lidH, lidThick), metalMat);
  lidShell.position.set(0, lidH * 0.5, 0);
  lidPivot.add(lidShell);

  const bezel = new THREE.Mesh(new THREE.PlaneGeometry(baseW - 0.12, lidH - 0.12), bezelMat);
  bezel.position.set(0, lidH * 0.5, lidThick * 0.5 + 0.002);
  lidPivot.add(bezel);

  const screenMesh = new THREE.Mesh(new THREE.PlaneGeometry(baseW - 0.28, lidH - 0.32), displayMat);
  screenMesh.position.set(0, lidH * 0.5 - 0.02, lidThick * 0.5 + 0.006);
  lidPivot.add(screenMesh);

  lidPivot.rotation.x = opts.openAngle ?? -0.18; // slightly reclined open laptop

  return {
    group,
    lidPivot,
    screenCanvas,
    screenCtx,
    updateScreen(drawFn) {
      drawFn(screenCtx, screenCanvas.width, screenCanvas.height);
      screenTex.needsUpdate = true;
    },
  };
}

/**
 * A phone. `updateScreen((ctx, w, h) => ...)` draws its screen.
 */
export function build3DPhone(opts = {}) {
  const group = new THREE.Group();
  const screenCanvas = document.createElement("canvas");
  screenCanvas.width = opts.screenW || 540;
  screenCanvas.height = opts.screenH || 1120;
  const screenCtx = screenCanvas.getContext("2d");
  const screenTex = new THREE.CanvasTexture(screenCanvas);
  screenTex.colorSpace = THREE.SRGBColorSpace;

  const frameMat = new THREE.MeshStandardMaterial({
    color: opts.bodyColor || 0xcbd5e1,
    metalness: 0.9,
    roughness: 0.18,
  });
  const backMat = new THREE.MeshStandardMaterial({
    color: opts.backColor || 0x1e293b,
    metalness: 0.5,
    roughness: 0.35,
  });

  const pw = 2.15;
  const ph = 4.45;
  const pd = 0.22;

  const body = new THREE.Mesh(new THREE.BoxGeometry(pw, ph, pd), frameMat);
  group.add(body);

  const bezel = new THREE.Mesh(
    new THREE.PlaneGeometry(pw - 0.08, ph - 0.08),
    new THREE.MeshBasicMaterial({ color: 0x04060a })
  );
  bezel.position.z = pd * 0.5 + 0.002;
  group.add(bezel);

  const display = new THREE.Mesh(
    new THREE.PlaneGeometry(pw - 0.18, ph - 0.2),
    new THREE.MeshBasicMaterial({ map: screenTex })
  );
  display.position.z = pd * 0.5 + 0.006;
  group.add(display);

  // Back camera module
  const camBump = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.82, 0.06), backMat);
  camBump.position.set(-0.48, 1.55, -pd * 0.5 - 0.02);
  group.add(camBump);

  return {
    group,
    screenCanvas,
    screenCtx,
    updateScreen(drawFn) {
      drawFn(screenCtx, screenCanvas.width, screenCanvas.height);
      screenTex.needsUpdate = true;
    },
  };
}
