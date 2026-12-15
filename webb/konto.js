// ================================================================
// Konto – inloggning + eget ljudbibliotek via Supabase
// (GoTrue-auth, PostgREST-tabellen egna_latar, Storage-bucket egna-ljud)
// ================================================================

const SB_URL = "https://cjtcgwjqczvrdrhzowho.supabase.co";
const SB_KEY = "sb_publishable_bXu0pVAHnkyECWCWIUlDyg_TbAJcrK7";

let kontoSession = null; // {access_token, refresh_token, expires_at, user}

function sessionSpara() {
  try {
    if (kontoSession) localStorage.setItem("mr-session", JSON.stringify(kontoSession));
    else localStorage.removeItem("mr-session");
  } catch {}
}
function sessionLasa() {
  try {
    const r = localStorage.getItem("mr-session");
    kontoSession = r ? JSON.parse(r) : null;
  } catch { kontoSession = null; }
}

function sessionGiltig() {
  return !!(kontoSession && kontoSession.access_token &&
    (!kontoSession.expires_at || kontoSession.expires_at > Date.now() + 60000));
}

async function sessionUppdatera(r) {
  kontoSession = {
    access_token: r.access_token,
    refresh_token: r.refresh_token,
    expires_at: r.expires_in ? Date.now() + r.expires_in * 1000 : null,
    user: r.user || (kontoSession && kontoSession.user) || null,
  };
  sessionSpara();
}

async function sessionFarsk() {
  if (sessionGiltig()) return true;
  if (!kontoSession || !kontoSession.refresh_token) return false;
  try {
    const r = await fetch(SB_URL + "/auth/v1/token?grant_type=refresh_token", {
      method: "POST",
      headers: { "Content-Type": "application/json", apikey: SB_KEY },
      body: JSON.stringify({ refresh_token: kontoSession.refresh_token }),
    });
    if (!r.ok) { kontoSession = null; sessionSpara(); return false; }
    await sessionUppdatera(await r.json());
    return true;
  } catch { return false; }
}

async function kontoSkapa(email, losenord) {
  const r = await fetch(SB_URL + "/auth/v1/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: SB_KEY },
    body: JSON.stringify({ email, password: losenord }),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error_description || data.msg || data.message || "Kunde inte skapa kontot");
  if (data.access_token) await sessionUppdatera(data);
  else if (data.user && !data.access_token) throw new Error("Kontot skapades – prova att logga in");
  return kontoSession;
}

async function kontoLoggaIn(email, losenord) {
  const r = await fetch(SB_URL + "/auth/v1/token?grant_type=password", {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: SB_KEY },
    body: JSON.stringify({ email, password: losenord }),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error_description || data.msg || "Fel e-post eller lösenord");
  await sessionUppdatera(data);
  return kontoSession;
}

async function kontoLoggaUt() {
  try {
    if (kontoSession && kontoSession.access_token) {
      await fetch(SB_URL + "/auth/v1/logout", {
        method: "POST",
        headers: { Authorization: "Bearer " + kontoSession.access_token, apikey: SB_KEY },
      });
    }
  } catch {}
  kontoSession = null;
  sessionSpara();
}

function kontoAnvandare() {
  return sessionGiltig() ? kontoSession.user : null;
}

// ---------- API-anrop som inloggad ----------
async function sbAnrop(path, opts = {}) {
  if (!(await sessionFarsk())) throw new Error("Du är utloggad");
  const headers = Object.assign({ apikey: SB_KEY, Authorization: "Bearer " + kontoSession.access_token }, opts.headers || {});
  const r = await fetch(SB_URL + path, Object.assign({}, opts, { headers }));
  if (r.status === 401) { // försök en gång till med refresh
    if (await sessionFarsk()) {
      headers.Authorization = "Bearer " + kontoSession.access_token;
      const r2 = await fetch(SB_URL + path, Object.assign({}, opts, { headers }));
      if (r2.ok) return r2;
      throw new Error("Inloggningen gick ut – logga in igen");
    }
    throw new Error("Inloggningen gick ut – logga in igen");
  }
  if (!r.ok) {
    const t = await r.text().catch(() => "");
    throw new Error(t.slice(0, 200) || ("Fel " + r.status));
  }
  return r;
}

async function bibliotekSpara(lat, fil) {
  const anv = kontoAnvandare();
  if (!anv) throw new Error("Logga in först");
  const ext = (fil.name.split(".").pop() || "mp4").toLowerCase().replace(/[^a-z0-9]/g, "") || "mp4";
  const stig = anv.id + "/" + lat.id + "." + ext;

  // 1) ladda upp ljudfilen
  const upp = await sbAnrop("/storage/v1/object/egna-ljud/" + stig, {
    method: "POST",
    headers: { "Content-Type": fil.type || "application/octet-stream" },
    body: fil,
  });
  if (!upp.ok) throw new Error("Kunde inte ladda upp ljudet");

  // 2) spara nivån
  const rad = {
    id: lat.id,
    titel: lat.titel,
    fil: stig,
    bpm: lat.bpm,
    niva: lat.svårighet,
    noter: lat.tider.map((t, i) => [t, lat.banor[i]]),
  };
  const svar = await sbAnrop("/rest/v1/egna_latar", {
    method: "POST",
    headers: { "Content-Type": "application/json", Prefer: "return=representation" },
    body: JSON.stringify(rad),
  });
  await svar.json();
  lat.sparad = true;
  return true;
}

async function bibliotekHamta() {
  const r = await sbAnrop("/rest/v1/egna_latar?select=*&order=skapad.desc", { method: "GET" });
  const rader = await r.json();
  const latar = [];
  for (const rad of rader) {
    try {
      const fr = await sbAnrop("/storage/v1/object/egna-ljud/" + rad.fil, { method: "GET" });
      const blob = await fr.blob();
      const buffer = await decodeaFil(new File([blob], rad.titel));
      const tider = rad.noter.map((n) => n[0]);
      const banor = rad.noter.map((n) => n[1]);
      latar.push({
        id: rad.id, titel: rad.titel, artist: "Ditt bibliotek",
        bpm: rad.bpm, svårighet: rad.niva, egen: true, repetera: 1,
        tider, banor, buffer, sparad: true, fjarran: true,
      });
    } catch (e) { console.warn("Kunde inte ladda", rad.titel, e); }
  }
  return latar;
}
