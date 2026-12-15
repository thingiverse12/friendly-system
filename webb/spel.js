// ================================================================
// Magiska Rutor – 2D-rytmspel i Magic Tiles 3-stilen
// Fyra banor (D F J K), fallande tutor, kombo, hälsor, stjärnor
// ================================================================

const nycklar = { d: 0, f: 1, j: 2, k: 3 };
const pilnycklar = { ArrowLeft: 0, ArrowDown: 1, ArrowUp: 2, ArrowRight: 3 };
const HASTIGHETER = { langsam: 0.85, normal: 1, snabb: 1.15 };
const LEDTID = { lätt: 2.0, medel: 1.7, svår: 1.45 }; // sekunder från start till linje
const BANA_FARGER = ["#8ecdf7", "#a9b8fb", "#d3aef8", "#f7aec6"];
const PERFECT = 0.075, GOD = 0.17, MISS_GRACE = 0.24;

// ---------- speltillstånd ----------
let tillstand = "meny";          // meny | intro | spelar | resultat
let nuvarandeLat = null;
let banor = [];                  // {beat, midi, bana, tid, status} status 0=ny 1=träff 2=miss
let secPerBeat = 0.5, pxPerSec = 340, tileH = 84;
let t0 = 0, gomTid = 0;
let poäng = 0, combo = 0, maksCombo = 0, hjärtan = 3;
let perf = 0, goda = 0, missade = 0, felTryck = 0;
let stjärnor = 0, klar = false, spelKlar = false;
let hastighetNyckel = las("mr-hastighet", "normal");

// ---------- canvas ----------
const canvas = document.getElementById("spel");
const ctx = canvas.getContext("2d");
let W = 0, H = 0, hitY = 0, dpr = 1;

function storlek() {
  dpr = Math.min(2, window.devicePixelRatio || 1);
  W = window.innerWidth; H = window.innerHeight;
  canvas.width = W * dpr; canvas.height = H * dpr;
  canvas.style.width = W + "px"; canvas.style.height = H + "px";
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  hitY = H * 0.84;
  tileH = Math.max(62, Math.min(100, H * 0.105));
}
window.addEventListener("resize", storlek);
storlek();

