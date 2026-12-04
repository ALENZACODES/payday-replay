// "Files in and out" add-on (session 17). Interface only: it builds the EXPORT button, one modal
// dialog, a live region, a selectable link field and a hidden print sheet; it handles the #m=
// fragment of the address once the app is ready; and (part C) it adds a BUILD A MONTH button to the
// import dialog. It never writes the browser save slot and never does money math: the save shape,
// QIF text and floppy image all come from pure helpers, and every amount is text the engine parses.
import { encodeMonth, decodeMonth, scenarioToQif, SHARE_LINK_BASE } from "./exports.js?v=18";
import { dayLabel } from "./rules.js?v=18";

const BUILD = new URL(import.meta.url).searchParams.get("v") || "";

// This module injects its own stylesheet, stamped with its own build.
(function injectStyle() {
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = `files.css?v=${BUILD}`;
  document.head.appendChild(link);
})();

const MAX_LINK = 6000;
const SAVE_FORMAT = "payday-replay-save";
const SAVE_VERSION = 1;

// The save envelope SAVE writes, format/version/scenario only (the shape encodeMonth and the floppy
// JSN file carry). No money math; the scenario is kept exactly.
function saveEnvelope(scenario) {
  return { format: SAVE_FORMAT, version: SAVE_VERSION, scenario };
}

