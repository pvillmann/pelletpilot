// PelletPilot web UI. Draws the pages of the catalog, talks to the server over REST + WebSocket.
// No build step, no dependencies. Works under Home Assistant ingress (relative URLs) and standalone.
import { ICONS } from "./icons.js";

const T = {
  de: {
    home: "Start", fans: "Lüfter", menu: "Menü", tech: "Technik", more: "Mehr",
    stove: "Ofen", on: "Ein", off: "Aus", offline: "Keine Verbindung zum Ofen", espOffline: "ESP nicht verbunden",
    demo: "Demo-Modus: simulierter Ofen", technician: "Techniker-Modus", lock: "Sperren",
    pinEnter: "Techniker-PIN", pinNew: "Neue Techniker-PIN", pinNewHint: "Lege eine PIN mit 4–8 Ziffern fest. Sie schützt Parameter, Bauteiltest und Werksreset.",
    pinRepeat: "PIN wiederholen", pinMismatch: "Die PINs stimmen nicht überein", wrongPin: "Falsche PIN",
    cancel: "Abbrechen", ok: "OK", save: "Speichern", send: "Senden", sent: "Gesendet", refresh: "Neu lesen",
    confirm: "Wirklich ausführen?", confirmDanger: "Diese Aktion kann die Einstellungen des Ofens überschreiben. Zum Bestätigen JA eingeben.", yes: "JA",
    readonly: "Nur lesen: Die Einheit dieser Seite ist noch nicht am Ofen bestätigt.", adaptive: "adaptiv", adaptiveValues: "Werte für den adaptiven Modus",
    noData: "Noch keine Daten", parameters: "Parameter", cell: "Zelle",
    brush: "Pinsel", days: ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"],
    noAlarms: "Keine Alarme gespeichert", database: "Datenbank", active: "aktiv", load: "Laden",
    backups: "Backups", backupNow: "Backup jetzt", backupHint: "Vor jeder Änderung an Parametern legt PelletPilot automatisch ein Backup an.",
    restore: "Wiederherstellen", restoreHint: "Diese Werte würden geschrieben:", nothingToRestore: "Keine Unterschiede zum aktuellen Stand.",
    terminal: "Rohbefehl, z. B. C|RecuperoInfo", lastFrames: "Letzte Rahmen", settings: "PelletPilot",
    theme: "Darstellung", auto: "Auto", light: "Hell", dark: "Dunkel", language: "Sprache", connection: "Verbindung",
    token: "API-Token für die Integration", tokenHint: "Nur nötig, wenn die Integration die App nicht automatisch findet.", copy: "Kopieren", copied: "Kopiert", changePin: "PIN ändern",
    loginTitle: "PelletPilot", loginHint: "API-Token eingeben (steht im Log der App bzw. in /data/settings.json).", login: "Anmelden",
    brazier: { 0: "Sauber", 100: "Schließt …", 101: "Öffnet …", dirty: "Reinigen nötig" },
    errors: { technician_required: "Dafür ist der Techniker-Modus nötig", offline: "Ofen nicht erreichbar", wrong_pin: "Falsche PIN",
      pin_not_set: "Noch keine PIN festgelegt", read_only: "Nur lesbar", unauthorized: "Nicht angemeldet",
      not_in_this_mode: "Geht nur bei Regelung „Manuell“", not_fitted: "Bei diesem Ofen nicht eingebaut" },
    setpoint: "Soll", shutdown: "bis Abschaltung", power: "Leistung",
    pellets: "Pellets", tank: "Im Tank", total: "Verbrauch gesamt", sinceClean: "Seit Reinigung", revolutions: "Schneckenumdrehungen",
    refill: "Aufgefüllt", refillHint: "Was jetzt im Tank ist (Rest + nachgefüllt)", cleaned: "Ofen gereinigt", calibration: "Kalibrierung",
    kgH: "kg pro Stunde auf Stufe", kgStart: "kg pro Start (Zündung + Ausgehen)", calibHint: "Verbrauch = Stunden je Stufe × kg/h + Starts × kg pro Start. Änderungen wirken ab jetzt, der Tankstand springt nicht.", sensor: "Pellet-Sensor", reserve: "Reserve beim Ansprechen (kg)", reserveCorrect: "Tank am Sensor korrigieren",
    suggestion: "Korrekturfaktor aus dem letzten Tank", apply: "Übernehmen", noCounter: "Noch keine Betriebsstunden vom Ofen. Sie kommen mit dem ersten Info-Rahmen.",
    sensorState: { off: "Sensor aus", ok: "Füllstand OK", low: "Pellets fast aufgebraucht" }, lastRefill: "Zuletzt aufgefüllt",
    warnings: "Warnungen", warnKg: "Vorwarnung unter (kg)", minKg: "Auffüllen unter (kg)", lowNow: "Pellets bald leer", refillNow: "Pellets jetzt auffüllen",
  },
  en: {
    home: "Home", fans: "Fans", menu: "Menu", tech: "Technician", more: "More",
    stove: "Stove", on: "On", off: "Off", offline: "No connection to the stove", espOffline: "ESP not connected",
    demo: "Demo mode: simulated stove", technician: "Technician mode", lock: "Lock",
    pinEnter: "Technician PIN", pinNew: "New technician PIN", pinNewHint: "Choose a PIN of 4–8 digits. It protects parameters, component test and factory reset.",
    pinRepeat: "Repeat PIN", pinMismatch: "The PINs do not match", wrongPin: "Wrong PIN",
    cancel: "Cancel", ok: "OK", save: "Save", send: "Send", sent: "Sent", refresh: "Read again",
    confirm: "Really do this?", confirmDanger: "This can overwrite the stove's settings. Type YES to confirm.", yes: "YES",
    readonly: "Read-only: the unit of this page is not confirmed on a stove yet.", adaptive: "adaptive", adaptiveValues: "Values for the adaptive mode",
    noData: "No data yet", parameters: "Parameters", cell: "cell",
    brush: "Brush", days: ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"],
    noAlarms: "No alarms stored", database: "Database", active: "active", load: "Load",
    backups: "Backups", backupNow: "Back up now", backupHint: "PelletPilot backs up the parameters before every change.",
    restore: "Restore", restoreHint: "These values would be written:", nothingToRestore: "No differences to the current values.",
    terminal: "Raw command, e.g. C|RecuperoInfo", lastFrames: "Last frames", settings: "PelletPilot",
    theme: "Appearance", auto: "Auto", light: "Light", dark: "Dark", language: "Language", connection: "Connection",
    token: "API token for the integration", tokenHint: "Only needed if the integration does not find the app by itself.", copy: "Copy", copied: "Copied", changePin: "Change PIN",
    loginTitle: "PelletPilot", loginHint: "Enter the API token (see the app log or /data/settings.json).", login: "Sign in",
    brazier: { 0: "Clean", 100: "Closing …", 101: "Opening …", dirty: "Needs cleaning" },
    errors: { technician_required: "This needs the technician mode", offline: "Stove not reachable", wrong_pin: "Wrong PIN",
      pin_not_set: "No PIN set yet", read_only: "Read-only", unauthorized: "Not signed in",
      not_in_this_mode: "Only with manual regulation", not_fitted: "Not fitted on this stove" },
    setpoint: "set", shutdown: "to shutdown", power: "Power",
    pellets: "Pellets", tank: "In the tank", total: "Burnt total", sinceClean: "Since cleaning", revolutions: "Auger revolutions",
    refill: "Refilled", refillHint: "What is in the tank now (rest + added)", cleaned: "Stove cleaned", calibration: "Calibration",
    kgH: "kg per hour at power", kgStart: "kg per start (ignition + going out)", calibHint: "Consumption = hours per power level × kg/h + starts × kg per start. Changes apply from now on, the tank does not jump.", sensor: "Pellet sensor", reserve: "Reserve when it trips (kg)", reserveCorrect: "Correct tank at the sensor",
    suggestion: "Correction factor from the last tank", apply: "Apply", noCounter: "No operating hours from the stove yet. They come with the first info frame.",
    sensorState: { off: "Sensor off", ok: "Level OK", low: "Pellets running low" }, lastRefill: "Last refill",
    warnings: "Warnings", warnKg: "Warning below (kg)", minKg: "Refill below (kg)", lowNow: "Pellets low", refillNow: "Refill pellets now",
  },
};

