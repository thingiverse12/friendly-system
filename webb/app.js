// Svea 3D – visualisering av neurala nätverket, statistik och live-chatt
import * as THREE from 'three';
import { OrbitControls } from './lib/OrbitControls.js';

// ---------------------------------------------------------------- data
let status = null;

async function hämtaStatus() {
  const r = await fetch('/api/status');
  status = await r.json();
  return status;
}

const fmt = n => (n == null ? '–' : Math.round(n).toLocaleString('sv-SE'));

// ---------------------------------------------------------------- brickor
function byggBrickor(s) {
  const p = s.stats;
  const brickor = [
    [fmt(p.token), 'token tränade'],
    [fmt(p.böcker_antal), 'svenska böcker'],
    [fmt(p.ordlista_totalt), 'ord i ordlistorna'],
    [fmt(p.trigrammer), 'trigrammer'],
    [fmt(p.fyra_gram), 'fyra-gram'],
    [p.ppl_utvärdering ? p.ppl_utvärdering.toFixed(0) : '–', 'perplexitet'],
    [p.nn_forlust_slut ? p.nn_forlust_slut.toFixed(2) + ' nats' : '–', 'NN-förlust'],
  ];
  document.getElementById('statbrickor').innerHTML = brickor.map(([v, l]) =>
    `<div class="bricka"><b>${v}</b><span>${l}</span></div>`).join('');
}

// ---------------------------------------------------------------- bars
function byggBars(s) {
  const p = s.stats;
  const traffSlump = p.nn_vocab ? (100 / p.nn_vocab) : 0.2;
  const traff = (p.nn_traff || 0) * 100;
  // jämför med slumpnivån (uniform förlust = ln(vokabulär))
  const bas = p.nn_vocab ? Math.log(p.nn_vocab) : 0;
  const minskning = (bas && p.nn_forlust_slut)
    ? 100 * (bas - p.nn_forlust_slut) / bas : 0;
  const täckning = (p.ordlista_i_korpus && p.unika_ord)
    ? 100 * p.ordlista_i_korpus / p.unika_ord : 0;
  const kända = p.oov_procent != null ? 100 - p.oov_procent : null;
  const data = [
    { namn: 'Nästa-ordsträff (neural)', v: traff, text: traff.toFixed(1) + ' %', färg: 'linear-gradient(90deg,#4ea8ff,#6ee7a8)', märke: traffSlump },
    { namn: 'Förlustminskning mot slump', v: minskning, text: minskning.toFixed(0) + ' %', färg: 'linear-gradient(90deg,#ff7eb6,#ffd166)' },
    { namn: 'Ordlistan täcker korpusen', v: täckning, text: täckning.toFixed(0) + ' %', färg: 'linear-gradient(90deg,#ffd166,#6ee7a8)' },
    kända != null ? { namn: 'Kända ord i utvärderingen', v: kända, text: kända.toFixed(1) + ' %', färg: 'linear-gradient(90deg,#4ea8ff,#a78bfa)' } : null,
    { namn: 'Korpus mot 500 000 token', v: Math.min(100, 100 * (p.token || 0) / 500000), text: fmt(p.token), färg: 'linear-gradient(90deg,#2f6fe0,#4ea8ff)' },
  ].filter(Boolean);

  document.getElementById('bars').innerHTML = data.map(d => `
    <div class="rad">
      <div class="namn">${d.namn}</div>
      <div class="spar"><div class="fyll" data-mål="${Math.max(0, Math.min(100, d.v))}" style="background:${d.färg}"></div>
        ${d.märke ? `<div class="märke" style="left:${Math.min(99, d.märke)}%" title="slumpnivå ${d.märke.toFixed(1)} %"></div>` : ''}
      </div>
      <div class="varde">${d.text}</div>
    </div>`).join('');

  requestAnimationFrame(() =>
    document.querySelectorAll('.fyll').forEach(el => el.style.width = el.dataset.mål + '%'));
}

// ---------------------------------------------------------------- 3D
const canvas = document.getElementById('3d');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);

const scen = new THREE.Scene();
scen.background = new THREE.Color(0x060a14);
scen.fog = new THREE.FogExp2(0x060a14, 0.022);

const kamera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 300);
kamera.position.set(0, 3, 16);

const kontroller = new OrbitControls(kamera, renderer.domElement);
kontroller.enableDamping = true;
kontroller.dampingFactor = 0.06;
kontroller.autoRotate = true;
kontroller.autoRotateSpeed = 0.45;
kontroller.minDistance = 7;
kontroller.maxDistance = 40;

