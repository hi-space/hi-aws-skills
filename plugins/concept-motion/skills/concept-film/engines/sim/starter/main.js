// An empty stage: ground, light, camera, words and one grey block that marks where
// the subject goes. Everything visible here is a placeholder to be replaced.
import * as THREE from 'three';
import {runSim} from '../kit/runtime.js';
import {lerp, prog, smooth, through} from '../kit/util.js';
import TL from './timeline.json';

const DEFAULTS = {duration: TL.duration, fps: TL.fps, watermark: '', hud: {enabled: false, title: 'Film', subtitle: ''}, director: {enabled: false}};
const {open} = TL;

// every colour of the film; take them from the subject
const P = {air: '#dfe2e4', ground: '#cfd3d6', block: '#8b9298'};

// [second, [camera x, y, z, target x, y, z, field of view]]
const camera = through([
  [0, [5.2, 2.6, 6.4, 0, 0.5, 0, 34]],
  [TL.duration, [4.2, 2.2, 6.8, 0, 0.5, 0, 34]],
]);

runSim(DEFAULTS, async ({cfg, canvas}) => {
  const app = document.getElementById('app');
  app.insertAdjacentHTML('beforeend', '<div class="words"><h2>Heading</h2><p>What happens, and why.</p></div>');
  const words = app.querySelector('.words');

  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(P.air);
  scene.fog = new THREE.Fog(P.air, 14, 40);
  const cam = new THREE.PerspectiveCamera(34, 16 / 9, 0.1, 100);

  const mesh = (geometry, color) => {
    const m = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({color, roughness: 0.8}));
    m.castShadow = m.receiveShadow = true;
    scene.add(m);
    return m;
  };
  mesh(new THREE.PlaneGeometry(120, 120).rotateX(-Math.PI / 2), P.ground);
  const block = mesh(new THREE.BoxGeometry(1, 1, 1), P.block);
  scene.add(new THREE.HemisphereLight('#ffffff', P.ground, 1.6));
  const sun = new THREE.DirectionalLight('#ffffff', 2);
  sun.position.set(4, 7, 5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  scene.add(sun);

  // simulate here, once, into arrays; render(t) only reads them
  return {
    render(t) {
      const c = cfg.look ?? camera(t); // `look` in a --config file tries a camera position without a new build
      cam.position.set(c[0], c[1], c[2]);
      cam.lookAt(c[3], c[4], c[5]);
      cam.fov = c[6];
      cam.updateProjectionMatrix();
      block.position.set(lerp(-1.2, 1.2, prog(t, open.move, open.arrive)), 0.5, 0);
      words.style.opacity = String(smooth((t - open.cap) / 0.6));
      renderer.render(scene, cam);
      return {};
    },
    resize() {
      renderer.setPixelRatio(devicePixelRatio);
      renderer.setSize(innerWidth, innerHeight, false);
      cam.aspect = innerWidth / innerHeight;
    },
  };
});
