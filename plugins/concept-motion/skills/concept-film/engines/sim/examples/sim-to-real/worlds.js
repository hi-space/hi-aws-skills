// The two worlds: a blueprint-lit virtual one (instanced, up to N robots) and a
// warm physical one (PBR, shadows).
import * as THREE from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {hash, rng} from '../kit/util.js';
import {makeParts, NP, SLAB} from './robot.js';

export const P = {
  night: '#0a1122', cell: '#13264a', cyan: '#6fd3ff', gold: '#ffc44d', cube: '#ff6f52',
  wall: '#cdb597', floor: '#8d5f40', wood: '#a8703f', shell: '#f3ede2', dark: '#2f3136', board: '#8a5a36', leaf: '#4f7a4a', card: '#c08f5d',
  white: '#ffffff', lights: ['#ffb27a', '#8fb7ff', '#ff9fb8', '#a8ffd8', '#fff0a8'], things: ['#6ee7a8', '#b48cff', '#ffe27a', '#ff8fc0', '#7ab8ff'],
};
const col = (h) => new THREE.Color(h);
/** The output tone curve crushes near-blacks; this lands on P.night on screen. */
const NIGHT = new THREE.Color(0.0219, 0.0245, 0.0349);

export function virtualWorld(N) {
  const scene = new THREE.Scene();
  scene.background = NIGHT;
  const parts = makeParts();
  // per robot: iA = [gold, light angle, light strength, fill], iC = light tint, iO = object color
  const iA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
  const iC = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);
  const iO = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);
  const U = {uScan: {value: 9}, uScanOn: {value: 0}, uFog: {value: 0.012}, uNight: {value: NIGHT}, uCyan: {value: col(P.cyan)}, uGold: {value: col(P.gold)}, uCell: {value: col(P.cell)}};
  const head = `attribute mat4 iM; attribute vec4 iA; attribute vec3 iC; attribute vec3 iO;
    varying vec3 vW; varying vec3 vV; varying vec4 vA; varying vec3 vC; varying vec3 vO;`;
  const solids = [];
  const geos = [];
  parts.forEach((p, i) => {
    const iM = new THREE.InstancedBufferAttribute(new Float32Array(N * 16), 16);
    iM.setUsage(THREE.DynamicDrawUsage);
    const inst = (src) => {
      const g = new THREE.InstancedBufferGeometry();
      if (src.index) g.setIndex(src.index);
      g.setAttribute('position', src.attributes.position);
      if (src.attributes.normal) g.setAttribute('normal', src.attributes.normal);
      g.setAttribute('iM', iM);
      g.setAttribute('iA', iA);
      g.setAttribute('iC', iC);
      g.setAttribute('iO', iO);
      geos.push(g);
      return g;
    };
    const kind = i === 0 ? 0 : i >= 12 ? 2 : p.name === 'ring' ? 3 : 1;
    const solid = new THREE.Mesh(inst(p.solid), new THREE.ShaderMaterial({
      uniforms: U, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 2, side: THREE.DoubleSide,
      vertexShader: `${head} varying vec3 vN;
        void main(){ vec4 w = iM * vec4(position,1.); vW=w.xyz; vN=normalize(mat3(iM)*normal); vA=iA; vC=iC; vO=iO; vV=cameraPosition-w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `uniform float uScan,uScanOn,uFog; uniform vec3 uNight,uCyan,uGold,uCell; varying vec3 vW,vV,vN,vC,vO; varying vec4 vA;
        void main(){ vec3 V=normalize(vV); vec3 N=normalize(vN); if(dot(N,V)<0.) N=-N;
          vec3 L=normalize(vec3(sin(vA.y)*.8,.9,cos(vA.y)*.8+.35));
          float d=max(dot(N,L),0.); float rim=pow(1.-max(dot(N,V),0.),2.6);
          float lit=vA.z*(.16+.95*d);
          vec3 base = ${kind === 0 ? 'mix(mix(uCell*vC,vC*vC*.13,.5), uCell*vC*1.05, smoothstep(.22,.8,vA.w))' : kind === 2 ? 'vO' : kind === 3 ? 'mix(uCyan*.6,uGold*2.4,vA.x)' : 'mix(uCell*1.9, uGold*.62, vA.x*vA.w)'};
          vec3 c = base*${kind === 3 ? '1.' : 'mix(vec3(1.),vC,.7)*lit'};
          c += ${kind === 0 ? 'vec3(0.)' : kind === 2 ? 'vO*rim*.5' : 'mix(uCyan,uGold,vA.x)*rim*.42'};
          float f = 1.-smoothstep(uScan-.02,uScan+.02,vW.y);
          c = mix(uNight*1.1, c, mix(1.,f,uScanOn));
          c += uCyan*uScanOn*exp(-abs(vW.y-uScan)*22.)*1.3;
          float D=length(vV); c = mix(uNight, c, exp(-D*uFog));
          gl_FragColor=vec4(c,1.); }`,
    }));
    const lines = new THREE.LineSegments(inst(new THREE.EdgesGeometry(p.name === 'objBall' ? new THREE.IcosahedronGeometry(0.525, 1) : p.solid, 28)), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false,
      vertexShader: `${head} void main(){ vec4 w=iM*vec4(position,1.); vW=w.xyz; vA=iA; vC=iC; vO=iO; vV=cameraPosition-w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `uniform float uFog; uniform vec3 uCyan,uGold; varying vec3 vV,vO; varying vec4 vA;
        void main(){ float D=length(vV); vec3 c=${kind === 2 ? 'vO*1.5+.12' : 'mix(uCyan,uGold*1.15,vA.x)'}; float near=1.-smoothstep(9.,34.,D)*.72;
          gl_FragColor=vec4(c, ${kind === 0 ? '.5' : '.85'}*near*exp(-D*uFog)); }`,
    }));
    solid.frustumCulled = lines.frustumCulled = false;
    lines.renderOrder = 2;
    scene.add(solid, lines);
    solids.push(iM);
  });

  const grid = new THREE.Mesh(new THREE.PlaneGeometry(240, 240).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: U, transparent: true, depthWrite: false,
    vertexShader: `varying vec3 vW; varying float vD; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vD=length(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec3 vW; varying float vD; uniform vec3 uCyan;
      float g(vec2 p,float s){ vec2 q=p/s; vec2 w=fwidth(q); vec2 a=abs(fract(q-.5)-.5)/w; return (1.-min(min(a.x,a.y),1.))*(1.-smoothstep(.2,.6,max(w.x,w.y))); }
      void main(){ float a=g(vW.xz,.5)*.1+g(vW.xz,2.5)*.24; gl_FragColor=vec4(uCyan, a*exp(-vD*.055)); }`,
  }));
  grid.position.y = -0.55;
  scene.add(grid);
  return {scene, U, iA, iC, iO, mats: solids, setCount: (n) => geos.forEach((g) => (g.instanceCount = n))};
}

