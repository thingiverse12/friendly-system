// ================================================================
// Egen inspelning → spelbar nivå
// Tar en film-/ljudfil, plockar ut ljudet (decodeAudioData demuxar
// ljudspåret ur t.ex. skärminspelningar i mp4/webm) och hittar
// anslag (onsets) som blir fallande tutor.
// ================================================================

// kärna: mono-signal (Float32Array) + sample rate → anslagstider
function karnaOnsets(mono, sr) {
  const len = mono.length;
  const hop = 512, win = 1024;
  const frames = Math.max(0, Math.floor((len - win) / hop) + 1);
  if (frames < 8) return [];

  const energi = new Float32Array(frames);
  for (let f = 0; f < frames; f++) {
    let s = 0;
    const o = f * hop;
    for (let i = 0; i < win; i++) { const v = mono[o + i]; s += v * v; }
    energi[f] = Math.sqrt(s / win);
  }

  const flux = new Float32Array(frames);
  let fluxSum = 0;
  for (let f = 1; f < frames; f++) {
    flux[f] = Math.max(0, energi[f] - energi[f - 1]);
    fluxSum += flux[f];
  }
  const fluxMedel = fluxSum / Math.max(1, frames - 1);

  // adaptiv tröskel i ett ±0,35 s fönster
  const w = Math.max(4, Math.round((0.35 * sr) / hop));
  const minGap = Math.round((0.13 * sr) / hop); // 130 ms refraktär
  const onsets = [];
  let last = -minGap;

  for (let f = 2; f < frames; f++) {
    if (f - last < minGap) continue;
    let sum = 0, cnt = 0;
    const a = Math.max(0, f - w), b = Math.min(frames - 1, f + w);
    for (let k = a; k <= b; k++) { sum += flux[k]; cnt++; }
    const mean = sum / cnt;
    let vs = 0;
    for (let k = a; k <= b; k++) { const d = flux[k] - mean; vs += d * d; }
    const std = Math.sqrt(vs / cnt);
    const tröskel = mean + 1.4 * std;
    if (flux[f] > tröskel && flux[f] > fluxMedel * 0.8 && energi[f] > 0.005) {
      onsets.push((f * hop + win / 2) / sr);
      last = f;
    }
  }
  return onsets;
}

// ljusstyrka (zero-crossing rate) per anslag → banor via rang
function tillBanor(mono, sr, tider) {
  const len = mono.length;
  const brigh = tider.map((t) => {
    const s = Math.max(1, Math.floor(t * sr));
    const e = Math.min(len, s + Math.floor(0.045 * sr));
    let zc = 0;
    for (let i = s + 1; i < e; i++) {
      if ((mono[i - 1] < 0) !== (mono[i] < 0)) zc++;
    }
    return zc / Math.max(1, e - s);
  });
  const ordning = brigh.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]);
  const banor = new Array(tider.length);
  ordning.forEach(([v, i], rang) => {
    banor[i] = Math.min(3, Math.floor((rang / Math.max(1, ordning.length - 1)) * 3.999));
  });
  // skydda mot att en bana blir helt tom: fyll på cirkulärt
  const antal = [0, 0, 0, 0];
  banor.forEach((b) => antal[b]++);
  if (antal.some((a) => a === 0)) {
    banor.forEach((b, i) => { if (antal[b] === 0) banor[i] = i % 4; });
  }
  return banor;
}

// BPM-estimat av intervallen (veckas in till 70–180)
function uppskattaBpm(tider) {
  if (tider.length < 4) return 120;
  const d = [];
  for (let i = 1; i < tider.length; i++) {
    const dt = tider[i] - tider[i - 1];
    if (dt >= 0.15 && dt <= 2.0) d.push(dt);
  }
  if (!d.length) return 120;
  d.sort((a, b) => a - b);
  const med = d[Math.floor(d.length / 2)];
  let bpm = 60 / med;
  while (bpm < 70) bpm *= 2;
  while (bpm > 180) bpm /= 2;
  return Math.round(bpm);
}

function nivaFranTathet(tider) {
  if (tider.length < 2) return "lätt";
  const längd = tider[tider.length - 1] - tider[0];
  if (längd <= 0) return "lätt";
  const nps = tider.length / längd;
  return nps < 2.2 ? "lätt" : nps < 4.3 ? "medel" : "svår";
}

function monoAv(buffer) {
  const len = buffer.length;
  const ch = buffer.numberOfChannels;
  const mono = new Float32Array(len);
  for (let c = 0; c < ch; c++) {
    const d = buffer.getChannelData(c);
    for (let i = 0; i < len; i++) mono[i] += d[i] / ch;
  }
  return mono;
}

// bygg ett låtobjekt från en AudioBuffer (klart att spela)
function byggEgenLat(titel, buffer, filnamn) {
  const mono = monoAv(buffer);
  const tider = karnaOnsets(mono, buffer.sampleRate);
  if (tider.length < 3) return null;
  const banor = tillBanor(mono, buffer.sampleRate, tider);
  const bpm = uppskattaBpm(tider);
  const svårighet = nivaFranTathet(tider);
  return {
    id: "egen-" + (crypto.randomUUID ? crypto.randomUUID() : Date.now() + "-" + Math.random().toString(36).slice(2)),
    titel: titel,
    artist: "Din inspelning",
    bpm, svårighet,
    egen: true,
    repetera: 1,
    tider,            // sekunder (ej kvartsteg)
    banor,            // 0–3 per not
    buffer,           // AudioBuffer (spelas under spelet)
    filnamn: filnamn || null,
  };
}

async function decodeaFil(file) {
  ljudStarta();
  const ab = await file.arrayBuffer();
  return await new Promise((res, rej) => {
    const p = ljudCtx.decodeAudioData(ab, res, rej);
    if (p && p.then) p.then(res, rej);
  });
}