scen.add(new THREE.AmbientLight(0x8fb4ff, 0.55));
const ljus = new THREE.PointLight(0xffd166, 120, 80);
ljus.position.set(6, 8, 6);
scen.add(ljus);
const ljus2 = new THREE.PointLight(0x4ea8ff, 90, 80);
ljus2.position.set(-8, -3, 4);
scen.add(ljus2);

// stjärnhimmel
{
  const n = 900, pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const r = 60 + Math.random() * 90;
    const t = Math.random() * Math.PI * 2, p = Math.acos(2 * Math.random() - 1);
    pos.set([r * Math.sin(p) * Math.cos(t), r * Math.cos(p), r * Math.sin(p) * Math.sin(t)], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  scen.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xbfd4ff, size: 0.35, transparent: true, opacity: 0.75 })));
}

// golv
const golv = new THREE.GridHelper(60, 60, 0x24406e, 0x122038);
golv.position.y = -5.4;
golv.material.transparent = true; golv.material.opacity = 0.4;
scen.add(golv);

// ---------------------------------------------------- textetiketter
function textSprite(text, { storlek = 42, färg = '#e8eefc', bak = 'rgba(6,10,20,0.0)' } = {}) {
  const c = document.createElement('canvas');
  const ctx = c.getContext('2d');
  ctx.font = `600 ${storlek}px Segoe UI, sans-serif`;
  const b = ctx.measureText(text).width;
  c.width = Math.ceil(b + 30); c.height = storlek + 34;
  const x = c.getContext('2d');
  x.fillStyle = bak; x.fillRect(0, 0, c.width, c.height);
  x.font = `600 ${storlek}px Segoe UI, sans-serif`;
  x.fillStyle = färg; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText(text, c.width / 2, c.height / 2);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  spr.scale.set(c.width / 60, c.height / 60, 1);
  return spr;
}

// ---------------------------------------------------- neural nätverk
const Nät = new THREE.Group();
scen.add(Nät);

let pulser = [];       // rörande signaler
let pulsburst = 0;     // hastighetsboost vid chattsvar
const noder = [];      // {mesh, fas}
const kanter0 = [];    // indatat → dold lager
const kanter1 = new Map(); // dold lager → utdata (nyckel = dold nod)

function kula(färg, r = 0.32) {
  const m = new THREE.Mesh(
    new THREE.SphereGeometry(r, 18, 18),
    new THREE.MeshStandardMaterial({ color: färg, emissive: färg, emissiveIntensity: 0.55, roughness: 0.35 }));
  return m;
}

function byggNät(s) {
  const p = s.stats;
  const dolda = Math.min(p.nn_dolda || 24, 24);
  const utSynliga = 40;

  // indata (2 ord)
  const inPos = [new THREE.Vector3(-6, 1.1, 0), new THREE.Vector3(-6, -1.1, 0)];
  inPos.forEach(pos => {
    const k = kula(0x4ea8ff); k.position.copy(pos);
    Nät.add(k); noder.push({ mesh: k, fas: Math.random() * 6 });
  });

  // dold lager
  const dPos = [];
  for (let i = 0; i < dolda; i++) {
    const rad = Math.floor(i / 6), kol = i % 6;
    const pos = new THREE.Vector3(0, 2.4 - rad * 1.35, -2.0 + kol * 0.8);
    dPos.push(pos);
    const k = kula(0xffd166, 0.26); k.position.copy(pos);
    Nät.add(k); noder.push({ mesh: k, fas: Math.random() * 6 });
  }

  // utdata (40 av p.nn_vocab)
  const uPos = [];
  for (let i = 0; i < utSynliga; i++) {
    const rad = Math.floor(i / 8), kol = i % 8;
    const pos = new THREE.Vector3(6, 2.6 - rad * 1.2, -2.6 + kol * 0.75);
    uPos.push(pos);
    const k = kula(0x6ee7a8, 0.2); k.position.copy(pos);
    Nät.add(k); noder.push({ mesh: k, fas: Math.random() * 6 });
  }

  // kanter som linjer
  const punkter = [];
  inPos.forEach(a => dPos.forEach(b => {
    punkter.push(a.x, a.y, a.z, b.x, b.y, b.z);
    kanter0.push({ a, b });
  }));
  dPos.forEach(a => uPos.forEach(b => {
    punkter.push(a.x, a.y, a.z, b.x, b.y, b.z);
    if (!kanter1.has(a)) kanter1.set(a, []);
    kanter1.get(a).push({ a, b });
  }));

  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(punkter, 3));
  Nät.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({
    color: 0x5f8fd8, transparent: true, opacity: 0.10 })));

  // etiketter
  const l1 = textSprite('INDATA · 2 ord', { färg: '#4ea8ff' });
  l1.position.set(-6, 3.4, 0); Nät.add(l1);
  const l2 = textSprite(`DOLD LAGER · ${p.nn_dolda}`, { färg: '#ffd166' });
  l2.position.set(0, 4.4, 0); Nät.add(l2);
  const l3 = textSprite(`UTDATA · ${fmt(p.nn_vocab)} ord`, { färg: '#6ee7a8' });
  l3.position.set(6, 3.8, 0); Nät.add(l3);

  // pulser (signaler som rör sig längs kanterna)
  const pulsGeo = new THREE.SphereGeometry(0.11, 10, 10);
  for (let i = 0; i < 34; i++) {
    const stage = i % 2;
    const mat = new THREE.MeshBasicMaterial({ color: stage ? 0xffd166 : 0x4ea8ff });
    const m = new THREE.Mesh(pulsGeo, mat);
    m.visible = false;
    Nät.add(m);
    pulser.push({ mesh: m, stage, t: 0, vänta: Math.random() * 3, aktiv: false });
  }
}