const BURNING = new Set([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 31, 42, 43]);
const RUNNING = new Set([...BURNING, 45, 46, 40, 41]);
const LEVEL = ["var(--t0)", "var(--t1)", "var(--t2)", "var(--t3)"];
const store = {
  get: (k, d) => { try { return localStorage.getItem("pp." + k) ?? d; } catch { return d; } },
  set: (k, v) => { try { localStorage.setItem("pp." + k, v); } catch { /* private mode */ } },
};

const S = {
  lang: store.get("lang", navigator.language?.startsWith("de") ? "de" : "en"),
  theme: store.get("theme", "auto"),
  token: store.get("token", ""),
  view: [{ tab: "home" }],
  catalog: null, state: null, info: null, backups: null, diff: null,
  brush: 1, chrono: null, modal: null, toast: null, termOut: "", needLogin: false,
};
let t = T[S.lang];
const $app = document.getElementById("app");

// ---------------------------------------------------------------- helpers
const icon = (name, cls = "i") => `<svg class="${cls}" viewBox="0 0 24 24"><path d="${ICONS["mdi:" + name.replace(/^mdi:/, "")] || ""}"/></svg>`;
const L = (x) => (x == null ? "" : typeof x === "string" ? x : x[S.lang] || x.de || x.en || x.it || "");
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (v, unit = "", digits) => {
  if (v === null || v === undefined || Number.isNaN(v)) return "–";
  if (typeof v === "boolean") return v ? "✓" : "–";
  if (typeof v === "number") v = v.toLocaleString(S.lang, { maximumFractionDigits: digits ?? (Number.isInteger(v) ? 0 : 1) });
  return unit ? `${v} ${unit}` : String(v);
};
const value = (source) => {
  if (!source || !S.state) return undefined;
  let v = S.state.data;
  for (const part of source.split(".")) {
    if (v == null) return undefined;
    v = Array.isArray(v) ? v[Number(part)] : v[part];
  }
  return v;
};
const stateText = (code) => {
  const s = S.catalog?.states?.[code];
  return s ? s[S.lang] || s.en : code == null ? "–" : `Code ${code}`;
};
const errText = (e) => {
  const code = String(e.message || e).split(":")[0];
  return t.errors[code] || String(e.message || e);
};

// ---------------------------------------------------------------- API
async function api(path, body, method) {
  const headers = { "Content-Type": "application/json" };
  if (S.token) headers.Authorization = `Bearer ${S.token}`;
  const res = await fetch(`api/${path}`, { method: method || (body !== undefined ? "POST" : "GET"), headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) { S.needLogin = true; render(); throw new Error("unauthorized"); }
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

function connect() {
  const url = new URL("api/ws", document.baseURI);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  if (S.token) url.searchParams.set("token", S.token);
  const ws = new WebSocket(url);
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type !== "state") return;
    S.state = msg;
    if (!editing()) render();
    else renderHero();
  };
  ws.onclose = () => setTimeout(connect, 3000);
}

async function run(fn, okText = t.sent) {
  try { await fn(); toast(okText); } catch (e) { toast(errText(e), true); }
}

function toast(text, err = false) {
  S.toast = { text, err };
  render();
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { S.toast = null; render(); }, 3000);
}

const editing = () => {
  const a = document.activeElement;
  return a && (a.tagName === "INPUT" || a.tagName === "SELECT") || !!S.modal;
};