// ---------- snöflingor (bakgrund) ----------
const snö = [];
for (let i = 0; i < 42; i++) {
  snö.push({
    x: Math.random(), y: Math.random(), r: 1 + Math.random() * 3.2,
    v: 0.02 + Math.random() * 0.05, sväng: Math.random() * Math.PI * 2,
  });
}
function ritaSnö(dt) {
  ctx.fillStyle = "rgba(255,255,255,0.75)";
  for (const s of snö) {
    s.y += s.v * dt; s.sväng += dt * 1.4;
    if (s.y > 1.02) { s.y = -0.03; s.x = Math.random(); }
    const x = (s.x + Math.sin(s.sväng) * 0.012) * W;
    ctx.globalAlpha = 0.35 + s.r * 0.15;
    ctx.beginPath();
    ctx.arc(x, s.y * H, s.r, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
}

// ---------- effekter ----------
let effekter = [];   // {typ:'text'|'ring', x, y, t, txt, farg}
let banaBlixt = [0, 0, 0, 0];

function läggText(x, y, txt, farg) {
  effekter.push({ typ: "text", x, y, t: 0, txt, farg });
}
function läggRing(x, y, farg) {
  effekter.push({ typ: "ring", x, y, t: 0, farg });
}

// ---------- localStorage ----------
function las(nyckel, std) {
  try { const v = localStorage.getItem(nyckel); return v === null ? std : v; }
  catch { return std; }
}
function satt(nyckel, v) { try { localStorage.setItem(nyckel, v); } catch {} }
function laddaRekord(id) {
  const r = las("mr-rekord-" + id, "");
  if (!r) return { poang: 0, stjarnor: 0 };
  const [p, s] = r.split(":");
  return { poang: +p || 0, stjarnor: +s || 0 };
}
function sparaRekord(id, p, s) {
  const gamla = laddaRekord(id);
  const nytt = { poang: Math.max(p, gamla.poang), stjarnor: Math.max(s, gamla.stjarnor) };
  satt("mr-rekord-" + id, nytt.poang + ":" + nytt.stjarnor);
  return nytt.poang > gamla.poang;
}

// ================================================================
// MENY
// ================================================================
const menyEl = document.getElementById("meny");
const latabrutEl = document.getElementById("latabrut");

function skapaKort(lat) {
  const rekord = laddaRekord(lat.id);
  const kort = document.createElement("button");
  kort.className = "lakort";
  const stjärnText = "★".repeat(rekord.stjarnor) + "☆".repeat(4 - rekord.stjarnor);
  const ikon = lat.egen ? "🎬" : "🎵";
  kort.innerHTML = `
      <span class="litmap">${ikon}</span>
      <span class="latinfo">
        <span class="latnamn">${lat.titel}</span>
        <span class="latart">${lat.artist}</span>
        <span class="metarad">
          <span class="märke märke-${lat.svårighet}">${lat.svårighet.toUpperCase()}</span>
          <span class="bpm">${lat.bpm} BPM</span>
          <span class="stjarnor">${stjärnText}</span>
        </span>
      </span>
      <span class="rekord">${rekord.poang > 0 ? rekord.poang.toLocaleString("sv-SE") : "—"}</span>`;
  kort.addEventListener("click", () => { klickLjud(); startaSpel(lat); });
  return kort;
}

function byggMeny() {
  latabrutEl.innerHTML = "";
  for (const lat of LATAR) latabrutEl.appendChild(skapaKort(lat));
}

// ---------- egna inspelningar (session + bibliotek) ----------
const EGENA = [];
const egnaBlock = document.getElementById("egnaBlock");
const egnaRutEl = document.getElementById("egnaLatabrut");

function byggEgna() {
  egnaRutEl.innerHTML = "";
  for (const lat of EGENA) egnaRutEl.appendChild(skapaKort(lat));
  egnaBlock.classList.toggle("gömd", EGENA.length === 0);
}

// hastighetsval
const hastighetEl = document.getElementById("hastighet");
function uppdateraHastighet() {
  for (const knapp of hastighetEl.querySelectorAll("button")) {
    knapp.classList.toggle("vald", knapp.dataset.h === hastighetNyckel);
  }
}
hastighetEl.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  hastighetNyckel = b.dataset.h;
  satt("mr-hastighet", hastighetNyckel);
  klickLjud();
  uppdateraHastighet();
});

// ================================================================
// IMPORT AV SKÄRMINSPELNING / LJUDFIL → spelbar nivå
// ================================================================
const importKnapp = document.getElementById("importKnapp");
const filValjare = document.getElementById("filValjare");
const importModal = document.getElementById("importModal");
const importText = document.getElementById("importText");
const importFel = document.getElementById("importFel");
const importSpela = document.getElementById("importSpela");
const importSpara = document.getElementById("importSpara");
let vantarSparning = null; // {lat, fil} väntar på inloggning

let toastTimer = null;
function toast(txt) {
  const el = document.getElementById("toast");
  el.textContent = txt;
  el.classList.add("visa");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("visa"), 2800);
}

function visaImport(text) {
  importText.textContent = text;
  importFel.classList.add("gömd");
  importSpela.classList.add("gömd");
  importSpara.classList.add("gömd");
  importModal.classList.remove("gömd");
}
function importKlar(lat, fil) {
  importText.innerHTML = `Hittade <b>${lat.tider.length}</b> noter i “${lat.titel}” – ${lat.bpm} BPM, ${lat.svårighet}.`;
  importSpela.classList.remove("gömd");
  importSpara.classList.remove("gömd");
  importSpela.onclick = () => { klickLjud(); importModal.classList.add("gömd"); startaSpel(lat); };
  importSpara.onclick = () => { klickLjud(); sparaEllerLoggaIn(lat, fil); };
}
function importFelText(txt) {
  importText.textContent = "Det gick inte den här gången.";
  importFel.textContent = txt;
  importFel.classList.remove("gömd");
  importSpela.classList.add("gömd");
  importSpara.classList.add("gömd");
}

document.getElementById("importStang").addEventListener("click", () => {
  klickLjud();
  importModal.classList.add("gömd");
});

importKnapp.addEventListener("click", () => { klickLjud(); filValjare.click(); });
filValjare.addEventListener("change", async () => {
  const fil = filValjare.files[0];
  filValjare.value = "";
  if (!fil) return;
  await importeraFil(fil);
});