function monthStartIso() {
  const el = document.getElementById("month-start");
  const v = el ? el.value : "";
  return /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : "";
}
// The start date used for QIF dates: the "Month starts on" date when set, else the first of this
// local month. Returns { iso, usedWhich } so the dialog can say which it used.
function qifStart() {
  const set = monthStartIso();
  if (set) return { iso: set, usedWhich: `the Month starts on date, ${set}` };
  const now = new Date();
  const iso = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-01`;
  return { iso, usedWhich: `the first day of this month, ${iso}` };
}

function downloadBlob(bytesOrText, name, type) {
  const blob = bytesOrText instanceof Uint8Array
    ? new Blob([bytesOrText], { type })
    : new Blob([bytesOrText], { type });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(a.href);
}

let dialog, liveRegion, linkWrap, linkField, badNote, startNote, actions;
let returnFocusTo = null;

function buildDialog() {
  dialog = document.createElement("dialog");
  dialog.id = "export-dialog";
  dialog.setAttribute("aria-labelledby", "export-h");
  dialog.innerHTML = `
    <h2 id="export-h">EXPORT THIS MONTH</h2>
    <p id="export-bad" class="export-bad" hidden></p>
    <div class="export-actions">
      <button id="export-link" class="btn btn-gold" type="button">COPY A LINK WITH THIS MONTH</button>
      <button id="export-qif" class="btn" type="button">SAVE AS QIF</button>
      <button id="export-floppy" class="btn" type="button">SAVE TO FLOPPY</button>
      <button id="export-print" class="btn" type="button">PRINT REGISTER</button>
    </div>
    <p class="export-note">The month travels inside the link, after the # sign. Browsers do not send that part to any server.</p>
    <p id="export-start" class="export-note"></p>
    <label id="export-field-wrap" class="export-field-wrap hidden">Link
      <input id="export-field" type="text" readonly aria-label="Month link, select and copy"></label>
    <p id="export-live" class="export-note" aria-live="polite"></p>
    <div class="export-foot">
      <button id="export-close" class="btn" type="button">CLOSE</button>
    </div>`;
  document.body.appendChild(dialog);
  liveRegion = dialog.querySelector("#export-live");
  linkWrap = dialog.querySelector("#export-field-wrap");
  linkField = dialog.querySelector("#export-field");
  badNote = dialog.querySelector("#export-bad");
  startNote = dialog.querySelector("#export-start");
  actions = {
    link: dialog.querySelector("#export-link"),
    qif: dialog.querySelector("#export-qif"),
    floppy: dialog.querySelector("#export-floppy"),
    print: dialog.querySelector("#export-print"),
  };

  dialog.querySelector("#export-link").addEventListener("click", onCopyLink);
  dialog.querySelector("#export-qif").addEventListener("click", onSaveQif);
  dialog.querySelector("#export-floppy").addEventListener("click", onSaveFloppy);
  dialog.querySelector("#export-print").addEventListener("click", onPrint);
  dialog.querySelector("#export-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener("close", () => { if (returnFocusTo) returnFocusTo.focus(); });
}

function validNow() {
  const st = window.__payday && window.__payday.state;
  return !!(st && st.valid && st.scenario);
}

function refreshDialogState() {
  const ok = validNow();
  for (const b of Object.values(actions)) b.disabled = !ok;
  badNote.hidden = ok;
  if (!ok) badNote.textContent = "This month has an error. Fix the register, then export.";
  linkWrap.classList.add("hidden");
  liveRegion.textContent = "";
  const s = qifStart();
  startNote.textContent = `SAVE AS QIF uses ${s.usedWhich}.`;
}

function openDialog() {
  returnFocusTo = document.getElementById("btn-export");
  refreshDialogState();
  dialog.showModal();
}

async function onCopyLink() {
  const st = window.__payday.state;
  const link = SHARE_LINK_BASE + encodeMonth(st.scenario);
  if (link.length > MAX_LINK) {
    liveRegion.textContent = "This month is too big for a link. Use SAVE and send the file.";
    return;
  }
  let copied = false;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(link);
      copied = true;
    }
  } catch { copied = false; }
  if (copied) {
    linkWrap.classList.add("hidden");
    liveRegion.textContent = "Link copied.";
  } else {
    linkField.value = link;
    linkWrap.classList.remove("hidden");
    linkField.focus();
    linkField.select();
    liveRegion.textContent = "Here is your month link, select and copy it.";
  }
}

function onSaveQif() {
  const st = window.__payday.state;
  const s = qifStart();
  const qif = scenarioToQif(st.scenario, s.iso);
  startNote.textContent = `SAVE AS QIF used ${s.usedWhich}.`;
  downloadBlob(qif, "payday-replay.qif", "application/qif");
  liveRegion.textContent = `Saved payday-replay.qif using ${s.usedWhich}.`;
}

function onSaveFloppy() {
  const st = window.__payday.state;
  const s = qifStart();
  const qif = scenarioToQif(st.scenario, s.iso);
  const jsn = JSON.stringify(saveEnvelope(st.scenario), null, 2);
  const readme = [
    "PAYDAY REPLAY FLOPPY",
    "",
    "This 3.5-inch disk image holds one month from Payday Replay.",
    "  PAYDAY.QIF  the month as a Quicken bank file",
    "  PAYDAY.JSN  the Payday Replay save file",
    `Build ${BUILD}.`,
    "Written entirely in your web browser. Nothing left your device.",
    "",
  ].join("\r\n");
  import("./exports.js?v=18").then(({ fat12Image }) => {
    if (typeof fat12Image !== "function") {
      liveRegion.textContent = "SAVE TO FLOPPY is not available in this build.";
      return;
    }
    let img;
    try {
      img = fat12Image([
        { name: "PAYDAY.QIF", data: new TextEncoder().encode(qif) },
        { name: "PAYDAY.JSN", data: new TextEncoder().encode(jsn) },
        { name: "README.TXT", data: new TextEncoder().encode(readme) },
      ]);
    } catch (e) {
      liveRegion.textContent = "Could not write the floppy: " + (e && e.message ? e.message : e);
      return;
    }
    downloadBlob(img, "payday-replay.img", "application/octet-stream");
    liveRegion.textContent = "Saved payday-replay.img (a 1.44 MB floppy image).";
  });
}

// --- printed register sheet ---
let sheet;
function ensureSheet() {
  if (sheet) return sheet;
  sheet = document.createElement("div");
  sheet.id = "print-sheet";
  document.body.appendChild(sheet);
  return sheet;
}
function buildSheet() {
  const st = window.__payday && window.__payday.state;
  if (!st || !st.scenario) return;
  const el = ensureSheet();
  const sc = st.scenario;
  const startIso = monthStartIso();
  // Each row's day, description, amount and the balance text already shown in the register.
  const regRows = [...document.querySelectorAll("#rows tr")];
  const bodyRows = regRows.map((tr) => {
    const dayInput = tr.querySelector('input[data-f="day"]');
    const day = dayInput ? dayInput.value : (tr.querySelector("td") ? tr.querySelector("td").textContent : "");
    const label = (tr.querySelector('input[data-f="label"]') || {}).value || "";
    const amount = (tr.querySelector('input[data-f="amount"]') || {}).value || "";
    const bal = tr.querySelector("output.balance");
    const balText = bal ? bal.textContent : "";
    const dayText = dayLabel(Number(day), startIso);
    return `<tr class="print-row"><td>${esc(dayText)}</td><td>${esc(label)}</td><td class="num">${esc(amount)}</td><td class="num">${esc(balText)}</td></tr>`;
  }).join("");
  const verdict = (document.getElementById("verdict") || {}).textContent || "";
  const message = (document.getElementById("message") || {}).textContent || "";
  const build = (document.querySelector('meta[name="payday-build"]') || {}).content || BUILD;
  el.innerHTML = `
    <h1>PAYDAY REPLAY &mdash; CHECK REGISTER</h1>
    <p class="print-meta">Month: ${esc(sc.name || "")}</p>
    <p class="print-meta">Starting balance: ${esc(sc.start_balance || "")}</p>
    <table>
      <thead><tr><th>Day</th><th>Description</th><th class="num">Amount</th><th class="num">Balance</th></tr></thead>
      <tbody>${bodyRows}</tbody>
    </table>
    <p class="print-verdict">${esc(verdict)}</p>
    <p class="print-meta">${esc(message)}</p>
    <p class="print-build">Build ${esc(build)}</p>`;
}
function esc(v) {
  return String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function onPrint() {
  buildSheet();
  dialog.close();
  window.print();
}

// --- EXPORT button in the register panel head ---
function addExportButton() {
  const head = document.querySelector(".register .panel-head");
  if (!head || document.getElementById("btn-export")) return;
  const btn = document.createElement("button");
  btn.id = "btn-export";
  btn.type = "button";
  btn.className = "btn btn-export";
  btn.textContent = "EXPORT";
  head.appendChild(btn);
  btn.addEventListener("click", () => { openDialog(); if (window.__payday && window.__payday.audio) try { window.__payday.audio.unlock(); } catch {} });
}

// Keep the dialog actions in step with the register's validity.
document.addEventListener("payday:refresh", () => { if (dialog && dialog.open) refreshDialogState(); });

// --- part C: BUILD A MONTH FROM THIS FILE, added to the import dialog ---
// Loaded on demand so Part A does not depend on the part C module existing.
function setupBuildMonthIfPresent() {
  import("./build-month.js?v=18")
    .then((m) => { if (m && typeof m.setupBuildMonth === "function") m.setupBuildMonth({ BUILD }); })
    .catch(() => { /* part C not present in this build */ });
}

// --- the #m= fragment: a month that rides inside the link ---
function fragmentMonth() {
  // Fragment is after #, parts split by &; find m=. fast may also be present.
  const hash = location.hash.startsWith("#") ? location.hash.slice(1) : location.hash;
  for (const part of hash.split("&")) {
    if (part.startsWith("m=")) return part.slice(2);
  }
  return null;
}
async function handleFragment() {
  const payload = fragmentMonth();
  if (payload === null) return;
  const st = window.__payday.state;
  const result = document.getElementById("result");
  const say = (msg) => {
    const m = document.getElementById("message");
    if (m) m.textContent = msg;
  };
  // A link never replaces a saved month by itself: hold the slot.
  st.deepActive = true;
  try {
    if (localStorage.getItem("payday-replay-slot")) st.slotHeld = true;
  } catch { /* storage blocked */ }

  const obj = decodeMonth(payload);
  if (obj === null) { say("That link does not hold a valid month."); return; }
  // Validate exactly as LOAD SAVE does, through the Python boundary.
  let out;
  try { out = JSON.parse(st.api.run_save(JSON.stringify(obj))); }
  catch { say("That link does not hold a valid month."); return; }
  if (!out.ok || !out.scenario) { say("That link does not hold a valid month."); return; }
  window.__payday.load(out.scenario, { touched: true });
  say("Opened a month from a link. It was checked like a save file.");
}

async function start() {
  // Wait until main() has set window.__payday and marked the body ready.
  await new Promise((resolve) => {
    if (document.body.dataset.ready === "1" && window.__payday) return resolve();
    const obs = new MutationObserver(() => {
      if (document.body.dataset.ready === "1" && window.__payday) { obs.disconnect(); resolve(); }
    });
    obs.observe(document.body, { attributes: true, attributeFilter: ["data-ready"] });
  });
  buildDialog();
  addExportButton();
  ensureSheet();
  window.addEventListener("beforeprint", buildSheet);
  setupBuildMonthIfPresent();
  await handleFragment();
}

start();