// ---------------------------------------------------------------- navigation
const current = () => S.view[S.view.length - 1];
function go(tab) {
  S.view = [{ tab }]; S.chrono = null; render(); window.scrollTo(0, 0);
  if (tab === "more" && !S.apiToken) api("token").then((r) => { S.apiToken = r.token; render(); }).catch(() => {});
}
async function open(page, technician) {
  if (technician && !S.state?.technician && !(await unlock())) return;
  S.view.push({ page });
  S.chrono = null;
  render();
  window.scrollTo(0, 0);
  const what = { chrono: "chrono", alarms: "alarms", versions: "versions", database: "versions", board_inputs: "settings", recipes: "settings", system_temperatures: "settings", eco_stop: "settings" }[page];
  if (page.startsWith("param:")) api("refresh", { what: `page.${page.split(":")[1]}` }).catch(() => {});
  else if (what) api("refresh", { what }).catch(() => {});
  if (page === "backups") loadBackups();
}
function back() { S.view.pop(); S.diff = null; render(); }

// ---------------------------------------------------------------- modals
function modal(m) { return new Promise((resolve) => { S.modal = { ...m, resolve }; render(); }); }
function closeModal(result) { const m = S.modal; S.modal = null; render(); m?.resolve(result); }

async function confirmDialog(danger) {
  return modal({ kind: "confirm", danger });
}
async function pinDialog(title, hint) { return modal({ kind: "pin", title, hint, digits: "" }); }

async function unlock() {
  if (!S.state?.pin_set) {
    const pin = await pinDialog(t.pinNew, t.pinNewHint);
    if (!pin) return false;
    const again = await pinDialog(t.pinRepeat);
    if (pin !== again) { toast(t.pinMismatch, true); return false; }
    try { await api("pin", { pin }); } catch (e) { toast(errText(e), true); return false; }
    S.state.pin_set = true;
    return doUnlock(pin);
  }
  const pin = await pinDialog(t.pinEnter);
  return pin ? doUnlock(pin) : false;
}
async function doUnlock(pin) {
  try { await api("unlock", { pin }); return true; } catch (e) { toast(errText(e), true); return false; }
}

// ---------------------------------------------------------------- render
function render() {
  document.documentElement.dataset.theme = S.theme === "auto" ? "" : S.theme;
  document.documentElement.lang = S.lang;
  if (S.needLogin) { $app.innerHTML = renderLogin(); return; }
  const tabs = [["home", "fireplace", t.home], ...(hasFans() ? [["fans", "fan", t.fans]] : []), ["menu", "menu", t.menu], ["tech", S.state?.technician ? "lock-open-variant" : "lock", t.tech], ["more", "cog", t.more]];
  const tab = S.view[0].tab;
  $app.innerHTML = `
    <div class="shell">
      <header class="hero ${current().page ? "compact" : ""}" id="hero">${heroHTML()}</header>
      <aside class="side"><div class="brand"><img src="static/icon.svg" alt="">PelletPilot</div>
        ${tabs.map(([id, ic, label]) => `<button class="${tab === id ? "on" : ""}" data-act="tab" data-v="${id}">${icon(ic)}${label}</button>`).join("")}
        <div class="foot">${S.info ? `v${S.info.version}` : ""}</div></aside>
      <main>${S.catalog && S.state ? viewHTML() : `<div class="spin">${icon("loading")}</div>`}</main>
      <nav class="tabs">${tabs.map(([id, ic, label]) => `<button class="${tab === id ? "on" : ""}" data-act="tab" data-v="${id}">${icon(ic)}<span>${label}</span></button>`).join("")}</nav>
    </div>
    ${S.modal ? modalHTML() : ""}
    ${S.toast ? `<div class="toast ${S.toast.err ? "err" : ""}">${esc(S.toast.text)}</div>` : ""}`;
  tick();
}

function renderHero() { const h = document.getElementById("hero"); if (h) h.innerHTML = heroHTML(); tick(); }

function heroHTML() {
  const info = S.state?.data?.info || {};
  const st = info.state;
  const alarm = st >= 50 && st <= 68;
  const burning = BURNING.has(st);
  const sub = [];
  if (burning && info.power_actual) sub.push(`${t.power} ${info.power_actual}`);
  if (burning && info.minutes_to_shutdown) sub.push(`${info.minutes_to_shutdown} min ${t.shutdown}`);
  const metric = (label, v, set) => `<div class="metric"><b>${fmt(v, "°")}</b><span>${label}${set != null ? ` · <span class="set">${t.setpoint} ${fmt(set, "°")}</span>` : ""}</span></div>`;
  const banners = [];
  if (S.state && S.state.transport === "demo") banners.push(`<div class="banner demo">${icon("information-outline")}${t.demo}</div>`);
  if (S.state && !S.state.connected) banners.push(`<div class="banner off">${icon("lan-disconnect")}${t.espOffline}</div>`);
  else if (S.state && !S.state.online) banners.push(`<div class="banner off">${icon("lan-disconnect")}${t.offline}</div>`);
  if (S.state?.technician) banners.push(`<div class="banner tech">${icon("account-hard-hat")}${t.technician} · <span class="countdown"></span><button data-act="lock">${t.lock}</button></div>`);
  return `
    <div class="bar"><div class="brand"><img src="static/icon.svg" alt="">PelletPilot</div><div class="clock">${esc(info.clock || "")}</div></div>
    <div class="stage">
      <div class="flame ${alarm ? "alarm" : burning ? "" : "off"}"><div class="core"></div></div>
      <div><div class="state">${esc(stateText(st))}</div><div class="sub">${sub.map(esc).join(" · ")}</div></div>
    </div>
    <div class="metrics">
      ${metric("Puffer", info.puffer_temperature, info.puffer_setpoint)}
      ${metric(S.lang === "de" ? "Kessel" : "Boiler", info.boiler_temperature, info.boiler_setpoint)}
      ${metric(S.lang === "de" ? "Abgas" : "Flue gas", info.fume_temperature)}
      ${metric(S.lang === "de" ? "Raum" : "Room", info.room_temperature)}
    </div>
    ${banners.join("")}`;
}