async function importeraFil(fil) {
  visaImport("Kodar upp ljudet ur filen …");
  try {
    const buffer = await decodeaFil(fil);
    visaImport("Letar efter takten …");
    await new Promise((r) => setTimeout(r, 40));
    const namn = fil.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim() || "Min inspelning";
    const lat = byggEgenLat(namn, buffer, fil.name);
    if (!lat) { importFelText("Hittade inget ljud att spela i filen. Prova en film eller ett ljudspår."); return; }
    EGENA.push(lat);
    byggEgna();
    importKlar(lat, fil);
  } catch (e) {
    importFelText("Kunde inte läsa filen: " + (e.message || e));
  }
}

async function sparaEllerLoggaIn(lat, fil) {
  if (!kontoAnvandare()) {
    vantarSparning = { lat, fil };
    importModal.classList.add("gömd");
    visaKonto();
    toast("Logga in för att spara låten i ditt bibliotek");
    return;
  }
  await sparaNu(lat, fil);
}

async function sparaNu(lat, fil) {
  try {
    toast("Laddar upp till ditt bibliotek …");
    await bibliotekSpara(lat, fil);
    byggEgna();
    toast("Sparat! Låten finns nu i “Dina inspelningar”.");
  } catch (e) {
    toast("Kunde inte spara: " + (e.message || e));
  }
}

// ================================================================
// KONTO (Supabase): skapa konto, logga in/ut, hämta bibliotek
// ================================================================
const kontoKnapp = document.getElementById("kontoKnapp");
const kontoModal = document.getElementById("kontoModal");
const kontoInloggad = document.getElementById("kontoInloggad");
const kontoForm = document.getElementById("kontoForm");
const kontoEpost = document.getElementById("kontoEpost");
const kontoLosenord = document.getElementById("kontoLosenord");
const kontoFel = document.getElementById("kontoFel");

function uppdateraKontoChip() {
  const anv = kontoAnvandare();
  kontoKnapp.textContent = anv ? "👤 " + (anv.email || "").split("@")[0] : "👤 Logga in";
}

function visaKonto() {
  const anv = kontoAnvandare();
  kontoInloggad.classList.toggle("gömd", !anv);
  kontoForm.classList.toggle("gömd", !!anv);
  kontoFel.classList.add("gömd");
  if (anv) document.getElementById("kontoEpostVisa").textContent = anv.email || "";
  kontoModal.classList.remove("gömd");
}
function doljKonto() { kontoModal.classList.add("gömd"); }

kontoKnapp.addEventListener("click", () => { klickLjud(); visaKonto(); });
document.getElementById("kontoStang1").addEventListener("click", () => { klickLjud(); doljKonto(); });
document.getElementById("kontoStang2").addEventListener("click", () => { klickLjud(); doljKonto(); });

function kontoFelText(txt) {
  kontoFel.textContent = txt;
  kontoFel.classList.remove("gömd");
}

async function kontoForsok(skapa) {
  const epost = kontoEpost.value.trim();
  const losen = kontoLosenord.value;
  if (!epost.includes("@")) { kontoFelText("Skriv en giltig e-postadress"); return; }
  if (losen.length < 6) { kontoFelText("Lösenordet behöver minst 6 tecken"); return; }
  kontoFel.classList.add("gömd");
  try {
    if (skapa) await kontoSkapa(epost, losen);
    else await kontoLoggaIn(epost, losen);
    await kontoEfterInloggning(skapa ? "Konto skapat – välkommen!" : "Inloggad!");
  } catch (e) {
    kontoFelText(e.message || "Något gick fel");
  }
}
document.getElementById("kontoLoggaIn").addEventListener("click", () => { klickLjud(); kontoForsok(false); });
document.getElementById("kontoSkapa").addEventListener("click", () => { klickLjud(); kontoForsok(true); });
document.getElementById("kontoUt").addEventListener("click", async () => {
  klickLjud();
  await kontoLoggaUt();
  for (let i = EGENA.length - 1; i >= 0; i--) if (EGENA[i].fjarran) EGENA.splice(i, 1);
  byggEgna();
  uppdateraKontoChip();
  doljKonto();
  toast("Utloggad");
});

