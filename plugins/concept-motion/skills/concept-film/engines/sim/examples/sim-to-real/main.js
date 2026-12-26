// A robot learns in a virtual world and goes to work in the real one.
// Same robot, same camera, two worlds; a seam between them tells the story.
import * as THREE from 'three';
import {EffectComposer} from 'three/examples/jsm/postprocessing/EffectComposer.js';
import {OutputPass} from 'three/examples/jsm/postprocessing/OutputPass.js';
import {ShaderPass} from 'three/examples/jsm/postprocessing/ShaderPass.js';
import {UnrealBloomPass} from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import {runSim} from '../kit/runtime.js';
import {clamp01, easeInOutCubic, easeOutBack, easeOutExpo, hash, keyed, lerp, prog, rng, smooth} from '../kit/util.js';
import {attempt, CUBE, DROP, NP, pose} from './robot.js';
import TL from './timeline.json';
import {P, realWorld, virtualWorld} from './worlds.js';

const DEFAULTS = {duration: TL.duration, fps: TL.fps, watermark: '', hud: {enabled: false, title: '로봇의 Sim-to-Real 학습 과정', subtitle: ''}, director: {enabled: false}};
const {intro, build, fail, crowd, vary, move, work, end} = TL;
const SIDE = 21;
const N = SIDE * SIDE;
const PITCH = [3.7, 3.3];
const SLANT = 0.1;
const easeIn = (x) => clamp01(x) ** 2.4;

// ---------------------------------------------------------------- the hero
const std = {x: CUBE.x, z: CUBE.z, s: CUBE.s, shape: 0};
const tries = fail.tries.map((t0, i) => ({
  t0, dur: fail.durs[i], win: i === fail.tries.length - 1,
  mode: i === fail.tries.length - 1 ? 'ok' : i % 2 ? 'slip' : 'miss',
  o: {...std, dx: i % 2 || i === 6 ? 0 : [0.36, 0, -0.3, 0, 0.27][i], dz: i % 2 || i === 6 ? 0 : [-0.1, 0, 0.1, 0, 0.12][i]},
}));
const jobs = [
  {x: -0.45, z: 1.25, s: 0.22, h: 0.3, shape: 1, bx: -0.16, bz: 0.1},
  {x: -1.26, z: 0.24, s: 0.25, shape: 2, bx: 0.14, bz: 0.1},
  {x: -1.28, z: 1.42, s: 0.22, shape: 0, bx: 0.02, bz: -0.15},
].map((o, i) => ({t0: work.picks[i], dur: work.dur, mode: 'ok', o}));
// the next job waits on the real table and closes the film across the seam
const last = {...std, by: 0.2};
const REST = attempt(0, 'ok', std);

const heroAt = (t) => {
  const run = (a) => ({st: attempt(clamp01((t - a.t0) / a.dur), a.mode, a.o), o: a.o, a, u: (t - a.t0) / a.dur});
  if (t < build.scan) return run({t0: intro.pick, dur: intro.pickDur, mode: 'ok', o: std});
  if (t < fail.tries[0]) {
    const st = {...REST, ob: {...REST.ob}};
    const f = t - build.cubeDrop;
    const T = build.cubeLand - build.cubeDrop;
    const b = f - T;
    st.ob.k = smooth(f / 0.12);
    st.ob.y = std.s / 2 + (f < T ? 2.0 * (1 - clamp01(f / T) ** 2) : 0.42 * Math.abs(Math.sin((b / 0.34) * Math.PI)) * Math.exp(-b * 4.2) * (b < 1.36 ? 1 : 0));
    return {st, o: std};
  }
  if (t < crowd.spawn + 0.5) {
    const a = tries.findLast((q) => t >= q.t0);
    return run(a);
  }
  if (t >= end.pick) return run({t0: end.pick, dur: end.pickDur, mode: 'ok', o: last});
  if (t >= work.picks[0]) return run(jobs.findLast((q) => t >= q.t0));
  return {st: REST, o: std, idle: true};
};