function tick() {
  const el = document.querySelector(".countdown");
  if (el && S.state?.technician_until) {
    const s = Math.max(0, Math.round((new Date(S.state.technician_until) - Date.now()) / 1000));
    el.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }
}
setInterval(tick, 1000);

function viewHTML() {
  const v = current();
  if (v.page) return pageHTML(v.page);
  switch (v.tab) {
    case "home": return homeHTML();
    case "fans": return controlsCard("fans");
    case "menu": return `<section class="card">${item("pellets", "grain", t.pellets)}</section>` + menuHTML(S.catalog.menu.filter((m) => m.items && !m.technician));
    case "tech": return menuHTML(S.catalog.menu.filter((m) => m.technician), true) + techExtras();
    case "more": return moreHTML();
  }
  return "";
}

function homeHTML() {
  const info = S.state.data.info || {};
  const on = RUNNING.has(info.state);
  const pct = info.puffer_setpoint ? Math.max(0, Math.min(1, (info.puffer_temperature || 0) / info.puffer_setpoint)) : 0;
  const r = 50, c = 2 * Math.PI * r;
  const ring = `<div class="ring"><svg viewBox="0 0 116 116"><circle cx="58" cy="58" r="${r}" fill="none" stroke="var(--t0)" stroke-width="10"/>
    <circle cx="58" cy="58" r="${r}" fill="none" stroke="var(--accent)" stroke-width="10" stroke-linecap="round" stroke-dasharray="${c * pct} ${c}"/></svg>
    <div class="txt"><b>${fmt(info.puffer_temperature, "°")}</b><span>Puffer / ${fmt(info.puffer_setpoint, "°")}</span></div></div>`;
  const page = S.catalog.pages.home;
  const rest = page.controls.filter((c) => !["state", "power"].includes(c.id) && c.type !== "value");
  return `<div class="duo">
      <section class="card"><div class="power"><div><h3>${t.stove}</h3><p>${esc(stateText(info.state))}</p>
        ${S.state.data.pellets?.tank_kg != null ? `<p style="margin-top:6px">${icon("barrel", "i")} ${t.tank}: <b>${fmt(S.state.data.pellets.tank_kg, "kg", 1)}</b></p>` : ""}
        <div style="margin-top:12px">${switchHTML("home:power", on)}</div></div>${ring}</div></section>
      <section class="card">${rest.map((c) => controlHTML("home", c)).join("")}</section>
    </div>`;
}

function menuHTML(groups, technician = false) {
  return groups.map((g) => `<section class="card"><h2>${icon(g.icon)}${esc(L(g.label))}</h2>${g.items.map((id) => menuItem(id, technician || g.technician)).join("")}</section>`).join("");
}

function menuItem(id, technician) {
  if (id === "parameters") {
    return Object.entries(S.catalog.parameter_pages).map(([no, pg]) => item(`param:${no}`, pg.icon, `${t.parameters}: ${L(pg.label)}`, true)).join("");
  }
  const page = S.catalog.pages[id];
  if (page?.available && !value(page.available)) return "";  // e.g. WiFi probes only when paired
  return page ? item(id, page.icon, L(page.label), technician || page.technician, page.danger) : "";
}

function item(id, ic, label, technician, danger) {
  const locked = technician && !S.state.technician;
  return `<button class="item ${danger ? "danger" : ""}" data-act="open" data-v="${id}" data-tech="${technician ? 1 : ""}">
    <span class="ico">${icon(ic)}</span><span>${esc(label)}</span>${locked ? icon("lock", "i lock") : ""}${icon("chevron-right", "i chev")}</button>`;
}

function techExtras() {
  return `<section class="card"><h2>${icon("backup-restore")}${t.backups}</h2>${item("backups", "backup-restore", t.backups, true)}</section>`;
}

function moreHTML() {
  const seg = (act, opts, cur) => `<div class="seg">${opts.map(([v, l]) => `<button class="${cur === v ? "on" : ""}" data-act="${act}" data-v="${v}">${l}</button>`).join("")}</div>`;
  const dev = S.state.device || {};
  return `
    <section class="card"><h2>${icon("cog")}${t.settings}</h2>
      <div class="row stack"><div class="lbl">${t.theme}</div>${seg("theme", [["auto", t.auto], ["light", t.light], ["dark", t.dark]], S.theme)}</div>
      <div class="row stack"><div class="lbl">${t.language}</div>${seg("lang", [["de", "Deutsch"], ["en", "English"]], S.lang)}</div>
      <div class="row stack"><div class="lbl">${t.token}<small>${t.tokenHint}</small></div>
        <div class="step" style="gap:8px"><input class="text" id="apitoken" readonly value="${esc(S.apiToken || "")}" style="width:auto;flex:1;min-width:0"><button class="btn small" data-act="copytoken">${t.copy}</button></div></div>
      ${S.state.pin_set ? `<button class="item" data-act="changepin"><span class="ico">${icon("key")}</span><span>${t.changePin}</span>${icon("chevron-right", "i chev")}</button>` : ""}
    </section>
    <section class="card"><h2>${icon("lan-disconnect")}${t.connection}</h2>
      <div class="kv">
        ${[["Transport", S.state.transport], ["ESP", dev.name], ["ESPHome", dev.esphome], ["MAC", dev.mac], [t.lastFrames, S.state.last_frame ? new Date(S.state.last_frame).toLocaleTimeString(S.lang) : "–"]]
          .map(([k, v]) => `<div class="row"><div class="lbl">${esc(k)}</div><div class="val">${esc(v ?? "–")}</div></div>`).join("")}
      </div></section>
    ${menuHTML(S.catalog.menu.filter((m) => m.page && ["versions", "info"].includes(m.id)).map((m) => ({ icon: S.catalog.pages[m.page].icon, label: S.catalog.pages[m.page].label, items: [m.page] })))}`;
}