function skickaPuls(p, direkt = false) {
  let k;
  if (!direkt && Math.random() < 0.75) {
    k = kanter0[Math.floor(Math.random() * kanter0.length)];
    p.stage = 0;
  } else {
    // börja mitt i nätverket: slumpad dold nod → utdata
    const nycklar = [...kanter1.keys()];
    const d = nycklar[Math.floor(Math.random() * nycklar.length)];
    const lista = kanter1.get(d);
    k = lista[Math.floor(Math.random() * lista.length)];
    p.stage = 1;
  }
  if (!k) return;
  p.a = k.a; p.b = k.b;
  p.t = 0; p.aktiv = true; p.mesh.visible = true;
}

function fortsättPuls(p) {
  // pulsen nådde en dold nod – fortsätt gärna vidare till utdata
  const lista = kanter1.get(p.b);
  if (lista && Math.random() < 0.7) {
    const k = lista[Math.floor(Math.random() * lista.length)];
    p.a = k.a; p.b = k.b;
    p.t = 0; p.stage = 1;
    p.mesh.material.color.setHex(0xffd166);
    return true;
  }
  return false;
}

// ---------------------------------------------------- satellitstatistik
const satelliter = new THREE.Group();
scen.add(satelliter);

function byggSatelliter(s) {
  const p = s.stats;
  const data = [
    ['KORPUS', `${fmt(p.token)} token`],
    ['ORDBOK', `${fmt(p.ordlista_totalt)} ord`],
    ['VOKABULÄR', `${fmt(p.unika_ord)} unika`],
    ['SPRÅKMODELL', `perplexitet ${p.ppl_utvärdering ? p.ppl_utvärdering.toFixed(0) : '–'}`],
    ['NEURAL TRÄNING', `${p.nn_forlust_start ? p.nn_forlust_start.toFixed(2) : '–'} → ${p.nn_forlust_slut ? p.nn_forlust_slut.toFixed(2) : '–'} nats`],
    ['BÖCKER', `${fmt(p.böcker_antal)} svenska klassiker`],
  ];
  data.forEach(([rubrik, varde], i) => {
    const c = document.createElement('canvas');
    c.width = 512; c.height = 190;
    const x = c.getContext('2d');
    x.fillStyle = 'rgba(10,18,36,0.88)';
    runda(x, 4, 0, 0, 512, 190, 26);
    x.strokeStyle = i % 2 ? 'rgba(255,209,102,0.65)' : 'rgba(78,168,255,0.65)';
    x.lineWidth = 4; x.stroke();
    x.textAlign = 'center';
    x.fillStyle = i % 2 ? '#ffd166' : '#4ea8ff';
    x.font = '700 40px Segoe UI, sans-serif';
    x.fillText(rubrik, 256, 66);
    x.fillStyle = '#e8eefc';
    x.font = '600 44px Segoe UI, sans-serif';
    x.fillText(varde, 256, 132);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
    spr.scale.set(5.2, 1.94, 1);
    const vinkel = (i / data.length) * Math.PI * 2;
    spr.userData.vinkel = vinkel;
    spr.position.set(Math.cos(vinkel) * 11, 4.6 - (i % 3) * 3.4, Math.sin(vinkel) * 11);
    satelliter.add(spr);
  });
}

function runda(x, r, ax, ay, b, h, rad) {
  x.beginPath();
  x.moveTo(ax + rad, ay);
  x.arcTo(ax + b, ay, ax + b, ay + h, rad);
  x.arcTo(ax + b, ay + h, ax, ay + h, rad);
  x.arcTo(ax, ay + h, ax, ay, rad);
  x.arcTo(ax, ay, ax + b, ay, rad);
  x.closePath(); x.fill();
}