const woodTexture = (base, seed, rep) => {
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 512;
  const g = c.getContext('2d');
  const r = rng(seed);
  g.fillStyle = base;
  g.fillRect(0, 0, 1024, 512);
  const rows = 4;
  for (let p = 0; p < rows; p++) {
    const y0 = (p * 512) / rows;
    g.save();
    g.beginPath();
    g.rect(0, y0, 1024, 512 / rows);
    g.clip();
    g.fillStyle = `rgba(${r() < 0.5 ? '40,18,6' : '255,220,170'},${0.05 + r() * 0.09})`;
    g.fillRect(0, y0, 1024, 512 / rows);
    for (let i = 0; i < 46; i++) {
      const y = y0 + r() * 128;
      const a = r() * 7;
      const ph = r() * 7;
      g.strokeStyle = `rgba(60,28,10,${0.04 + r() * 0.13})`;
      g.lineWidth = 0.6 + r() * 2;
      g.beginPath();
      for (let x = 0; x <= 1024; x += 32) g.lineTo(x, y + Math.sin((x / 1024) * Math.PI * 2 + ph) * a);
      g.stroke();
    }
    g.fillStyle = 'rgba(40,18,6,.4)';
    g.fillRect(0, y0, 1024, 2);
    g.restore();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(...rep);
  t.anisotropy = 8;
  return t;
};

const windowTexture = () => {
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#4a4038';
  g.fillRect(0, 0, 512, 512);
  g.filter = 'blur(7px)';
  g.fillStyle = '#fff';
  for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) g.fillRect(66 + i * 130, 70 + j * 190, 114, 174);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
};