function pageHTML(id) {
  const head = (ic, label) => `<h1 class="page"><button class="back" data-act="back">${icon("chevron-left")}</button>${icon(ic)}${esc(label)}</h1>`;
  if (id.startsWith("param:")) {
    const no = Number(id.split(":")[1]);
    const pg = S.catalog.parameter_pages[no];
    return head(pg.icon, `${t.parameters}: ${L(pg.label)}`) + paramHTML(no);
  }
  if (id === "backups") return head("backup-restore", t.backups) + backupsHTML();
  if (id === "pellets") return head("grain", t.pellets) + pelletsHTML();
  const page = S.catalog.pages[id];
  return head(page.icon, L(page.label)) + controlsCard(id);
}

function controlsCard(pageId) {
  const rows = S.catalog.pages[pageId].controls.map((c) => controlHTML(pageId, c)).filter(Boolean);
  return `<section class="card">${rows.join("") || `<div class="empty">${t.noData}</div>`}</section>`;
}

function switchHTML(key, on) {
  return `<label class="switch"><input type="checkbox" data-toggle="${key}" ${on ? "checked" : ""}><i></i></label>`;
}

function controlHTML(pageId, c) {
  if (c.available && !value(c.available)) return "";
  if (c.enabled_if && value(c.enabled_if) === false) return "";
  if (c.unavailable_if && value(c.unavailable_if)) return "";  // e.g. power level only in manual regulation
  const raw = c.source ? value(c.source) : undefined;
  const v = c.scale && typeof raw === "number" ? raw / c.scale : raw;  // e.g. cells in half degrees
  if (v === null && ["value", "number"].includes(c.type) && !(c.write && "diag" in c.write)) return "";
  const key = `${pageId}:${c.id}`;
  const lbl = (extra = "") => `<div class="lbl">${esc(L(c.label))}${extra}</div>`;
  switch (c.type) {
    case "value":
      return `<div class="row">${lbl()}<div class="val">${c.map && v != null ? esc(L(c.map[v]) || v) : fmt(v, c.unit)}</div></div>`;
    case "hint":
      return `<p class="hint ${c.danger ? "danger" : ""}">${icon(c.danger ? "alert" : "information")}<span>${esc(L(c.label))}</span></p>`;
    case "toggle": {
      const on = c.on_states === "on" ? RUNNING.has(v) : !!v && v !== 255;
      return `<div class="row">${lbl()}${switchHTML(key, on)}</div>`;
    }
    case "select":
      return `<div class="row stack">${lbl()}<div class="seg">${(c.fan != null ? fanOptions(c) : c.options).map((o) => `<button class="${o.value === Number(v) ? "on" : ""}" data-act="select" data-key="${key}" data-v="${o.value}">${esc(L(o.label))}</button>`).join("")}</div></div>`;
    case "number":
      return `<div class="row">${lbl(`<small>${c.min}–${c.max}${c.unit ? " " + c.unit : ""}</small>`)}
        <div class="step"><button data-act="step" data-key="${key}" data-v="-1">−</button><input type="number" inputmode="decimal" data-num="${key}" min="${c.min}" max="${c.max}" step="${c.step}" value="${v ?? ""}"><button data-act="step" data-key="${key}" data-v="1">+</button></div></div>`;
    case "button":
      return `<div class="row"><button class="btn wide ${c.danger ? "danger" : ""}" data-act="button" data-key="${key}">${esc(L(c.label))}</button></div>`;
    case "brazier": {
      const b = value("info.brazier");
      const cls = b === 101 ? "open" : b === 100 ? "close" : "";
      return `<div class="brazier ${cls}"><div class="bowl"></div><b>${esc(b == null ? "–" : t.brazier[b] ?? t.brazier.dirty)}</b></div>`;
    }
    case "chrono": return chronoHTML();
    case "alarms": return alarmsHTML();
    case "versions": return tableHTML(S.state.data.versions);
    case "info": return tableHTML(S.state.data.info, true);
    case "database": return databaseHTML();
    case "terminal": return terminalHTML();
    default: return "";
  }
}

// The speeds a fitted fan allows (same rule as the MCZ app and the server): OFF/AUTO only if permitted, min..max
function fanOptions(c) {
  const fan = S.state?.data?.params?.fans?.[c.fan];
  if (!fan) return c.options;
  const lo = fan.min || 1, hi = fan.max || 5;
  return c.options.filter((o) => (o.value === 0 && fan.off) || (o.value === 6 && fan.auto) || (o.value >= lo && o.value <= hi));
}
const hasFans = () => { const f = S.state?.data?.params?.fans; return !f || f.some((x) => x.fitted); };

function tableHTML(obj, isInfo = false) {
  if (!obj || !Object.keys(obj).length) return `<div class="empty">${t.noData}</div>`;
  return `<div class="kv">${Object.entries(obj).filter(([k]) => !["raw", "access_point"].includes(k)).map(([k, v]) => `<div class="row"><div class="lbl">${esc(k)}</div><div class="val">${esc(isInfo && k === "state" ? stateText(v) : Array.isArray(v) ? v.map((x) => fmt(x)).join(" / ") : fmt(v))}</div></div>`).join("")}</div>`;
}

function alarmsHTML() {
  const list = S.state.data.alarms || [];
  if (!list.length) return `<div class="empty">${t.noAlarms}</div>`;
  return list.map((a) => `<div class="row">${icon("alert-circle")}<div class="lbl">${esc(stateText(a.code))}<small>${new Date(a.time).toLocaleString(S.lang)}</small></div></div>`).join("");
}

function databaseHTML() {
  const names = S.state.data.database_names?.names || [];
  const cur = S.state.data.info?.database;
  if (!names.length) return `<div class="empty">${t.noData}</div>`;
  return names.map((n, i) => `<div class="row"><div class="lbl">${i + 1}. ${esc(n)}${i + 1 === cur ? `<span class="tag acc">${t.active}</span>` : ""}</div><button class="btn small danger" data-act="db" data-v="${i + 1}">${t.load}</button></div>`).join("");
}