// ---------------------------------------------------------------- the crowd, simulated once
const skill = (t) => keyed([[crowd.spawn, 0.05], [crowd.learn, 0.14], [crowd.learned, 0.93], [vary.change - 0.3, 0.95], [vary.change + 0.4, 0.42], [vary.relearn, 0.55], [vary.relearned, 0.98]], t);
const PER = 1.55;
const T_END = move.gather + 0.4;
const robots = (() => {
  const r = rng(77);
  const list = [];
  for (let j = 0; j < SIDE; j++) {
    for (let i = 0; i < SIDE; i++) {
      const gx = i - (SIDE - 1) / 2;
      const gz = j - (SIDE - 1) / 2;
      const d = Math.hypot(gx * PITCH[0], gz * PITCH[1]);
      list.push({gx, gz, x: gx * PITCH[0], z: gz * PITCH[1], d, off: r() * PER, seed: r() * 1e4});
    }
  }
  list.sort((a, b) => a.d - b.d);
  const far = list[N - 1].d;
  const light = [P.white, ...P.lights].map((c) => new THREE.Color(c));
  const things = [P.cube, ...P.things].map((c) => new THREE.Color(c));
  for (const [n, b] of list.entries()) {
    b.born = crowd.spawn + (b.d / far) * (crowd.spawnEnd - crowd.spawn) * 0.85 + hash(n) * 0.12;
    b.start = b.born + 0.3 - (n ? b.off : 0);
    b.leave = move.gather + 0.1 + (1 - b.d / far) * 1.5 + hash(n + 9) * 0.2;
    b.runs = [];
    for (let k = 0; b.start + k * PER < T_END; k++) {
      const t0 = b.start + k * PER;
      const h = (q) => hash(b.seed + k * 13.7 + q * 3.1);
      const ok = n === 0 ? k < 1 || h(1) < skill(t0) : h(1) < skill(t0);
      const v = t0 > vary.change - PER * 0.6 ? 1 : 0;
      const o = v
        ? {x: -0.6 - h(2) * 0.62, z: 0.42 + h(3) * 0.75, s: 0.2 + h(4) * 0.2, shape: Math.floor(h(5) * 3)}
        : {...std, x: CUBE.x + (h(2) - 0.5) * 0.16, z: CUBE.z + (h(3) - 0.5) * 0.16};
      const mode = ok ? 'ok' : h(6) < 0.6 ? 'miss' : 'slip';
      if (mode === 'miss') {
        const a = h(7) * 6.28;
        o.dx = Math.cos(a) * (o.s * 0.5 + 0.2);
        o.dz = Math.sin(a) * 0.16;
      }
      b.runs.push({t0, mode, ok, o, v, light: light[Math.floor(h(8) * light.length)], ang: v ? (h(9) - 0.5) * 3.4 : 0, pow: v ? 0.55 + h(10) * 1.35 : 1, col: v ? things[Math.floor(h(11) * things.length)] : things[0]});
    }
  }
  return list;
})();
const WHITE = new THREE.Color(P.white);
const CUBE_COLOR = new THREE.Color(P.cube);
/** When an attempt's outcome is known. */
const verdict = (run) => run.t0 + PER * (run.mode === 'miss' ? 0.5 : run.mode === 'slip' ? 0.66 : DROP + 0.02);
const rateAt = (t) => {
  let ok = 0;
  let n = 0;
  for (const b of robots) {
    let last = null;
    for (const run of b.runs) if (verdict(run) <= t) last = run;
    if (last) {
      n++;
      if (last.ok) ok++;
    }
  }
  return n ? ok / n : 0;
};
const RATE_DT = 0.1;
const RATE_T0 = crowd.meter;
const rates = Array.from({length: Math.round((vary.meterOut - RATE_T0) / RATE_DT) + 1}, (_, i) => rateAt(RATE_T0 + i * RATE_DT));