// ---------------------------------------------------- förlustkurva (3D)
function byggKurva(s) {
  const h = s.stats.nn_forlust_historik || [];
  if (h.length < 2) return;
  const max = Math.max(...h), min = Math.min(...h);
  const spann = (max - min) || 1;
  const punkter = h.map((v, i) => new THREE.Vector3(
    -4 + (8 * i) / (h.length - 1),
    -2.2 + ((max - v) / spann) * 2.4,
    -7.5));
  const kurva = new THREE.CatmullRomCurve3(punkter);
  const rör = new THREE.Mesh(
    new THREE.TubeGeometry(kurva, 60, 0.05, 8, false),
    new THREE.MeshBasicMaterial({ color: 0xff7eb6 }));
  scen.add(rör);
  punkter.forEach((pt, i) => {
    const k = kula(0xff7eb6, 0.14); k.position.copy(pt); scen.add(k);
    const et = textSprite(`epok ${i + 1}: ${h[i].toFixed(2)}`, { storlek: 34, färg: '#ffb3d4' });
    et.position.copy(pt).add(new THREE.Vector3(0, 0.6, 0));
    et.scale.multiplyScalar(0.8);
    scen.add(et);
  });
  const rub = textSprite('NEURAL FÖRLUST PER EPOK (nats)', { storlek: 36, färg: '#ff7eb6' });
  rub.position.set(0, 1.4, -7.5);
  scen.add(rub);
}

// ---------------------------------------------------------------- chatt
const meddelanden = document.getElementById('meddelanden');

function läggTill(text, klass) {
  const d = document.createElement('div');
  d.className = 'm ' + klass;
  d.textContent = text;
  meddelanden.appendChild(d);
  meddelanden.scrollTop = meddelanden.scrollHeight;
  return d;
}

async function skicka(text) {
  text = text.trim();
  if (!text) return;
  läggTill(text, 'jag');
  const skriv = document.createElement('div');
  skriv.className = 'skriver';
  skriv.textContent = 'Svea skriver …';
  meddelanden.appendChild(skriv);
  meddelanden.scrollTop = meddelanden.scrollHeight;
  pulsburst = 2.2;
  try {
    const r = await fetch('/api/chatta', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    const data = await r.json();
    skriv.remove();
    läggTill(data.svar || '…', 'svea');
  } catch (e) {
    skriv.remove();
    läggTill('Något gick fel mot servern: ' + e, 'system');
  }
}

document.getElementById('chattform').addEventListener('submit', e => {
  e.preventDefault();
  const f = document.getElementById('inmatning');
  skicka(f.value);
  f.value = '';
});
document.querySelectorAll('#förslag button').forEach(b =>
  b.addEventListener('click', () => skicka(b.dataset.text)));

// ---------------------------------------------------------------- loop
const klocka = new THREE.Clock();

function animera() {
  requestAnimationFrame(animera);
  const dt = klocka.getDelta();
  const t = klocka.getElapsedTime();

  // noder "andas"
  for (const n of noder) {
    const s = 1 + 0.12 * Math.sin(t * 2 + n.fas);
    n.mesh.scale.setScalar(s);
  }

  // pulser
  const fart = 0.55 * (1 + pulsburst);
  if (pulsburst > 0) pulsburst = Math.max(0, pulsburst - dt);
  for (const p of pulser) {
    if (!p.aktiv) {
      p.vänta -= dt * (1 + pulsburst * 2);
      if (p.vänta <= 0) { skickaPuls(p); p.vänta = 0.4 + Math.random() * 2.5; }
      continue;
    }
    p.t += dt * fart;
    if (p.t >= 1) {
      if (p.stage === 0 && fortsättPuls(p)) continue;
      p.aktiv = false; p.mesh.visible = false;
      p.mesh.material.color.setHex(p.stage === 1 ? 0xffd166 : 0x4ea8ff);
      continue;
    }
    p.mesh.position.lerpVectors(p.a, p.b, p.t);
  }

  // satelliter kretsar långsamt
  satelliter.rotation.y += dt * 0.05;

  kontroller.update();
  renderer.render(scen, kamera);
}

addEventListener('resize', () => {
  kamera.aspect = innerWidth / innerHeight;
  kamera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

// ---------------------------------------------------------------- start
(async () => {
  try {
    status = await hämtaStatus();
    byggBrickor(status);
    byggBars(status);
    byggNät(status);
    byggSatelliter(status);
    byggKurva(status);

    läggTill('Hej! Jag är Svea – en helt egen AI tränad på svenska texter och ordlistor. Skriv normalt på svenska, så pratar vi.', 'svea');

    animera();
    document.getElementById('lastning').classList.add('dold');
  } catch (e) {
    document.getElementById('lastning').textContent =
      'Kunde inte ladda: ' + e;
  }
})();