function terminalHTML() {
  const log = S.state.log || [];
  return `<div class="row"><input class="text" id="term" placeholder="${esc(t.terminal)}" autocapitalize="off" spellcheck="false"><button class="btn small" data-act="term">${t.send}</button></div>
    ${S.termOut ? `<pre class="term">${esc(S.termOut)}</pre>` : ""}
    <h2 style="padding:6px 16px">${t.lastFrames}</h2>
    <pre class="term">${esc(log.slice().reverse().map((l) => `${l.time.slice(11, 19)}  ${l.command}\n          ${l.frame}`).join("\n"))}</pre>`;
}

function paramHTML(no) {
  const pg = S.catalog.parameter_pages[no];
  const vals = S.state.data.pages?.[no] || [];
  let section = null;
  const rows = pg.fields.map((f) => {
    const head = f.adaptive ? t.adaptiveValues : "";
    const title = head && head !== section ? `<h2>${esc(head)}</h2>` : "";
    section = head;
    const v = vals[f.index];
    const shown = pg.divisor > 1 && v != null ? `${fmt(v)} <small style="color:var(--muted)">(${fmt(v / pg.divisor, "", 1)})</small>` : fmt(v);
    const edit = pg.read_only ? `<div class="val">${shown}</div>`
      : `<div class="step"><input type="number" data-param="${no}:${f.index}" min="${f.min}" max="${f.max}" value="${v ?? ""}"><button class="btn small" data-act="param" data-v="${no}:${f.index}">${t.ok}</button></div>`;
    return `${title}<div class="row"><div class="lbl">${esc(L(f.label))}<small>${t.cell} ${f.cell} · ${f.min}–${f.max}</small></div>${edit}</div>`;
  });
  return `${pg.read_only ? `<section class="card"><p class="hint">${icon("eye")}<span>${t.readonly}</span></p></section>` : ""}
    <section class="card">${rows.join("")}<div class="row"><button class="btn ghost wide" data-act="refresh" data-v="page.${no}">${icon("refresh")}${t.refresh}</button></div></section>`;
}

function chronoHTML() {
  const ch = S.state.data.chrono || {};
  const days = S.chrono || (ch.days ? ch.days.map((d) => [...d]) : null);
  if (!days) return `<div class="empty">${t.noData}</div>`;
  const hours = [0, 3, 6, 9, 12, 15, 18, 21, 24].map((h) => `<span style="left:${(h / 24) * 100}%">${h}</span>`).join("");
  return `<div class="chrono">
    <div class="brush">${["OFF", "T1", "T2", "T3"].map((l, i) => `<button class="${S.brush === i ? "on" : ""}" data-act="brush" data-v="${i}"><i style="background:${LEVEL[i]}"></i>${l}${i ? ` ${fmt(ch["t" + i], "°")}` : ""}</button>`).join("")}</div>
    <div class="hours">${hours}</div>
    ${days.map((slots, d) => `<div class="day"><b>${t.days[d]}</b><div class="slots">${slots.map((s, i) => `<i data-slot="${d}:${i}" style="background:${LEVEL[s]}" title="${String(Math.floor(i / 2)).padStart(2, "0")}:${i % 2 ? "30" : "00"}"></i>`).join("")}</div><button class="btn small" data-act="cday" data-v="${d}" title="${t.save}" aria-label="${t.save} ${t.days[d]}">${icon("content-save")}</button></div>`).join("")}
  </div>`;
}

function backupsHTML() {
  if (S.diff) {
    const d = S.diff;
    return `<section class="card"><h2>${icon("history")}${esc(new Date(d.backup.time).toLocaleString(S.lang))} · ${esc(d.backup.reason)}</h2>
      ${d.changes.length ? `<p class="hint">${t.restoreHint}</p>` + d.changes.map((c) => `<div class="row diff"><div class="lbl">${esc(L(c.label))}<small>${t.cell} ${c.cell}</small></div><div><span class="from">${c.from}</span><span class="to">${c.to}</span></div></div>`).join("")
        : `<div class="empty">${t.nothingToRestore}</div>`}
      <div class="row"><button class="btn ghost" data-act="diffclose">${t.cancel}</button>${d.changes.length ? `<button class="btn danger" style="flex:1" data-act="restore" data-v="${esc(d.name)}">${icon("backup-restore")}${t.restore}</button>` : ""}</div></section>`;
  }
  const list = S.backups || [];
  return `<section class="card"><p class="hint">${icon("information")}<span>${t.backupHint}</span></p>
    <div class="row"><button class="btn wide" data-act="backupnow">${icon("content-save")}${t.backupNow}</button></div></section>
    <section class="card">${list.length ? list.map((b) => `<button class="item" data-act="diff" data-v="${esc(b.name)}"><span class="ico">${icon("history")}</span><span>${esc(new Date(b.time).toLocaleString(S.lang))}<small style="display:block;color:var(--muted);font-size:12px">${esc(b.reason)}</small></span>${icon("chevron-right", "i chev")}</button>`).join("") : `<div class="empty">${t.noData}</div>`}</section>`;
}