export function realWorld(renderer, nObjects) {
  const scene = new THREE.Scene();
  scene.background = col(P.wall);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.42;
  const M = (color, roughness = 0.6, extra = {}) => new THREE.MeshStandardMaterial({color: col(color), roughness, ...extra});
  const mats = {
    slab: M('#ffffff', 0.55, {map: woodTexture(P.wood, 5, [0.32, 0.4])}),
    bin: M(P.card, 0.8), dark: M(P.dark, 0.5, {metalness: 0.3}), shell: M(P.shell, 0.42),
    ring: M('#3a3226', 0.4, {emissive: col(P.gold), emissiveIntensity: 0}), grip: M('#55585e', 0.6),
  };
  const add = (g, m, x = 0, y = 0, z = 0) => {
    const o = new THREE.Mesh(g, m);
    o.position.set(x, y, z);
    o.castShadow = o.receiveShadow = true;
    scene.add(o);
    return o;
  };
  const parts = makeParts();
  const robot = parts.slice(0, 12).map((p) => {
    const m = add(p.fine, mats[p.mat]);
    m.matrixAutoUpdate = false;
    return m;
  });
  const objs = Array.from({length: nObjects}, () => {
    const mat = M(P.cube, 0.55);
    return [12, 13, 14].map((i) => {
      const m = add(parts[i].fine, mat);
      m.matrixAutoUpdate = false;
      return m;
    });
  });

  // room: bench legs, floor, wall, shelf
  const FY = -1.75;
  const leg = M(P.board, 0.7);
  for (const x of [-1, 1]) for (const z of [-1, 1]) add(new RoundedBoxGeometry(0.16, -FY - SLAB.h, 0.16, 3, 0.02), leg, x * 1.38, (FY - SLAB.h) / 2, SLAB.z + z * 1.08);
  add(new THREE.BoxGeometry(2.7, 0.2, 0.06), leg, 0, -0.23, SLAB.z + 1.1);
  add(new THREE.PlaneGeometry(40, 24).rotateX(-Math.PI / 2), M('#ffffff', 0.75, {map: woodTexture(P.floor, 9, [5, 6])}), 0, FY, 4);
  const wall = M(P.wall, 0.95);
  add(new THREE.PlaneGeometry(40, 16), wall, 0, 4, -2.7);
  add(new THREE.BoxGeometry(40, 0.28, 0.06), M(P.shell, 0.7), 0, FY + 0.14, -2.67);
  const shelf = (x, y, w) => add(new RoundedBoxGeometry(w, 0.07, 0.5, 2, 0.015), leg, x, y, -2.42);
  shelf(3.5, -0.25, 2.6);
  shelf(3.5, 0.72, 2.6);
  const r = rng(12);
  const boxes = [[2.6, -0.25, 0.5, 0.42], [3.18, -0.25, 0.42, 0.62], [3.9, -0.25, 0.7, 0.36], [2.75, 0.72, 0.66, 0.36], [4.15, 0.72, 0.46, 0.42]];
  boxes.forEach(([x, y, w, h]) => {
    const b = add(new RoundedBoxGeometry(w, h, 0.38, 2, 0.012), M(P.card, 0.85), x, y + 0.035 + h / 2, -2.4);
    b.rotation.y = (r() - 0.5) * 0.12;
    add(new THREE.BoxGeometry(0.07, h + 0.004, 0.384), M(P.shell, 0.6), x, y + 0.035 + h / 2, -2.4).rotation.y = b.rotation.y;
  });
  const pot = [3.52, 0.755, -2.4];
  add(new THREE.CylinderGeometry(0.15, 0.11, 0.24, 28), M(P.shell, 0.6), pot[0], pot[1] + 0.12, pot[2]);
  const leafG = new THREE.SphereGeometry(1, 14, 10).scale(0.055, 0.21, 0.018).translate(0, 0.2, 0);
  for (let i = 0; i < 15; i++) {
    const l = add(leafG, M(P.leaf, 0.7), pot[0], pot[1] + 0.22, pot[2]);
    l.rotation.set(0, (i / 15) * 6.28 * 2.6, 0.2 + 0.75 * hash(i + 3), 'YXZ');
  }

  const sun = new THREE.DirectionalLight('#ffeed8', 1.9);
  sun.position.set(-3.4, 5.2, 4.6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, {left: -4, right: 4.5, top: 4, bottom: -4, near: 1, far: 16});
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  sun.shadow.radius = 5;
  scene.add(sun);
  const spot = new THREE.SpotLight('#ffdfb4', 120, 0, 0.36, 0.2, 2);
  spot.position.set(-5.2, 3.6, 5.6);
  spot.target.position.set(-1.0, 1.5, -2.7);
  spot.map = windowTexture();
  spot.castShadow = true;
  spot.shadow.mapSize.set(2048, 2048);
  spot.shadow.bias = -0.0006;
  scene.add(spot, spot.target);
  return {scene, robot, objs, mats};
}
export {NP};