async function kontoEfterInloggning(meddelande) {
  doljKonto();
  uppdateraKontoChip();
  toast(meddelande + " " + (kontoAnvandare().email || ""));
  if (vantarSparning) {
    const { lat, fil } = vantarSparning;
    vantarSparning = null;
    await sparaNu(lat, fil);
  }
  await laddaBibliotek();
}

async function laddaBibliotek() {
  if (!kontoAnvandare()) return;
  try {
    const nya = await bibliotekHamta();
    for (let i = EGENA.length - 1; i >= 0; i--) if (EGENA[i].fjarran) EGENA.splice(i, 1);
    EGENA.unshift(...nya);
    byggEgna();
    if (nya.length) toast(nya.length + " sparad" + (nya.length > 1 ? "e låtar" : " låt") + " i ditt bibliotek");
  } catch (e) {
    toast("Kunde inte hämta biblioteket: " + (e.message || e));
  }
}

// ================================================================
// SPELUPPLÄGG
// ================================================================
function startaSpel(lat) {
  nuvarandeLat = lat;
  ljudStoppa();
  const hastighet = HASTIGHETER[hastighetNyckel];
  banor = byggBanor(lat).map((n) => ({
    ...n,
    tid: lat.egen ? n.beat / hastighet : n.beat * (60 / (lat.bpm * hastighet)),
    status: 0,
  }));
  secPerBeat = lat.egen ? 0.5 / hastighet : 60 / (lat.bpm * hastighet);
  pxPerSec = hitY / LEDTID[lat.svårighet];
  poäng = 0; combo = 0; maksCombo = 0; hjärtan = 3;
  perf = 0; goda = 0; missade = 0; felTryck = 0;
  stjärnor = 0; klar = false; spelKlar = false;
  effekter = [];
  t0 = 0;
  document.getElementById("lantitel").textContent = lat.titel;
  menyEl.classList.add("gömd");
  document.getElementById("resultat").classList.add("gömd");
  document.getElementById("hud").classList.remove("gömd");

  if (las("mr-tutorial", "0") === "0") {
    document.getElementById("tutorial").classList.remove("gömd");
    tillstand = "tutorial";
  } else {
    tillstand = "intro";
  }
  uppdateraHud();
}

function stangTutorial() {
  satt("mr-tutorial", "1");
  document.getElementById("tutorial").classList.add("gömd");
  klickLjud();
  tillstand = "intro";
}

function tillMeny() {
  ljudStoppa();
  tillstand = "meny";
  document.getElementById("hud").classList.add("gömd");
  document.getElementById("resultat").classList.add("gömd");
  document.getElementById("tutorial").classList.add("gömd");
  menyEl.classList.remove("gömd");
  byggMeny();
}

// ---------- träfflogik ----------
function träff(lane) {
  const nu = (performance.now() - t0) / 1000;
  let bäst = null, bästDt = 1e9;
  for (const n of banor) {
    if (n.status !== 0 || n.bana !== lane) continue;
    const dt = Math.abs(n.tid - nu);
    if (dt < bästDt) { bästDt = dt; bäst = n; }
    if (n.tid - nu > 0.4) break;
  }
  if (!bäst || bästDt > MISS_GRACE) return false;

  const dt = Math.abs(bäst.tid - nu);
  const perfekt = dt <= PERFECT;
  bäst.status = 1;
  perfekt ? perf++ : goda++;
  combo++;
  maksCombo = Math.max(maksCombo, combo);
  const bonus = Math.min(combo, 50) * 2;
  const vinst = (perfekt ? 100 : 60) + bonus;
  poäng += vinst;

  const banaBredd = W / 4;
  const x = bäst.bana * banaBredd + banaBredd / 2;
  läggText(x, hitY - tileH * 0.7, perfekt ? `PERFECT +${vinst}` : `BRA +${vinst}`,
    perfekt ? "#ffe27a" : "#a8f0c6");
  läggRing(x, hitY, perfekt ? "#ffe27a" : "#ffffff");
  banaBlixt[bäst.bana] = 0.22;

  ton(bäst.midi, { dur: secPerBeat * 2.2, vol: (nuvarandeLat && nuvarandeLat.egen) ? 0.32 : 0.85 });
  if (combo === 10 || combo === 25 || combo === 50) stjarnaLjud();
  return true;
}