function pelletsHTML() {
  const pl = S.state.data.pellets || {};
  if (!pl.available) return `<section class="card"><p class="hint">${icon("information")}<span>${t.noCounter}</span></p></section>`;
  const row = (k, v) => `<div class="row"><div class="lbl">${esc(k)}</div><div class="val">${v}</div></div>`;
  const sensorOn = pl.sensor && pl.sensor !== "off";
  return `<section class="card">
      ${row(t.tank, fmt(pl.tank_kg, "kg", 1))}${row(t.total, fmt(pl.total_kg, "kg", 1))}${row(t.sinceClean, fmt(pl.since_cleaning_kg, "kg", 1))}
      ${row(t.revolutions, fmt(pl.revolutions))}${pl.refill_time ? row(t.lastRefill, esc(new Date(pl.refill_time).toLocaleString(S.lang))) : ""}
      ${sensorOn ? row(t.sensor, esc(t.sensorState[pl.sensor] || pl.sensor)) : ""}
    </section>
    ${pl.refill_now ? `<section class="card"><p class="hint danger">${icon("alert")}<span>${t.refillNow}</span></p></section>`
      : pl.low ? `<section class="card"><p class="hint danger">${icon("alert")}<span>${t.lowNow}</span></p></section>` : ""}
    <section class="card"><h2>${icon("barrel")}${t.refill}</h2>
      <div class="row"><div class="lbl">${t.refillHint}</div><div class="step"><input type="number" id="refill" min="0" max="500" step="0.5" value="${pl.refill_kg ?? ""}"><button class="btn small" data-act="refill">${t.ok}</button></div></div>
      <div class="row"><button class="btn ghost wide" data-act="cleaned">${icon("broom")}${t.cleaned}</button></div>
    </section>
    <section class="card"><h2>${icon("alert")}${t.warnings}</h2>
      <div class="row"><div class="lbl">${t.warnKg}</div><div class="step"><input type="number" id="warnkg" min="0" max="200" step="0.5" value="${pl.warn_kg ?? ""}"><button class="btn small" data-act="warnkg">${t.ok}</button></div></div>
      <div class="row"><div class="lbl">${t.minKg}</div><div class="step"><input type="number" id="minkg" min="0" max="200" step="0.5" value="${pl.min_kg ?? ""}"><button class="btn small" data-act="minkg">${t.ok}</button></div></div>
    </section>
    <section class="card"><h2>${icon("scale-balance")}${t.calibration}</h2>
      <p class="hint">${icon("information")}<span>${t.calibHint}</span></p>
      ${(pl.kg_h || []).map((v, i) => `<div class="row"><div class="lbl">${t.kgH} ${i + 1}</div><div class="step"><input type="number" id="kgh${i + 1}" min="0" max="20" step="0.01" value="${v}"><button class="btn small" data-act="kgh" data-v="${i + 1}">${t.ok}</button></div></div>`).join("")}
      <div class="row"><div class="lbl">${t.kgStart}</div><div class="step"><input type="number" id="kgstart" min="0" max="5" step="0.01" value="${pl.kg_start ?? ""}"><button class="btn small" data-act="kgstart">${t.ok}</button></div></div>
      ${pl.suggested_factor ? `<div class="row"><div class="lbl">${t.suggestion}<small>× ${fmt(pl.suggested_factor)}</small></div><button class="btn small" data-act="suggest">${t.apply}</button></div>` : ""}
      ${sensorOn ? `<div class="row"><div class="lbl">${t.reserve}</div><div class="step"><input type="number" id="reserve" min="0" max="100" step="0.5" value="${pl.reserve_kg ?? ""}"><button class="btn small" data-act="reserve">${t.ok}</button></div></div>
      <div class="row"><div class="lbl">${t.reserveCorrect}</div>${switchHTML("pellets:reserve_correct", pl.reserve_correct)}</div>` : ""}
    </section>`;
}

async function loadBackups() { try { S.backups = await api("backups"); render(); } catch (e) { toast(errText(e), true); } }

function renderLogin() {
  return `<div class="login"><div class="sheet"><h3>${t.loginTitle}</h3><p>${t.loginHint}</p>
    <input class="text" id="token" style="width:100%" autocomplete="off"><div class="actions"><button class="btn" data-act="login">${t.login}</button></div></div></div>`;
}

function modalHTML() {
  const m = S.modal;
  if (m.kind === "pin") {
    const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "⌫"];
    return `<div class="modal"><div class="sheet"><h3>${esc(m.title)}</h3>${m.hint ? `<p>${esc(m.hint)}</p>` : ""}
      <div class="dots ${m.shake ? "shake" : ""}">${Array.from({ length: Math.max(4, m.digits.length) }, (_, i) => `<i class="${i < m.digits.length ? "on" : ""}"></i>`).join("")}</div>
      <div class="pad">${keys.map((k) => (k ? `<button data-act="pad" data-v="${k}">${k}</button>` : "<span></span>")).join("")}</div>
      <div class="actions"><button class="btn ghost" data-act="mcancel">${t.cancel}</button><button class="btn" data-act="pinok" ${m.digits.length < 4 ? "disabled" : ""}>${t.ok}</button></div></div></div>`;
  }
  return `<div class="modal"><div class="sheet"><h3>${t.confirm}</h3>${m.danger ? `<p>${t.confirmDanger}</p><input class="confirm" id="confirm" autocomplete="off">` : ""}
    <div class="actions"><button class="btn ghost" data-act="mcancel">${t.cancel}</button><button class="btn ${m.danger ? "danger" : ""}" data-act="mok">${t.ok}</button></div></div></div>`;
}

// ---------------------------------------------------------------- events
function controlOf(key) {
  const [pageId, cid] = key.split(":");
  return [pageId, S.catalog.pages[pageId].controls.find((c) => c.id === cid)];
}
const write = (pageId, control, v) => run(() => api("write", { page: pageId, control, value: v }));