// ---------------------------------------------------------------- camera: [px,py,pz, tx,ty,tz, fov, shift]
const CAM = [
  [0, [0, 1.75, 7.1, 0, 0.82, 0.2, 35, 0]],
  [intro.sweep, [0, 1.8, 6.9, 0, 0.84, 0.2, 35, 0]],
  [build.scan, [0.7, 2.0, 6.7, 0, 0.85, 0.2, 35, 0.33]],
  [fail.tries[0], [-0.7, 2.0, 6.5, 0, 0.85, 0.2, 35, 0.33]],
  [crowd.pull, [0.5, 1.9, 6.3, 0, 0.85, 0.2, 35, 0.33]],
  [crowd.wide, [-7, 17, 34, 0, 0, -2, 38, 0.2]],
  [vary.dive, [-1, 18.5, 33, 0, 0, -2, 38, 0.2]],
  [vary.low, [9.4, 6.4, 15.2, 7.4, 0, 5.2, 38, 0.24]],
  [move.gather - 0.2, [6.0, 6.0, 14.6, 5.2, 0, 4.8, 38, 0.27]],
  [move.home, [0.3, 1.9, 7.3, 0, 1.12, 0.2, 35, 0.33]],
  [move.hit, [0, 1.85, 7.0, 0, 1.08, 0.2, 35, 0.33]],
  [move.exit, [-0.5, 1.75, 6.4, 0, 0.85, 0.2, 35, 0.33]],
  [work.exit, [0.75, 1.85, 6.1, 0, 0.82, 0.2, 35, 0.33]],
  [end.sweepEnd, [0, 1.8, 6.9, 0, 0.82, 0.2, 35, 0]],
  [TL.duration, [0, 1.75, 7.1, 0, 0.82, 0.2, 35, 0]],
];
const easeCam = (x) => { const k = clamp01(x); return k * k * k * (k * (6 * k - 15) + 10); };

// ---------------------------------------------------------------- words
// t: the step's technical name, h: what is shown, as a noun phrase, p: what happens and why, in whole sentences
const CAPS = [
  {in: build.cap, out: build.exit, t: ['물리 시뮬레이션', 'Physics Simulation'], h: ['로봇과 작업대의', '가상 모델'], p: '로봇의 관절과 작업대, 중력을\n실제와 같은 값으로 계산합니다.'},
  {in: fail.cap, out: fail.exit, t: ['강화학습', 'Reinforcement Learning'], h: ['보상이 커지는', '동작 학습'], p: '로봇은 작업에 성공하면 보상을 받습니다.\n보상이 커지도록 동작을 수정합니다.'},
  {in: crowd.cap, out: crowd.exit, t: ['병렬 시뮬레이션', 'Parallel Simulation'], h: ['로봇 수백 대의', '동시 학습'], p: '시뮬레이션에서는 로봇 수를 늘리고\n실제 시간보다 빠르게 학습할 수 있습니다.'},
  {in: vary.cap, out: vary.exit, t: ['도메인 랜덤화', 'Domain Randomization'], h: ['시도마다 바뀌는', '학습 조건'], p: '조명, 크기, 모양을 시도할 때마다 바꿉니다.\n그래서 실제 환경의 조건에서도 동작합니다.'},
  {in: move.cap, out: move.exit, t: ['실제 로봇에 배포', 'Sim-to-Real'], h: ['학습한 정책의', '배포'], p: '실제 로봇에 배포하는 것은\n학습을 마친 AI 모델, 정책(Policy)입니다.'},
  {in: work.cap, out: work.exit, t: ['정책 추론', 'Policy Inference'], h: ['카메라 영상으로', '관절 제어'], p: '정책은 카메라 영상으로 관절 각도를 계산합니다.\n물체의 위치가 달라져도 작업에 성공합니다.'},
];
const HALVES = [
  {side: 'l', in: -2, out: intro.exit, h: ['시뮬레이션', '학습']},
  {side: 'r', in: -2, out: intro.exit + 0.25, h: ['실제 환경', '작업']},
  {side: 'l', in: end.line1, out: 99, h: ['시뮬레이션에서', '실패하며 학습']},
  {side: 'r', in: end.line2, out: 99, h: ['실제 환경에서', '작업 수행']},
];
const TAGS = [
  {text: '같은 관절 구조', at: [0.72, 1.62, 0.2], in: build.joints, out: build.exit - 0.2},
  {text: '같은 중력', at: [-0.95, 0.62, 0.78], in: build.cubeLand + 0.1, out: build.exit - 0.2},
];

const lines = (h) => h.map((x) => `<span class="m"><span>${x}</span></span>`).join('');
const wordsHtml = () =>
  CAPS.map((c, i) => `<div class="say"><div class="n">${CAPS.map((_, k) => `<i class="${k <= i ? 'on' : ''}"></i>`).join('')}</div><div class="t">${c.t[0]} <span>${c.t[1]}</span></div><h2>${lines(c.h)}</h2><p>${c.p}</p></div>`).join('') +
  HALVES.map((c) => `<div class="half ${c.side}">${lines(c.h)}</div>`).join('');