function missaNotis(n) {
  n.status = 2;
  missade++;
  combo = 0;
  hjärtan--;
  missLjud();
  const banaBredd = W / 4;
  läggText(n.bana * banaBredd + banaBredd / 2, hitY - tileH * 0.6, "MISS", "#ff8fa3");
  if (hjärtan <= 0) slutSpel(false);
}

function ratTryck(lane) {
  felTryck++;
  combo = 0;
  felTryckLjud();
  banaBlixt[lane] = -0.25; // negativ = röd blixt
}

function kontrollaStjärnor() {
  const prog = (perf + goda + missade) / banor.length;
  const antal = prog >= 0.999 ? 4 : prog >= 0.75 ? 3 : prog >= 0.5 ? 2 : prog >= 0.25 ? 1 : 0;
  if (antal > stjärnor) {
    stjärnor = antal;
    stjarnaLjud();
    const star = document.getElementById("stjarnaPopup");
    star.textContent = "⭐".repeat(stjärnor);
    star.classList.remove("gömd");
    star.classList.remove("visa");
    void star.offsetWidth;
    star.classList.add("visa");
    setTimeout(() => star.classList.add("gömd"), 900);
  }
}

function slutSpel(vinnare) {
  if (klar) return;
  klar = true;
  ljudStoppa();
  tillstand = "resultat";
  spelKlar = vinnare;
  if (vinnare) kontrollaStjärnor();

  const nyttRekord = sparaRekord(nuvarandeLat.id, poäng, stjärnor);
  const totalt = perf + goda + missade;
  const träffsäkerhet = totalt ? Math.round(((perf + goda) / totalt) * 100) : 0;

  document.getElementById("resTitel").textContent =
    vinnare ? "Bra spelat! 🎉" : "Spelet slut 💔";
  document.getElementById("resStjarnor").innerHTML =
    `<span class="stor stj-på">${"⭐".repeat(stjärnor)}</span><span class="stor stj-av">${"☆".repeat(4 - stjärnor)}</span>`;
  document.getElementById("resPoang").textContent = poäng.toLocaleString("sv-SE");
  document.getElementById("resTräff").textContent = träffsäkerhet + "%";
  document.getElementById("resKombo").textContent = "×" + maksCombo;
  document.getElementById("resRekord").innerHTML = nyttRekord
    ? `<span class="nytt">NYTT REKORD!</span>` : `Rekord: ${laddaRekord(nuvarandeLat.id).poang.toLocaleString("sv-SE")}`;
  document.getElementById("resultat").classList.remove("gömd");
  if (vinnare) { ton(72, { dur: 0.3, vol: 0.6 }); ton(76, { dur: 0.3, vol: 0.6, fördröj: 0.15 }); ton(79, { dur: 0.6, vol: 0.6, fördröj: 0.3 }); }
}

// ================================================================
// HUD
// ================================================================
const hudPoang = document.getElementById("poang");
const hudKombo = document.getElementById("kombo");
const hudHjartan = document.getElementById("hjartan");
const hudFramsteg = document.getElementById("framsteg");
const hudStjarnor = document.querySelectorAll("#progress .pstj");

function uppdateraHud() {
  hudPoang.textContent = poäng.toLocaleString("sv-SE");
  hudKombo.textContent = combo >= 2 ? "KOMBO ×" + combo : "";
  hudHjartan.textContent = "❤".repeat(Math.max(0, hjärtan)) + "🖤".repeat(Math.max(0, 3 - hjärtan));
  const prog = banor.length ? (perf + goda + missade) / banor.length : 0;
  hudFramsteg.style.width = (prog * 100).toFixed(1) + "%";
  const gränser = [0.25, 0.5, 0.75, 1];
  hudStjarnor.forEach((s, i) => s.classList.toggle("tänd", prog >= gränser[i] - 0.0001));
}

// ================================================================
// INPUT
// ================================================================
window.addEventListener("keydown", (e) => {
  if (e.repeat) return;
  let lane = undefined;
  if (e.key in nycklar) lane = nycklar[e.key];
  else if (e.key in pilnycklar) lane = pilnycklar[e.key];
  if (lane === undefined) return;
  e.preventDefault();
  tryck(lane);
});