document.addEventListener("click", async (ev) => {
  const el = ev.target.closest("[data-act]");
  if (!el) return;
  const act = el.dataset.act, v = el.dataset.v;
  switch (act) {
    case "tab": return go(v);
    case "open": return open(v, !!el.dataset.tech);
    case "back": return back();
    case "lock": return run(() => api("lock", {}));
    case "theme": S.theme = v; store.set("theme", v); return render();
    case "lang": S.lang = v; t = T[v]; store.set("lang", v); return render();
    case "select": { const [p, c] = controlOf(el.dataset.key); return write(p, c.id, Number(v)); }
    case "step": {
      const [, c] = controlOf(el.dataset.key);
      const input = document.querySelector(`[data-num="${el.dataset.key}"]`);
      const next = Math.min(c.max, Math.max(c.min, Math.round(((Number(input.value) || c.min) + Number(v) * c.step) * 100) / 100));
      input.value = next;
      clearTimeout(input._t);
      input._t = setTimeout(() => commitNumber(el.dataset.key), 900);
      return;
    }
    case "button": {
      const [p, c] = controlOf(el.dataset.key);
      if (c.confirm && !(await confirmDialog(c.danger))) return;
      return write(p, c.id, null);
    }
    case "param": {
      const [page, index] = v.split(":").map(Number);
      const input = document.querySelector(`[data-param="${v}"]`);
      return run(() => api("page", { page, index, value: Number(input.value) }));
    }
    case "refresh": return run(() => api("refresh", { what: v }), t.refresh);
    case "db":
      if (!(await confirmDialog(true))) return;
      return run(() => api("command", { command: `C|WriteParametri|46|${v}` }));
    case "term": {
      const cmd = document.getElementById("term").value.trim();
      try { const r = await api("command", { command: cmd }); S.termOut = r.type ? `${r.type}|${r.fields.join("|")}` : "(–)"; } catch (e) { S.termOut = errText(e); }
      return render();
    }
    case "brush": S.brush = Number(v); return render();
    case "refill": return run(() => api("pellets", { action: "refill", kg: Number(document.getElementById("refill").value) }), t.ok);
    case "cleaned": if (!(await confirmDialog(false))) return; return run(() => api("pellets", { action: "cleaned" }), t.ok);
    case "kgh": return run(() => api("pellets", { action: "configure", [`kg_h_${v}`]: Number(document.getElementById(`kgh${v}`).value) }), t.ok);
    case "kgstart": return run(() => api("pellets", { action: "configure", kg_start: Number(document.getElementById("kgstart").value) }), t.ok);
    case "reserve": return run(() => api("pellets", { action: "configure", reserve_kg: Number(document.getElementById("reserve").value) }), t.ok);
    case "warnkg": return run(() => api("pellets", { action: "configure", warn_kg: Number(document.getElementById("warnkg").value) }), t.ok);
    case "minkg": return run(() => api("pellets", { action: "configure", min_kg: Number(document.getElementById("minkg").value) }), t.ok);
    case "suggest": return run(() => api("pellets", { action: "configure", apply_suggestion: true }), t.ok);
    case "cday": {
      const day = Number(v);
      const slots = (S.chrono || S.state.data.chrono.days)[day];
      return run(async () => { await api("chrono", { day, slots }); S.chrono = null; });
    }
    case "backupnow": return run(async () => { await api("backups", {}); await loadBackups(); });
    case "diff": try { S.diff = { ...(await api(`backups/${v}`)), name: v }; render(); } catch (e) { toast(errText(e), true); } return;
    case "diffclose": S.diff = null; return render();
    case "restore":
      if (!(await confirmDialog(true))) return;
      return run(async () => { await api(`backups/${v}/restore`, {}); S.diff = null; await loadBackups(); });
    case "changepin": {
      const current = await pinDialog(t.pinEnter);
      if (!current) return;
      const pin = await pinDialog(t.pinNew, t.pinNewHint);
      if (!pin) return;
      if (pin !== (await pinDialog(t.pinRepeat))) return toast(t.pinMismatch, true);
      return run(() => api("pin", { pin, current }));
    }
    case "copytoken": {
      const input = document.getElementById("apitoken");
      input.select();
      try { await navigator.clipboard.writeText(input.value); } catch { document.execCommand("copy"); }
      return toast(t.copied);
    }
    case "login": S.token = document.getElementById("token").value.trim(); store.set("token", S.token); S.needLogin = false; return start();
    // modals
    case "pad": {
      const m = S.modal;
      m.digits = v === "⌫" ? m.digits.slice(0, -1) : (m.digits + v).slice(0, 8);
      m.shake = false;
      return render();
    }
    case "pinok": return closeModal(S.modal.digits);
    case "mcancel": return closeModal(null);
    case "mok": {
      if (S.modal.danger && document.getElementById("confirm").value.trim().toUpperCase() !== t.yes) return;
      return closeModal(true);
    }
  }
});

async function commitNumber(key) {
  const [p, c] = controlOf(key);
  const input = document.querySelector(`[data-num="${key}"]`);
  if (!input) return;
  input.blur();
  await write(p, c.id, Number(input.value));
}

document.addEventListener("change", (ev) => {
  const el = ev.target;
  if (el.dataset.toggle === "pellets:reserve_correct") { run(() => api("pellets", { action: "configure", reserve_correct: el.checked }), t.ok); return; }
  if (el.dataset.toggle) { const [p, c] = controlOf(el.dataset.toggle); write(p, c.id, el.checked); }
  if (el.dataset.num) commitNumber(el.dataset.num);
});

document.addEventListener("keydown", (ev) => {
  if (!S.modal || S.modal.kind !== "pin") return;
  if (/^\d$/.test(ev.key)) { S.modal.digits = (S.modal.digits + ev.key).slice(0, 8); render(); }
  else if (ev.key === "Backspace") { S.modal.digits = S.modal.digits.slice(0, -1); render(); }
  else if (ev.key === "Enter" && S.modal.digits.length >= 4) closeModal(S.modal.digits);
  else if (ev.key === "Escape") closeModal(null);
});

// chrono painting: press and drag across the slots
let painting = false;
const paint = (el) => {
  if (!el?.dataset?.slot) return;
  const [d, i] = el.dataset.slot.split(":").map(Number);
  if (!S.chrono) S.chrono = S.state.data.chrono.days.map((x) => [...x]);
  S.chrono[d][i] = S.brush;
  el.style.background = LEVEL[S.brush];
};
document.addEventListener("pointerdown", (ev) => { if (ev.target.dataset?.slot) { painting = true; paint(ev.target); ev.preventDefault(); } });
document.addEventListener("pointermove", (ev) => { if (painting) paint(document.elementFromPoint(ev.clientX, ev.clientY)); });
document.addEventListener("pointerup", () => { painting = false; });

// ---------------------------------------------------------------- start
async function start() {
  render();
  try {
    [S.info, S.catalog, S.state] = await Promise.all([api("info"), api("catalog"), api("state")]);
    render();
    connect();
  } catch (e) {
    if (!S.needLogin) toast(errText(e), true);
  }
}
start();