runSim(DEFAULTS, async ({canvas}) => {
  await Promise.all([800, 700, 500].map((w) => document.fonts.load(`${w} 40px "Pretendard Variable"`, '가'))).catch(() => {});
  const app = document.getElementById('app');
  app.insertAdjacentHTML('beforeend', `<div class="shade"></div><div class="layer night">${wordsHtml()}</div><div class="layer day">${wordsHtml()}</div>
    ${TAGS.map((x) => `<div class="tag fix">${x.text}</div>`).join('')}<div class="tag try"></div>
    <div class="meter"><div class="k"><span>성공률</span><b></b></div><svg viewBox="0 0 366 110"><path d="M0 109H366" stroke="${P.cyan}" stroke-opacity=".35" stroke-width="2"/><path class="ln" fill="none" stroke="${P.gold}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><circle r="8" fill="${P.gold}"/></svg><small>화면 속 로봇 ${N}대 기준</small></div>`);
  const $ = (s) => app.querySelector(s);
  const $$ = (s) => [...app.querySelectorAll(s)];
  const layers = $$('.layer').map((el) => ({el, caps: [...el.querySelectorAll('.say')], halves: [...el.querySelectorAll('.half')]}));

  const renderer = new THREE.WebGLRenderer({canvas, antialias: false, powerPreference: 'high-performance'});
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const cam = new THREE.PerspectiveCamera(35, 16 / 9, 0.1, 200);
  const V = virtualWorld(N);
  const R = realWorld(renderer, jobs.length + 1);

  // the learned skill: a small network that condenses above the robot
  const core = new THREE.Group();
  const LAY = [3, 5, 5, 2];
  const nodes = LAY.flatMap((n, i) => Array.from({length: n}, (_, k) => new THREE.Vector3((i - 1.5) * 0.3, (k - (n - 1) / 2) * 0.2, 0)));
  const idx = LAY.map((_, i) => LAY.slice(0, i).reduce((a, b) => a + b, 0));
  const pts = [];
  LAY.slice(0, -1).forEach((n, i) => { for (let a = 0; a < n; a++) for (let b = 0; b < LAY[i + 1]; b++) pts.push(nodes[idx[i] + a], nodes[idx[i + 1] + b]); });
  const goldLine = new THREE.LineBasicMaterial({color: new THREE.Color(P.gold), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false});
  core.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), goldLine));
  const goldBall = new THREE.MeshBasicMaterial({color: new THREE.Color(P.gold).multiplyScalar(1.5)});
  const balls = nodes.map((p) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.052, 20, 14), goldBall);
    m.position.copy(p);
    core.add(m);
    return m;
  });
  core.traverse((o) => {
    if (o.material) o.material.depthTest = false;
    o.renderOrder = 5;
  });
  V.scene.add(core);
  const CORE_Y = 2.5;

  const MP = 4;
  const motes = new Float32Array(N * MP * 4);
  const mg = new THREE.BufferGeometry();
  mg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * MP * 3), 3));
  mg.setAttribute('sz', new THREE.BufferAttribute(new Float32Array(N * MP), 1));
  const moteU = {uH: {value: 1080}, uC: {value: new THREE.Color(P.gold)}};
  const cloud = new THREE.Points(mg, new THREE.ShaderMaterial({
    uniforms: moteU, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    vertexShader: 'attribute float sz; uniform float uH; void main(){ vec4 v=viewMatrix*vec4(position,1.); gl_Position=projectionMatrix*v; gl_PointSize=sz*uH/-v.z; }',
    fragmentShader: 'uniform vec3 uC; void main(){ float d=length(gl_PointCoord-.5)*2.; float a=pow(max(1.-d,0.),2.2); gl_FragColor=vec4(uC*1.5*a,a); }',
  }));
  cloud.frustumCulled = false;
  V.scene.add(cloud);

  const rt = () => new THREE.WebGLRenderTarget(4, 4, {type: THREE.HalfFloatType, samples: 4});
  const rv = rt();
  const rr = rt();
  const composer = new EffectComposer(renderer);
  const mix = new ShaderPass({
    uniforms: {tV: {value: null}, tR: {value: null}, uSeam: {value: 2}, uR: {value: 0}, uC: {value: new THREE.Vector2()}, uAsp: {value: 1.78}, uSlant: {value: SLANT}, uLine: {value: 0}, uGold: {value: new THREE.Color(P.gold)}, uHot: {value: 0}},
    vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position,1.); }',
    fragmentShader: `varying vec2 u; uniform sampler2D tV,tR; uniform float uSeam,uR,uAsp,uSlant,uLine,uHot; uniform vec2 uC; uniform vec3 uGold;
      float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
      void main(){
        float ds=(u.x-(uSeam+uSlant*(u.y-.5)))*uAsp;
        vec2 p=vec2(u.x*uAsp,u.y); vec2 c=vec2(uC.x*uAsp,uC.y);
        vec2 cell=floor(p*34.); vec2 pc=(cell+.5)/34.;
        float rough=clamp(uR*.35,0.,.16);
        float dc=uR-length(mix(p,pc,.55)-c)-(h(cell)-.35)*rough;
        float inC=uR>0. ? smoothstep(-.0015,.0015,dc) : 0.;
        float real=max(smoothstep(-.0008,.0008,ds),inC);
        // daylight stays under the bloom threshold: only the virtual world and the seam glow
        vec3 day=texture2D(tR,u).rgb; float pk=max(day.r,max(day.g,day.b));
        if(pk>.8) day*=(.8+.22*(1.-exp(-(pk-.8)/.22)))/pk;
        vec3 col=mix(texture2D(tV,u).rgb,day,real);
        col=mix(col,vec3(1.35,1.1,.72),uLine*exp(-pow(abs(ds)/.0022,2.)));
        col+=uGold*uLine*.22*exp(-abs(ds)*46.)*(1.-real);
        if(uR>0.) col+=uGold*uHot*smoothstep(0.,.5,uR+.12)*(1.3*exp(-abs(dc)*48.)+.2*exp(-abs(dc)*9.));
        gl_FragColor=vec4(col,1.); }`,
  });
  mix.material.uniforms.tV.value = rv.texture;
  mix.material.uniforms.tR.value = rr.texture;
  const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.42, 0.55, 1.1);
  composer.addPass(mix);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  let W = 0;
  let H = 0;
  const resize = () => {
    W = innerWidth;
    H = innerHeight;
    const d = devicePixelRatio;
    renderer.setPixelRatio(d);
    renderer.setSize(W, H, false);
    composer.setPixelRatio(d);
    composer.setSize(W, H);
    rv.setSize(W * d, H * d);
    rr.setSize(W * d, H * d);
    cam.aspect = W / H;
    moteU.uH.value = H * d;
    mix.material.uniforms.uAsp.value = W / H;
  };

  const local = Array.from({length: NP}, () => new THREE.Matrix4());
  const root = new THREE.Matrix4();
  const m4 = new THREE.Matrix4();
  const c1 = new THREE.Color();
  const v3 = new THREE.Vector3();
  const project = (p) => {
    v3.set(...p).project(cam);
    return [((v3.x + 1) / 2) * W, ((1 - v3.y) / 2) * H];
  };
  const put = (n, x, z, s) => {
    root.makeScale(s, s, s).setPosition(x, 0, z);
    for (let p = 0; p < NP; p++) {
      m4.multiplyMatrices(root, local[p]);
      m4.toArray(V.mats[p].array, n * 16);
    }
  };
  const look = (n, gold, ang, pow, tint, obj) => {
    V.iA.setXYZW(n, gold, ang, pow, V_FILL);
    V.iC.setXYZ(n, tint.r, tint.g, tint.b);
    V.iO.setXYZ(n, obj.r, obj.g, obj.b);
  };

  let V_FILL = 0.8;
  const drawCrowd = (t) => {
    let live = 0;
    for (let n = 0; n < N; n++) {
      const b = robots[n];
      if (t < b.born && n) break;
      live = n + 1;
      let run = b.runs[0];
      let prev = null;
      for (const q of b.runs) if (q.t0 <= t) { prev = run === q ? null : run; run = q; }
      const u = clamp01((t - run.t0) / PER);
      const st = attempt(u, run.mode, run.o);
      if (run.t0 > b.born) st.ob.k *= easeOutBack(clamp01(u / 0.09));
      pose(st, run.o, local);
      const grow = n ? easeOutBack(clamp01((t - b.born) / 0.5), 1.3) : 1;
      const go = n ? 1 - easeIn((t - b.leave) / 0.45) : 1;
      put(n, b.x, b.z, Math.max(1e-4, grow * go));
      const a = prev && prev.ok ? 1 : n === 0 && !prev ? 1 : 0;
      const g = lerp(a, run.ok ? 1 : 0, smooth((t - verdict(run)) / 0.22));
      const from = prev || {ang: 0, pow: 1, light: WHITE, v: 0};
      const k = smooth(u / 0.12);
      const back = n ? 0 : smooth((t - move.gather) / 1.5);
      c1.copy(from.v ? from.light : WHITE).lerp(run.v ? run.light : WHITE, k).lerp(WHITE, back);
      V_FILL = lerp(0.8, 0.22, run.v ? k * (n ? 1 : 1 - smooth((t - move.gather) / 1.5)) : 0);
      look(n, lerp(g, 0, smooth((t - b.leave + 0.1) / 0.4)), lerp(lerp(from.ang, run.ang, k), 0, back), lerp(lerp(from.pow, run.pow, k), 1, back), c1, run.col);
    }
    return live;
  };

  const drawMotes = (t) => {
    const on = t > move.gather - 0.1 && t < move.drop + 0.2;
    cloud.visible = on;
    if (!on) return;
    const pos = mg.attributes.position.array;
    const sz = mg.attributes.sz.array;
    for (let n = 0; n < N; n++) {
      const b = robots[n];
      for (let q = 0; q < MP; q++) {
        const i = n * MP + q;
        const h1 = hash(i * 1.7);
        const h2 = hash(i * 2.9 + 4);
        const t0 = b.leave - 0.15 + q * 0.07;
        const k = clamp01((t - t0) / Math.min(1.25 + h1 * 0.4, move.gatherEnd + 0.2 - t0));
        const e = easeInOutCubic(k);
        const tgt = nodes[i % nodes.length];
        const lift = Math.sin(Math.PI * e) * (1.2 + h2 * 2.2 + b.d * 0.06);
        pos[i * 3] = lerp(b.x + (h1 - 0.5) * 0.7, tgt.x, e) + Math.sin(e * 5 + h1 * 6) * 0.3 * (1 - e);
        pos[i * 3 + 1] = lerp(0.9 + h2 * 0.7, CORE_Y + tgt.y, e) + lift;
        pos[i * 3 + 2] = lerp(b.z + (h2 - 0.5) * 0.7, tgt.z, e);
        sz[i] = k <= 0 || k >= 1 ? 0 : (0.16 + 0.14 * h2) * smooth(k / 0.12) * (1 - 0.6 * smooth((k - 0.8) / 0.2));
      }
    }
    mg.attributes.position.needsUpdate = mg.attributes.sz.needsUpdate = true;
  };

  const reveal = (span, kIn, kOut) => {
    span.style.transform = `translateY(${((1 - kIn) - kOut) * 118}%) rotate(${(1 - kIn) * 4}deg)`;
  };
  const words = (t) => {
    for (const L of layers) {
      CAPS.forEach((c, i) => {
        const el = L.caps[i];
        const on = t > c.in && t < c.out + 0.45;
        el.style.visibility = on ? 'visible' : 'hidden';
        if (!on) return;
        const x = easeIn((t - c.out) / 0.4);
        el.querySelectorAll('.m > span').forEach((s, j) => reveal(s, easeOutExpo((t - c.in - j * 0.1) / 0.85), x));
        const p = el.querySelector('p');
        const k = easeOutExpo((t - c.in - 0.35) / 0.9);
        p.style.opacity = String(0.88 * k * (1 - x));
        p.style.transform = `translateY(${(1 - k) * 24}px)`;
        for (const q of ['.n', '.t']) el.querySelector(q).style.opacity = String(k * (1 - x));
      });
      HALVES.forEach((c, i) => {
        const el = L.halves[i];
        const on = t > c.in && t < c.out + 0.5;
        el.style.visibility = on ? 'visible' : 'hidden';
        if (on) el.querySelectorAll('.m > span').forEach((s, j) => reveal(s, easeOutExpo((t - c.in - j * 0.1) / 0.85), easeIn((t - c.out) / 0.4)));
      });
    }
  };
  const tag = (el, xy, k, out = 0) => {
    const s = easeOutBack(clamp01(k)) * (1 - easeIn(out));
    el.style.visibility = k > 0 && out < 1 ? 'visible' : 'hidden';
    el.style.transform = `translate(${xy[0]}px,${xy[1]}px) translate(-50%,-50%) scale(${Math.max(0, s)})`;
  };

  const render = (t) => {
    // camera
    const c = keyed(CAM, t, easeCam);
    cam.position.set(c[0], c[1], c[2]);
    cam.lookAt(c[3], c[4], c[5]);
    cam.fov = c[6];
    cam.updateProjectionMatrix();
    cam.projectionMatrix.elements[8] -= c[7];
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    cam.updateMatrixWorld();

    // seam between the worlds
    const seam = t < move.hit ? lerp(0.5, 1.12, prog(t, intro.sweep, intro.sweepEnd)) : t < end.sweep - 0.2 ? 1.12 : lerp(-0.12, 0.5, prog(t, end.sweep, end.sweepEnd));
    const kR = t >= move.hit && t < end.sweep - 0.2 ? clamp01((t - move.hit) / (move.open - move.hit)) : 0;
    const ctr = project([0, 0.35, 0]);
    const rad = kR > 0 ? 0.02 + 1.9 * easeInOutCubic(0.12 + 0.88 * kR) - 1.9 * easeInOutCubic(0.12) : 0;
    const u = mix.material.uniforms;
    u.uSeam.value = seam;
    u.uLine.value = seam > 1.1 || seam < -0.1 ? 0 : 1;
    u.uR.value = rad;
    u.uC.value.set(ctr[0] / W, 1 - ctr[1] / H);
    u.uHot.value = 1 - smooth((kR - 0.55) / 0.45);
    const needV = seam > -0.1 && kR < 0.999 && !(t >= move.open && t < end.sweep);
    const needR = seam < 1.1 || rad > 0;

    // hero robot
    const h = heroAt(t);
    const crowdOn = t >= crowd.spawn && t < move.home + 0.6;
    const st = {...h.st, ob: {...h.st.ob}};
    if (h.a && tries.includes(h.a) && h.a !== tries[0]) st.ob.k = easeOutBack(clamp01(((t - h.a.t0) / h.a.dur) / (h.a.dur > 1 ? 0.08 : 0.2)));
    if (h.idle) st.ob.k = 0;
    const learned = t >= move.hit ? 1 : 0;
    if (needV) {
      let live = 1;
      if (crowdOn) live = drawCrowd(t);
      if (!crowdOn || t < crowd.spawn + 0.5) {
        const b = {...st, ob: {...st.ob}};
        if (t > intro.sweepEnd - 0.1 && t < build.scan) b.ob.k = 0;
        pose(b, h.o, local);
        put(0, 0, 0, 1);
        V_FILL = 0.8;
        const won = h.a && h.a.win ? smooth((t - fail.success) / 0.2) : 0;
        look(0, Math.max(won, learned * (t > end.sweep ? 0.0 : 0)), 0, 1, WHITE, CUBE_COLOR);
      }
      // after the last crowd attempt the hero waits at home for the model
      if (crowdOn && t > T_END) {
        const last = robots[0].runs.at(-1);
        const uu = (t - last.t0) / PER;
        if (uu >= 1) {
          st.ob.k = 0;
          pose(st, std, local);
          put(0, 0, 0, 1);
        }
      }
      V.setCount(live);
      V.mats.forEach((m) => (m.needsUpdate = true));
      V.iA.needsUpdate = V.iC.needsUpdate = V.iO.needsUpdate = true;
      const scan = prog(t, build.scan, build.scanEnd, smooth);
      V.U.uScanOn.value = t < build.scan ? smooth((t - build.cap) / 0.5) : 1 - smooth((t - build.scanEnd) / 0.3);
      if (t < intro.sweepEnd - 0.4 || t > build.scanEnd + 0.4) V.U.uScanOn.value = 0;
      V.U.uScan.value = lerp(-0.4, 2.5, scan);

      drawMotes(t);
      const grown = smooth((t - (move.gatherEnd - 1.0)) / 1.1);
      const fall = easeIn((t - move.drop) / (move.hit - move.drop));
      core.visible = grown > 0 && t < move.hit + 0.02;
      core.position.set(0, lerp(CORE_Y, 0.35, fall), 0);
      core.quaternion.copy(cam.quaternion);
      core.scale.setScalar(Math.max(1e-3, grown * lerp(1, 0.16, fall) * 1.1));
      goldLine.opacity = 0.42 * grown;
      balls.forEach((b, i) => b.scale.setScalar(0.75 + 0.45 * Math.max(0, Math.sin(t * 7 - b.position.x * 6 + i))));
      renderer.setRenderTarget(rv);
      renderer.render(V.scene, cam);
    }
    if (needR) {
      pose(st, h.o, local);
      R.robot.forEach((m, i) => m.matrix.copy(local[i]));
      const hitGlow = t >= move.hit ? 1.1 + 1.6 * Math.exp(-(t - move.hit) * 1.2) + 0.12 * Math.sin(t * 3) : 1.1;
      R.mats.ring.emissiveIntensity = hitGlow;
      const after = t >= move.hit;
      R.objs.forEach((set, i) => {
        const j = jobs[i];
        const o = j ? j.o : last;
        if (j) pose(attempt(clamp01((t - j.t0) / j.dur), 'ok', o), o, local);
        else if (after && t < end.pick) pose(attempt(0, 'ok', o), o, local);
        else pose(st, h.o, local);
        set.forEach((m, k) => {
          m.matrix.copy(local[12 + k]);
          m.visible = k === (o.shape || 0) && (after || !j);
        });
      });
      renderer.setRenderTarget(rr);
      renderer.render(R.scene, cam);
    }
    renderer.setRenderTarget(null);
    composer.render();

    // words: a light copy, and a dark copy clipped to the real world
    words(t);
    const day = layers[1].el;
    if (rad > 0) day.style.clipPath = kR >= 1 ? 'none' : `circle(${rad * H}px at ${ctr[0]}px ${ctr[1]}px)`;
    else {
      const x0 = (seam + SLANT / 2) * W;
      const x1 = (seam - SLANT / 2) * W;
      day.style.clipPath = `polygon(${x0}px 0, ${W * 1.2}px 0, ${W * 1.2}px ${H}px, ${x1}px ${H}px)`;
    }
    const allReal = kR >= 1 || seam < -0.1;
    layers[0].el.style.opacity = allReal ? '0' : '1';
    $('.shade').style.opacity = String(smooth((t - crowd.pull) / 1.5) * (1 - smooth((t - move.gather - 1.5) / 1.2)));

    $$('.fix').forEach((el, i) => tag(el, project(TAGS[i].at), (t - TAGS[i].in) / 0.4, (t - TAGS[i].out) / 0.25));
    const tr = $('.try');
    const a = h.a && tries.includes(h.a) ? h.a : null;
    if (a && t < fail.exit + 0.4) {
      const known = a.t0 + a.dur * (a.mode === 'miss' ? 0.5 : a.mode === 'slip' ? 0.68 : DROP + 0.02);
      const i = tries.indexOf(a);
      const done = t >= known;
      tr.textContent = `${i + 1}번째 시도${done ? (a.win ? ' 성공, 보상 +1' : ' 실패') : ''}`;
      tr.classList.toggle('win', done && a.win);
      const pop = done ? 1 + 0.12 * Math.exp(-(t - known) * 9) : 1;
      tag(tr, project([0.0, 2.3, 0.2]), i ? 1 : (t - a.t0) / 0.35, (t - fail.exit - 0.1) / 0.25);
      tr.style.transform += ` scale(${pop})`;
    } else tr.style.visibility = 'hidden';

    const me = $('.meter');
    const mk = easeOutExpo((t - crowd.meter) / 0.8);
    const mo = easeIn((t - vary.meterOut) / 0.35);
    me.style.visibility = t > crowd.meter && mo < 1 ? 'visible' : 'hidden';
    if (t > crowd.meter && mo < 1) {
      me.style.opacity = String(mk * (1 - mo));
      me.style.transform = `translateY(${(1 - mk) * -40}px)`;
      const f = Math.min(rates.length - 1, (t - RATE_T0) / RATE_DT);
      const i = Math.floor(f);
      const v = lerp(rates[i], rates[Math.min(rates.length - 1, i + 1)], f - i);
      $('.meter b').textContent = `${Math.round(v * 100)}%`;
      const X = (q) => (q / (rates.length - 1)) * 366;
      const Yy = (q) => 106 - q * 100;
      $('.ln').setAttribute('d', `M${rates.slice(0, i + 1).map((q, k) => `${X(k).toFixed(1)} ${Yy(q).toFixed(1)}`).join('L')}L${X(f).toFixed(1)} ${Yy(v).toFixed(1)}`);
      const dot = $('.meter circle');
      dot.setAttribute('cx', X(f));
      dot.setAttribute('cy', Yy(v));
    }
    return {};
  };
  return {render, resize};
});