canvas.addEventListener("pointerdown", (e) => {
  if (tillstand !== "intro" && tillstand !== "spelar") return;
  const lane = Math.min(3, Math.max(0, Math.floor((e.clientX / W) * 4)));
  tryck(lane);
});

function tryck(lane) {
  ljudStarta();
  if (tillstand === "intro") {
    if (lane === banor[0].bana) {
      t0 = performance.now();
      banor[0].status = 1;
      perf++;
      poäng = 100;
      combo = 1;
      ton(banor[0].midi, { dur: secPerBeat * 2, vol: 0.85 });
      banaBlixt[lane] = 0.22;
      läggText(lane * (W / 4) + W / 8, hitY - tileH * 0.7, "START +100", "#ffe27a");
      tillstand = "spelar";
      if (nuvarandeLat.egen) ljudSpelaBuffer(nuvarandeLat.buffer, HASTIGHETER[hastighetNyckel]);
    } else {
      ratTryck(lane);
    }
    return;
  }
  if (tillstand !== "spelar") return;
  if (!träff(lane)) ratTryck(lane);
}

document.getElementById("tillbaka").addEventListener("click", () => { klickLjud(); tillMeny(); });
document.getElementById("tutOk").addEventListener("click", stangTutorial);
document.getElementById("resIgen").addEventListener("click", () => { klickLjud(); startaSpel(nuvarandeLat); });
document.getElementById("resMeny").addEventListener("click", () => { klickLjud(); tillMeny(); });

// pausa tiden när fönstret göms (och ljudet med)
document.addEventListener("visibilitychange", () => {
  if (document.hidden && tillstand === "spelar") {
    gomTid = performance.now();
    ljudPausa();
  } else if (gomTid && tillstand === "spelar") {
    t0 += performance.now() - gomTid;
    gomTid = 0;
    ljudFortsatt();
  }
});

// ================================================================
// UPPDATERING + RITNING
// ================================================================
function uppdatera(dt) {
  // snö alltid
  // effekter
  for (const f of effekter) f.t += dt;
  effekter = effekter.filter((f) => f.t < 1);
  for (let i = 0; i < 4; i++) {
    if (banaBlixt[i] > 0) banaBlixt[i] = Math.max(0, banaBlixt[i] - dt);
    if (banaBlixt[i] < 0) banaBlixt[i] = Math.min(0, banaBlixt[i] + dt);
  }

  if (tillstand !== "spelar" || klar) return;
  const nu = (performance.now() - t0) / 1000;
  for (const n of banor) {
    if (klar) break;
    if (n.status === 0 && nu - n.tid > MISS_GRACE) missaNotis(n);
  }
  if (!klar && banor.every((n) => n.status !== 0)) slutSpel(true);
  uppdateraHud();
}

function rundatRektangel(x, y, w, h, r) {
  ctx.beginPath();
  if (ctx.roundRect) { ctx.roundRect(x, y, w, h, r); return; }
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function ritaBakgrund() {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, "#31346f");
  g.addColorStop(0.55, "#4b3f93");
  g.addColorStop(1, "#7458c6");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
}

function ritaBanor() {
  const bw = W / 4;
  // kolumner
  for (let i = 0; i < 4; i++) {
    if (banaBlixt[i] !== 0) {
      ctx.fillStyle = banaBlixt[i] > 0
        ? `rgba(255,255,255,${banaBlixt[i] * 0.9})`
        : `rgba(255,70,100,${-banaBlixt[i] * 1.1})`;
      ctx.fillRect(i * bw, 0, bw, H);
    }
    if (i > 0) {
      ctx.strokeStyle = "rgba(255,255,255,0.10)";
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(i * bw, 0); ctx.lineTo(i * bw, H); ctx.stroke();
    }
  }
  // träfflinje
  const lg = ctx.createLinearGradient(0, hitY - 18, 0, hitY + 18);
  lg.addColorStop(0, "rgba(255,255,255,0)");
  lg.addColorStop(0.5, "rgba(255,255,255,0.85)");
  lg.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = lg;
  ctx.fillRect(0, hitY - 18, W, 36);
  // tangentbokstäver
  ctx.font = "700 20px system-ui, sans-serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ["D", "F", "J", "K"].forEach((k, i) => {
    ctx.fillStyle = "rgba(255,255,255,0.55)";
    ctx.fillText(k, i * bw + bw / 2, hitY + tileH * 0.78);
  });
}

