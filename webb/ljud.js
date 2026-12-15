// ================================================================
// Ljud – syntheserat pianoljud via Web Audio (inga ljudfiler)
// ================================================================

let ljudCtx = null;
let ljudMaster = null;

function ljudStarta() {
  if (!ljudCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ljudCtx = new AC();
    ljudMaster = ljudCtx.createGain();
    ljudMaster.gain.value = 0.5;
    ljudMaster.connect(ljudCtx.destination);
  }
  if (ljudCtx.state === "suspended") ljudCtx.resume();
}

function ton(midi, opt = {}) {
  if (!ljudCtx) return;
  const dur = opt.dur ?? 0.5;
  const vol = opt.vol ?? 0.9;
  const t = ljudCtx.currentTime + (opt.fördröj || 0);
  const f = 440 * Math.pow(2, (midi - 69) / 12);

  const g = ljudCtx.createGain();
  g.gain.setValueAtTime(0.0001, t);
  g.gain.linearRampToValueAtTime(vol, t + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);

  const lp = ljudCtx.createBiquadFilter();
  lp.type = "lowpass";
  lp.frequency.setValueAtTime(5200, t);
  lp.frequency.exponentialRampToValueAtTime(1400, t + dur);
  lp.connect(g);
  g.connect(ljudMaster);

  const harmoniska = [
    { typ: "triangle", f, vol: 1.0 },
    { typ: "sine", f: f * 2, vol: 0.45 },
    { typ: "sine", f: f * 3, vol: 0.16 },
    { typ: "sine", f: f * 4.02, vol: 0.07 },
  ];
  for (const h of harmoniska) {
    const os = ljudCtx.createOscillator();
    os.type = h.typ;
    os.frequency.value = h.f;
    const og = ljudCtx.createGain();
    og.gain.value = h.vol;
    os.connect(og);
    og.connect(lp);
    os.start(t);
    os.stop(t + dur + 0.1);
  }
}

// miss/trasigt ljud
function missLjud() {
  if (!ljudCtx) return;
  const t = ljudCtx.currentTime;
  const os = ljudCtx.createOscillator();
  os.type = "square";
  os.frequency.setValueAtTime(160, t);
  os.frequency.exponentialRampToValueAtTime(60, t + 0.18);
  const g = ljudCtx.createGain();
  g.gain.setValueAtTime(0.28, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.2);
  os.connect(g);
  g.connect(ljudMaster);
  os.start(t);
  os.stop(t + 0.25);
}

// fel tryck (tom bana)
function felTryckLjud() {
  if (!ljudCtx) return;
  const t = ljudCtx.currentTime;
  const os = ljudCtx.createOscillator();
  os.type = "sawtooth";
  os.frequency.setValueAtTime(110, t);
  const g = ljudCtx.createGain();
  g.gain.setValueAtTime(0.16, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
  os.connect(g);
  g.connect(ljudMaster);
  os.start(t);
  os.stop(t + 0.12);
}

// klick i menyer
function klickLjud() {
  if (!ljudCtx) return;
  ton(84, { dur: 0.08, vol: 0.25 });
}

// segerfanfar vid stjärna
function stjarnaLjud() {
  if (!ljudCtx) return;
  ton(76, { dur: 0.25, vol: 0.5, fördröj: 0 });
  ton(80, { dur: 0.25, vol: 0.5, fördröj: 0.09 });
  ton(83, { dur: 0.4, vol: 0.55, fördröj: 0.18 });
}

// ---------- helspela en inspelning under spelet ----------
let ljudKalla = null;

function ljudSpelaBuffer(buffer, hastighet) {
  if (!ljudCtx || !buffer) return;
  ljudStoppa();
  const src = ljudCtx.createBufferSource();
  src.buffer = buffer;
  src.playbackRate.value = hastighet || 1;
  src.connect(ljudMaster);
  src.start();
  ljudKalla = src;
}

function ljudStoppa() {
  if (ljudKalla) {
    try { ljudKalla.stop(); } catch {}
    try { ljudKalla.disconnect(); } catch {}
    ljudKalla = null;
  }
}

function ljudPausa() { if (ljudCtx && ljudCtx.state === "running") ljudCtx.suspend().catch(() => {}); }
function ljudFortsatt() { if (ljudCtx && ljudCtx.state === "suspended") ljudCtx.resume().catch(() => {}); }