function ritaRuta(x, y, bana, opts = {}) {
  const bw = W / 4;
  const tw = bw * 0.84;
  const tx = bana * bw + (bw - tw) / 2;
  const h = opts.h || tileH;
  ctx.save();
  if (opts.skala) {
    const cx = tx + tw / 2, cy = y + h / 2;
    ctx.translate(cx, cy); ctx.scale(opts.skala, opts.skala); ctx.translate(-cx, -cy);
  }
  ctx.shadowColor = "rgba(0,0,0,0.35)";
  ctx.shadowBlur = 12; ctx.shadowOffsetY = 5;
  rundatRektangel(tx, y, tw, h, 14);
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  g.addColorStop(0, BANA_FARGER[bana]);
  g.addColorStop(1, ljustare(BANA_FARGER[bana], 0.25));
  ctx.fillStyle = opts.farg || g;
  ctx.fill();
  ctx.shadowColor = "transparent";
  ctx.lineWidth = 3;
  ctx.strokeStyle = "rgba(255,255,255,0.75)";
  ctx.stroke();
  ctx.restore();
  return { tx, tw };
}

function ljustare(hex, m) {
  const n = parseInt(hex.slice(1), 16);
  const r = Math.min(255, Math.round((n >> 16) + 255 * m));
  const gg = Math.min(255, Math.round(((n >> 8) & 255) + 255 * m));
  const b = Math.min(255, Math.round((n & 255) + 255 * m));
  return `rgb(${r},${gg},${b})`;
}

function ritaNoter() {
  const nu = (performance.now() - t0) / 1000;
  for (const n of banor) {
    if (n.status !== 0) continue;
    const y = hitY - (n.tid - nu) * pxPerSec;
    if (y < -tileH * 1.5 || y > H + tileH) continue;
    ritaRuta(0, y - tileH / 2, n.bana);
  }
}

function ritaStart() {
  const pulsering = 1 + Math.sin(performance.now() / 220) * 0.05;
  const { tx, tw } = ritaRuta(0, hitY - tileH / 2, banor[0].bana, { skala: pulsering });
  ctx.fillStyle = "#2b2350";
  ctx.font = "900 26px system-ui, sans-serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText("START", tx + tw / 2, hitY);
  ctx.font = "30px system-ui, sans-serif";
  ctx.fillText("🎅", tx + tw / 2, hitY - tileH * 0.72);
  // instruktion
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.font = "700 22px system-ui, sans-serif";
  ctx.fillText("Tryck på START-rutan (eller tangenten under)!", W / 2, hitY - tileH * 2.1);
}

function ritaEffekter(dt) {
  for (const f of effekter) {
    const p = f.t;
    if (f.typ === "text") {
      ctx.globalAlpha = 1 - p;
      ctx.fillStyle = f.farg;
      ctx.font = "900 26px system-ui, sans-serif";
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(f.txt, f.x, f.y - p * 60);
    } else {
      ctx.globalAlpha = (1 - p) * 0.9;
      ctx.strokeStyle = f.farg;
      ctx.lineWidth = 5 * (1 - p);
      ctx.beginPath();
      ctx.arc(f.x, f.y, 30 + p * 90, 0, Math.PI * 2);
      ctx.stroke();
    }
  }
  ctx.globalAlpha = 1;
}

let sistaRita = performance.now();
function spella() {
  const nu = performance.now();
  const dt = Math.min(0.05, (nu - sistaRita) / 1000);
  sistaRita = nu;

  uppdatera(dt);

  ritaBakgrund();
  ritaSnö(dt);
  if ((tillstand === "intro" || tillstand === "spelar") && banor.length) {
    ritaBanor();
    if (tillstand === "intro") ritaStart();
    else ritaNoter();
  }
  ritaEffekter(dt);

  requestAnimationFrame(spella);
}

// ================================================================
// START
// ================================================================
byggMeny();
uppdateraHastighet();
sessionLasa();
uppdateraKontoChip();
if (kontoAnvandare()) laddaBibliotek();
requestAnimationFrame(spella);
