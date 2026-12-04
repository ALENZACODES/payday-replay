// Payday Replay interface. All money math happens in Python (docs/py); this file only draws.
// One build number stamps every fetch so a new deploy never serves a stale mix of files.
const BUILD = "16";
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const PY_FILES = ["model.py", "engine.py", "optimizer.py", "bills.py", "api.py", "rescue.py", "odds.py"];
const SLOT_KEY = "payday-replay-slot";
const $ = (id) => document.getElementById(id);
// All user-supplied strings go through esc() before touching innerHTML.
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
import "./files.js?v=16";

import "./headline.js?v=16";
import "./transport.js?v=16";
import { createAudio } from "./audio.js?v=16";
import "./extra-life.js?v=16";
import { setupBills } from "./bills.js?v=16";
import { qifToRows } from "./bills.js?v=16";
import { replayShortNote, dailyRows, parseDeepLink, buildDeepLink, dayLabel, replayBalanceNote, ghostBoredNote, cushionVerdictNote, resultScrollTarget, slotWriteAllowed, rowsKey, customBufferProblem, buildPlanText } from "./rules.js?v=16";
const audio = createAudio();
const sfx = audio.fx;
const state = { scenario: null, result: null, mode: "original", api: null, valid: false, baseline: null, played: false, stress: null, sampleId: null, slotHeld: false };

// A month counts as worked on when the user has edited it, changed the Ghost Mode delay or pressed REPLAY
// since it was loaded or saved. Loading the sample, a starter month or a save over a month like that asks
// first, so nothing is lost by accident.
const fingerprint = (sc) => JSON.stringify([sc.start_balance, sc.horizon_days, sc.ghost_delay_days, sc.min_buffer || "0.00", sc.transactions]);
const isDirty = () => !!state.scenario && (state.played || state.baseline === null || fingerprint(state.scenario) !== state.baseline);
function confirmReplace(what) {
  if (!isDirty()) return Promise.resolve(true);
  const dlg = $("confirm-dialog");
  if (typeof dlg.showModal !== "function") return Promise.resolve(window.confirm(what));
  $("confirm-text").textContent = what;
  dlg.returnValue = "";
  return new Promise((resolve) => {
    dlg.addEventListener("close", () => resolve(dlg.returnValue === "yes"), { once: true });
    dlg.showModal();
  });
}

// Like confirmReplace but always asks, even when the month on screen is unedited. Used when the save
// slot is held open after a deep link: ticking the box must ask before replacing the saved month,
// whether or not the linked month has been changed (Requirement 10.16).
function confirmAlways(what) {
  const dlg = $("confirm-dialog");
  if (typeof dlg.showModal !== "function") return Promise.resolve(window.confirm(what));
  $("confirm-text").textContent = what;
  dlg.returnValue = "";
  return new Promise((resolve) => {
    dlg.addEventListener("close", () => resolve(dlg.returnValue === "yes"), { once: true });
    dlg.showModal();
  });
}

// ---------- money display (formatting only, values come from Python as cents) ----------
function money(c) {
  const s = c < 0 ? "-" : "";
  const a = Math.abs(c);
  return `${s}$${Math.floor(a / 100).toLocaleString("en-CA")}.${String(a % 100).padStart(2, "0")}`;
}
const dd = (n) => String(n).padStart(2, "0");

// Optional "Month starts on" calendar date (Requirement 6.42). Empty by default, so every caption
// stays exactly as before. It never affects money or balances, only how a day number is labelled.
function monthStartIso() {
  const el = $("month-start");
  return el ? el.value : "";
}
// "day 9" normally; "day 9 (Dec 12)" when a start date is set. Pure formatting via rules.js dayLabel.
const dayTag = (day) => dayLabel(day, monthStartIso());

// Bring the REPLAY result into view after a replay at every width, not only on a phone
// (Requirement 6.34). Respects prefers-reduced-motion by not animating the scroll. When the result
// box is taller than the viewport, centring it would push the verdict headline off the top, so the
// verdict headline is scrolled to the top of the viewport instead (Requirement 6.50, resultScrollTarget).
function scrollResultIntoView() {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const result = $("result");
  const verdict = $("verdict");
  const resultH = result.getBoundingClientRect().height;
  // The sticky controls bar can cover the bottom of the viewport, so the usable height for centring
  // the result box is the viewport minus that bar (scroll-padding-bottom matches the bar height). When
  // the box is taller than the usable area, centring would push the verdict above the top, so scroll
  // the verdict headline to the top instead (resultScrollTarget, Requirement 6.50, Part D).
  const bar = document.querySelector(".play .controls");
  const barH = bar ? bar.getBoundingClientRect().height : 0;
  const usableH = Math.max(1, innerHeight - barH);
  if (verdict && resultScrollTarget(resultH, usableH) === "verdict") {
    // Scroll the whole verdict headline into view at the top (scroll-margin-top: 12px in CSS).
    verdict.scrollIntoView(reduce ? { block: "start" } : { block: "start", behavior: "auto" });
    return;
  }
  result.scrollIntoView(reduce ? { block: "nearest" } : { block: "center" });
}

// The safety cushion in cents, from the scenario's min_buffer (dollars, e.g. "100.00"). 0 when unset.
// Used by the chart's cushion line and the warning colour on the replay low (Requirement 9.7, 9.8).
function bufferCentsNow() {
  const v = state.scenario && state.scenario.min_buffer;
  if (!v) return 0;
  return Math.round(parseFloat(v) * 100);
}

// The four preset cushion option values in the select. A min_buffer equal to one of these selects its
// preset option; any other value selects "Custom..." and fills the whole-dollar input (Requirement 9.11).
const BUFFER_PRESETS = ["0.00", "25.00", "50.00", "100.00"];
// Whole dollars from a min_buffer dollar string ("75.00" -> 75). No money math: it reads the dollar
// part of a value the engine will parse; the cents are always .00 for a whole-dollar cushion.
function bufferDollarsNow() {
  const v = state.scenario && state.scenario.min_buffer;
  if (!v) return 0;
  return Math.trunc(parseFloat(v));
}
// Set the cushion select and the custom input from the scenario's min_buffer. A preset shows its
// option and hides the custom input; a non-preset whole dollar shows "Custom..." with the number.
function paintBuffer() {
  const sel = $("buffer"), wrap = $("buffer-custom-wrap"), input = $("buffer-custom");
  if (!sel) return;
  const mb = (state.scenario && state.scenario.min_buffer) || "0.00";
  if (BUFFER_PRESETS.includes(mb)) {
    sel.value = mb;
    if (wrap) wrap.hidden = true;
    if (input) { input.value = ""; input.removeAttribute("aria-invalid"); input.removeAttribute("aria-describedby"); }
  } else {
    sel.value = "custom";
    if (wrap) wrap.hidden = false;
    if (input) { input.value = String(bufferDollarsNow()); input.removeAttribute("aria-invalid"); input.removeAttribute("aria-describedby"); }
  }
}

// Validate the custom cushion input and apply it. A whole dollar 0..1000 sets min_buffer (dollars,
// e.g. "75.00") and recomputes; anything else shows the field's real error with aria-invalid and
// leaves the last good cushion in force (Requirement 9.11). The engine parses the dollar string, so
// no cents math happens here.
function applyCustomBuffer() {
  state.deepActive = false;
  const input = $("buffer-custom");
  if (!input) return;
  const raw = input.value;
  const problem = customBufferProblem(raw);
  if (problem) {
    _markInput(input, true, problem);
    return;   // keep the last good cushion; do not touch state.scenario.min_buffer
  }
  _markInput(input, false);
  const n = Number(String(raw).trim());
  if (n === 0) delete state.scenario.min_buffer;
  else state.scenario.min_buffer = `${n}.00`;
  state.mode = "original"; refresh();
}

// COPY SHARE LINK (Requirement 10.13). Build a deep link for the current state with buildDeepLink
// (pure, in rules.js), copy it with the clipboard API, and announce it in a polite live region. A
// hand-edited month (no sample id, or edited away from a sample) cannot carry its rows in a deep
// link, so we still copy the sample/settings link but say the link covers samples and settings.
async function shareLink() {
  const bufferDollars = bufferCentsNow() / 100;   // 0, 25, 50 or 100
  // The link names the sample on screen only while its rows are unchanged from the sample as loaded
  // (Requirement 10.17), whatever the Ghost Mode delay, cushion, start date or REPLAY state. rowsKey
  // ignores those settings, so isDirty() (true after REPLAY or a delay change) no longer hides the
  // sample identity.
  const isSample = !!state.sampleId && rowsKey(state.scenario) === state.sampleRows;
  const st = {
    sample: isSample ? state.sampleId : "demo",
    delay: state.scenario ? state.scenario.ghost_delay_days : 0,
    buffer: bufferDollars,
    replay: state.mode === "replay",
    start: monthStartIso() || null,
  };
  const url = buildDeepLink(st);
  const live = $("share-live");
  const extra = isSample ? "" : " Share links cover the sample months and settings, not your own rows.";
  let copied = false;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(url);
      copied = true;
    }
  } catch { copied = false; }
  const wrap = $("share-field-wrap"), field = $("share-field");
  if (copied) {
    wrap.classList.add("hidden");
  } else {
    // No clipboard: reveal a read-only field with the link selected so the user can copy it.
    field.value = url;
    wrap.classList.remove("hidden");
    field.focus(); field.select();
  }
  if (live) live.textContent = (copied ? "Link copied." : "Here is your share link, select and copy it.") + extra;
  sfx.blip();
}

// SAVE PLAN (Requirement 6.53). Show or hide the download button.
function setPlanVisible(on) {
  const btn = $("btn-plan");
  if (btn) btn.classList.toggle("hidden", !on);
}
// Cushion label as the tile would read it ("$0", "$75", "$1,000"), from the current min_buffer.
// No money math: it formats a whole-dollar count the engine already holds.
function cushionLabel() {
  const d = bufferDollarsNow();
  return `$${d.toLocaleString("en-CA")}`;
}
// Build the plan text from strings the engine returned or the page already shows, then download it.
// buildPlanText (rules.js) does the formatting; this only gathers the already-shown strings and the
// move days, with calendar labels via dayTag when "Month starts on" is set. No money math here.
function savePlan() {
  if (!state.result || state.mode !== "replay") return;
  const rep = state.result.replay;
  if (!rep || !rep.feasible || !rep.moves || rep.moves.length === 0) return;
  const read = (id) => { const el = $(id); const b = el && el.querySelector("b"); return b ? b.textContent.trim() : ""; };
  const ctx = {
    name: state.scenario.name,
    delayDays: state.scenario.ghost_delay_days,
    cushionLabel: cushionLabel(),
    verdict: $("verdict").textContent.trim(),
    onTimeLow: read("s-on"),
    ghostLow: read("s-ghost"),
    replayLow: read("s-replay"),
    ending: read("s-end"),
    moves: rep.moves.map((m) => ({
      label: m.label, fromDay: m.from_day, toDay: m.to_day,
      fromLabel: dayTag(m.from_day), toLabel: dayTag(m.to_day),
    })),
  };
  const text = buildPlanText(ctx);
  const blob = new Blob([text], { type: "text/plain" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "payday-replay-plan.txt" });
  a.click(); URL.revokeObjectURL(a.href); sfx.save();
}
function setupSoundButton() {
  const soundBtn = $("btn-sound");
  const paintSound = () => {
    const on = audio.isEnabled();
    soundBtn.setAttribute("aria-pressed", String(on)); soundBtn.textContent = on ? "SOUND ON" : "SOUND OFF";
  };
  if (!audio.supported()) {
    soundBtn.disabled = true; soundBtn.textContent = "NO AUDIO"; soundBtn.title = "This browser has no Web Audio";
    return;
  }
  paintSound(); audio.onChange(paintSound);
  soundBtn.addEventListener("click", () => { if (audio.toggle()) sfx.blip(); });
}
setupSoundButton();

// ---------- boot screen: the old green register comes back to life ----------
const BOOT = [
  "HOME LEDGER SYSTEM  (C) 1986",
  "CHECK REGISTER ....... OK",
  "BALANCE FORWARD ...... OK",
  "",
  "WARNING: THIS PROGRAM ONLY KNOWS THE PAST.",
  "",
  "RESURRECTING WITH PYTHON ...",
];
async function boot(pyReady, auto = false) {
  const el = $("boot-text"), fill = $("boot-fill");
  const fast = matchMedia("(prefers-reduced-motion: reduce)").matches || location.hash.includes("fast");
  for (let i = 0; i < BOOT.length; i++) {
    el.textContent += BOOT[i] + "\n";
    fill.style.width = `${Math.round(((i + 1) / (BOOT.length + 2)) * 100)}%`;
    if (!fast) await new Promise((r) => setTimeout(r, 380));
  }
  await pyReady;
  el.textContent += "PYTHON RUNTIME ....... READY\nGHOST TIMELINES ...... ARMED";
  fill.style.width = "100%";
  if (!fast) await new Promise((r) => setTimeout(r, 500));
  $("boot").classList.add("color");
  el.classList.add("hidden");
  document.querySelector(".boot-bar").classList.add("hidden");
  $("boot-title").classList.remove("hidden");
  $("title-art").classList.remove("hidden");
  const start = $("start");
  start.classList.remove("hidden");
  // Deep link: advance on our own once Python is ready, no PRESS START click. Sound stays locked
  // until the first real key or pointer gesture, which a one-shot listener then unlocks, because
  // browsers block audio before a gesture.
  if (auto) {
    state.startedByKeyboard = false; // a deep link had no keyboard gesture, so no skip link over the title
    $("boot").classList.add("hidden");
    const unlockOnce = () => { audio.unlock(); sfx.start(); audio.music.start(); };
    window.addEventListener("keydown", unlockOnce, { once: true });
    window.addEventListener("pointerdown", unlockOnce, { once: true });
    return;
  }
  start.focus();
  return new Promise((resolve) => start.addEventListener("click", (e) => {
    // detail is 0 for a keyboard "click" (Enter or Space) and 1 or more for a mouse or touch tap
    state.startedByKeyboard = e.detail === 0;
    $("boot").classList.add("hidden"); audio.unlock(); sfx.start(); audio.music.start(); resolve();
  }, { once: true }));
}

// ---------- Python runtime ----------
async function fetchModule(f) {
  const r = await fetch(`py/${f}?v=${BUILD}`);
  if (!r.ok) throw new Error(`Failed to load ${f}: ${r.status}`);
  return r.text();
}
async function loadPython() {
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: PYODIDE });
  py.FS.mkdirTree("/home/pyodide/payday");
  // Load all modules in parallel
  const sources = await Promise.all(PY_FILES.map(fetchModule));
  for (let i = 0; i < PY_FILES.length; i++) {
    py.FS.writeFile(`/home/pyodide/payday/${PY_FILES[i]}`, sources[i]);
  }
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide/payday')");
  state.api = py.pyimport("api");
  state.py = py;   // add-on modules import their own Python modules from here
  window.__paydayPython = py.runPython("import sys; sys.version.split()[0]");
}

// ---------- analyze (item 7: clear stale results when invalid) ----------
function analyze(quiet = false) {
  const out = JSON.parse(state.api.run(JSON.stringify(state.scenario)));
  state.valid = out.ok;
  if (!out.ok) {
    if (!quiet) showErrors(out.errors);
    state.errors = out.errors;
    markInvalidFields(out.errors);
    // Clear stale results when invalid (item 7)
    state.result = null;
    setReplayEnabled(false);
    setSaveEnabled(false);
    return false;
  }
  hideErrors();
  state.errors = [];
  markInvalidFields([]);
  state.result = out;
  setReplayEnabled(canReplay());
  setSaveEnabled(true);
  return true;
}

// Invalid field marking (Requirement 6.25). The API returns readable error strings; this maps each
// one to the input it concerns and sets aria-invalid="true" plus aria-describedby at a per-field
// "Check the red box" message, and clears both when the field is fixed. The red outline is CSS on
// [aria-invalid="true"], so the cue is an outline plus text, never colour alone.
function _fieldMsgNode(input) {
  // One shared message node per input, created on demand and reused.
  let id = input.dataset.invmsg;
  if (id && document.getElementById(id)) return document.getElementById(id);
  id = `inv-${Math.random().toString(36).slice(2, 9)}`;
  const n = document.createElement("span");
  n.id = id; n.className = "field-error";
  input.dataset.invmsg = id;
  input.insertAdjacentElement("afterend", n);
  return n;
}
function _markInput(input, bad, msg) {
  if (!input) return;
  if (bad) {
    const n = _fieldMsgNode(input);
    // Item 6.38: announce the real error for the field, not a generic "Check the red box".
    n.textContent = msg || "This field needs fixing.";
    input.setAttribute("aria-invalid", "true");
    input.setAttribute("aria-describedby", n.id);
  } else {
    input.removeAttribute("aria-invalid");
    input.removeAttribute("aria-describedby");
  }
}
function markInvalidFields(errors) {
  // Global fields first.
  const text = errors.join("\n");
  // Item 6.38: each field carries the real, readable error for that field, not "Check the red box".
  const FIELD_MSG = {
    amount: "Amount needs a plain dollar amount, at most 2 decimals, like 12.34 or -95.00.",
    day: "Day must be a whole number from 1 to the Days value.",
    label: "Description cannot be empty.",
    alt_day: "A flexible expense needs one alternative day, different from its own day.",
    start: "Starting balance needs a plain dollar amount, at most 2 decimals, like 540.00.",
    horizon: "Days must be a whole number between 7 and 60.",
    buffer: "Safety cushion must be a whole dollar amount from 0 to 1000.",
  };
  _markInput($("start-bal"), /Starting balance:/.test(text), FIELD_MSG.start);
  _markInput($("horizon"), /Days must be between/.test(text), FIELD_MSG.horizon);
  const bufSel = $("buffer");
  if (bufSel) _markInput(bufSel, /Safety cushion/.test(text), FIELD_MSG.buffer);
  // Per-row fields: match each row's errors by the label/day prefix the engine builds, then the
  // keyword that names the field. A fixed field clears because its error is gone from the list.
  const sc = state.scenario;
  if (!sc) return;
  document.querySelectorAll("#rows tr").forEach((tr) => {
    const t = sc.transactions[+tr.dataset.i];
    if (!t) return;
    const lbl = String(t.label || "").trim().slice(0, 40);
    const prefix = lbl ? (t.day !== undefined && t.day !== null && t.day !== "" ? `${lbl} (day ${t.day})` : lbl) : `Row ${+tr.dataset.i + 1}`;
    // Errors belonging to this row: either the label/day prefix, or "Row N" when the label is empty.
    const mine = errors.filter((e) => e.startsWith(prefix + ":") || e.startsWith(prefix + " ") || e.startsWith(`Row ${+tr.dataset.i + 1}:`) || e.startsWith(`Row ${+tr.dataset.i + 1} `));
    const joined = mine.join("\n");
    _markInput(tr.querySelector('[data-f="amount"]'), /amount|income must be|expenses must be/.test(joined), FIELD_MSG.amount);
    _markInput(tr.querySelector('[data-f="day"]'), /: day must be between|day must be a whole number/.test(joined), FIELD_MSG.day);
    _markInput(tr.querySelector('[data-f="label"]'), /label is empty/.test(joined), FIELD_MSG.label);
    const altIn = tr.querySelector('[data-f="alt_day"]');
    if (altIn) _markInput(altIn, /alternative day|flexible expense needs/.test(joined), FIELD_MSG.alt_day);
  });
}

// Replay is only enabled when valid and every flexible row has an alt_day
function canReplay() {
  if (!state.valid || !state.scenario) return false;
  for (const t of state.scenario.transactions) {
    if (t.kind === "flexible" && !t.alt_day) return false;
  }
  return true;
}
function setReplayEnabled(on) {
  const btn = $("btn-replay");
  btn.disabled = !on;
  if (!on) {
    btn.title = !state.valid ? "Fix validation errors first"
      : "Enter an alternative day for each flexible expense first";
  } else {
    btn.title = "";
  }
}
function setSaveEnabled(on) {
  $("btn-save").disabled = !on;
}

// ---------- register editor ----------
function rowHtml(t, i, pos = i) {
  const kinds = ["fixed", "flexible", "income"].map((k) =>
    `<option value="${k}" ${t.kind === k ? "selected" : ""}>${k[0].toUpperCase() + k.slice(1)}</option>`).join("");
  // accessible name includes the row label so each input is uniquely identified
  const lbl = esc(t.label || `Row ${pos + 1}`);
  return `<tr class="${esc(t.kind)}" data-i="${i}" data-id="${esc(t.id)}">
    <td class="day" data-th="DAY">
      <input aria-label="Day for ${lbl}" data-f="day" type="number" min="1" value="${esc(t.day)}">
      <span class="day-preview" aria-hidden="true"></span>
    </td>
    <td class="desc" data-th="DESCRIPTION"><input aria-label="Description for row ${pos + 1}" data-f="label" maxlength="40" value="${esc(t.label)}"></td>
    <td class="amt" data-th="AMOUNT"><input aria-label="Amount for ${lbl}" data-f="amount" inputmode="decimal" value="${esc(t.amount)}"></td>
    <td class="bal" data-th="BALANCE"><output class="balance" aria-label="Balance after ${lbl}"></output></td>
    <td class="kind" data-th="TYPE"><select aria-label="Type for ${lbl}" data-f="kind">${kinds}</select></td>
    <td class="alt" data-th="${t.kind === "income" ? "CAN BE LATE" : "MOVE TO"}">${t.kind === "income"
      ? `<label class="late"><input type="checkbox" data-f="delayable" aria-label="Ghost Mode can delay ${lbl}" ${t.delayable === false ? "" : "checked"}><span class="late-txt" aria-hidden="true">can be late</span></label>`
      : `<input aria-label="Alternative day for ${lbl}" data-f="alt_day" type="number" min="1"
      value="${t.kind === "flexible" ? esc(t.alt_day ?? "") : ""}"
      placeholder="${t.kind === "flexible" ? "day?" : ""}"
      ${t.kind === "flexible" ? "" : "disabled"}>`}</td>
    <td class="rm"><button class="del" type="button" aria-label="Remove ${lbl}" data-del="${i}">X</button></td></tr>`;
}

// Keep track of the focused element's data-i and data-f so we can restore focus after re-render
let _focusKey = null;
function saveFocus() {
  const el = document.activeElement;
  if (!el) return;
  const tr = el.closest("#rows tr");
  if (tr) {
    _focusKey = { i: tr.dataset.i, f: el.dataset.f ? el.dataset.f : (el.dataset.del !== undefined ? "del" : null) };
  } else {
    _focusKey = null;
  }
}
function restoreFocus() {
  if (!_focusKey) return;
  const tr = document.querySelector(`#rows tr[data-i="${_focusKey.i}"]`);
  if (!tr) return;
  const el = _focusKey.f === "del"
    ? tr.querySelector(".del")
    : tr.querySelector(`[data-f="${_focusKey.f}"]`);
  if (el) el.focus({ preventScroll: true });
  _focusKey = null;
}

// Rows read in the order the engine posts them: by effective day, bills before deposits, then as entered.
// In the replay view a moved purchase sits on its proposed day, while its own Day box keeps the original day.
function movedDays() {
  const m = {};
  if (state.mode === "replay" && state.result) for (const x of state.result.replay.moves) m[x.id] = x.to_day;
  return m;
}
function rowOrder() {
  const moved = movedDays();
  const eff = (t) => (t.id in moved ? moved[t.id] : t.day);
  return state.scenario.transactions.map((t, i) => [t, i])
    .sort((a, b) => eff(a[0]) - eff(b[0]) || (a[0].kind === "income") - (b[0].kind === "income") || a[1] - b[1]);
}
function ensureOrder() {
  const want = rowOrder().map(([, i]) => String(i)).join(",");
  const have = [...document.querySelectorAll("#rows tr")].map((tr) => tr.dataset.i).join(",");
  if (want !== have) { saveFocus(); renderRegister(); restoreFocus(); }
}
function renderRegister() {
  const sc = state.scenario;
  $("scenario-name").textContent = sc.name;
  $("start-bal").value = sc.start_balance;
  $("horizon").value = sc.horizon_days;
  // Safety cushion: default $0 when the scenario carries no buffer. Presets show their option; a
  // custom whole dollar shows "Custom..." with the number (Requirement 9.11).
  paintBuffer();
  const order = rowOrder();
  $("rows").innerHTML = order.map(([t, i], pos) => rowHtml(t, i, pos)).join("");
  markMoves();
  updateReplayHint();
}
// Running balance after each entry posts, on time. The numbers come from the Python engine (api.analyze), not from here.
function markBalances() {
  const replayView = state.mode === "replay" && state.result;
  const bals = state.result ? (replayView ? state.result.replay_row_balances : state.result.row_balances) : null;
  const head = document.getElementById("bal-head"), note = $("balance-note");
  if (head) head.innerHTML = replayView ? "Replay<br>balance" : "Original<br>balance";
  if (note) {
    note.textContent = !state.result ? ""
      : !replayView ? "Original balance: after each entry posts, on the dates you entered, paychecks on time. Press REPLAY to see the proposed schedule."
      : replayBalanceNote(state.result);
  }
  document.querySelectorAll("#rows tr").forEach((tr) => {
    const out = tr.querySelector("output.balance");
    if (!out) return;
    const c = bals ? bals[tr.dataset.id] : null;
    if (c === null || c === undefined) { out.textContent = "--"; out.className = "balance"; return; }
    out.textContent = money(c);
    out.className = "balance " + (c < 0 ? "neg" : "pos");
  });
}
function markMoves() {
  const moves = state.mode === "replay" && state.result ? state.result.replay.moves : [];
  document.querySelectorAll("#rows tr").forEach((tr) => {
    const m = moves.find((x) => x.id === tr.dataset.id);
    tr.classList.toggle("moved", !!m);
    // Day input always shows the original day (item 6)
    const t = state.scenario.transactions[+tr.dataset.i];
    const dayIn = tr.querySelector('[data-f="day"]');
    dayIn.value = t.day;
    // Proposed day shown as "-> NN" in the preview span (item 6)
    const preview = tr.querySelector(".day-preview");
    if (m) {
      preview.textContent = `\u2192 ${dd(m.to_day)}`;
    } else {
      preview.textContent = "";
    }
  });
}

// Update the hint and validate the replay button state (item 5)
function updateReplayHint() {
  if (!state.scenario) return;
  const flexRows = state.scenario.transactions.filter((t) => t.kind === "flexible");
  const needsAlt = flexRows.filter((t) => !t.alt_day);
  const hint = $("register-hint");
  if (needsAlt.length > 0) {
    hint.innerHTML = `<b>&#9888;</b> Enter one alternative day for each flexible expense. Replay only considers dates you allow.`;
  } else if (flexRows.length === 0) {
    hint.innerHTML = `Mark a purchase <b>Flexible</b> and type the one day you would genuinely accept instead. Replay only considers dates you allow.`;
  } else {
    hint.textContent = `Mark a purchase Flexible and type the one day you would genuinely accept instead. Replay only considers dates you allow.`;
  }
  setReplayEnabled(canReplay() && state.valid);
}

let editTimer = null;

// Sign formatting only (no arithmetic): expenses always carry a minus, income never does.
function signed(raw, kind) {
  const s = String(raw ?? "").trim().replace(/^\$/, "");
  const bare = s.replace(/^[-+]/, "");
  if (!bare) return raw;
  return kind === "income" ? bare : bare.startsWith("-") ? "-" + bare.slice(1) : "-" + bare;
}

function onEdit(e) {
  const el = e.target, tr = el.closest("tr");
  if (!tr || !el.dataset.f) return;
  state.deepActive = false; // a real edit ends the deep-link hold on the save slot
  const t = state.scenario.transactions[+tr.dataset.i];
  const f = el.dataset.f;
  const done = e.type === "change"; // leaving the field — safe to show errors and tidy value

  let val = f === "delayable" ? el.checked
    : f === "day" || f === "alt_day" ? (el.value === "" ? null : Number(el.value)) : el.value;

  // Item 2: Type decides sign — enforce on amount field
  if (f === "amount") {
    val = signed(val, t.kind);
    if (done) el.value = val; // tidy the displayed value on blur
  }

  if (val === t[f]) {
    // No change in stored value. If the user just left the field, run a validation pass now.
    if (done) { clearTimeout(editTimer); state.mode = "original"; refresh(); }
    return;
  }

  t[f] = val;

  if (f === "kind") {
    // Item 2: switching type adjusts the sign
    t.amount = signed(t.amount, t.kind);
    if (t.kind === "income") {
      t.delayable = true;
    } else {
      delete t.delayable;
    }
    // Item 5: switching to flexible requires user to enter alt_day; clear it when leaving flexible
    if (t.kind === "flexible") {
      t.alt_day = null; // require explicit entry (item 5)
    } else {
      delete t.alt_day;
    }
    saveFocus();
    renderRegister();
    restoreFocus();
  }

  if (f === "alt_day" && t.kind !== "flexible") return; // defensive

  clearTimeout(editTimer);
  // Item 4: on input, validate quietly (don't show errors); on change/blur show errors
  editTimer = setTimeout(() => { state.mode = "original"; refresh(done ? false : true); }, done ? 0 : 250);
}

// ---------- chart ----------
function stepPath(tl, start, x, y) {
  let d = `M${x(0)},${y(start)}`;
  tl.lows.forEach((lo, i) => {
    d += ` L${x(i)},${y(lo)} L${x(i + 0.5)},${y(lo)} L${x(i + 0.5)},${y(tl.ends[i])} L${x(i + 1)},${y(tl.ends[i])}`;
  });
  return d;
}
function renderChart() {
  // Item 1: use narrower viewBox when chart element is narrow (mobile)
  const chartEl = $("chart");
  const elWidth = chartEl.getBoundingClientRect().width || 960;
  const W = elWidth < 560 ? 560 : 960;
  const H = 400, R = 20, T = 24, B = 44;
  // Units per screen pixel. Labels are sized in screen pixels so they stay readable on a phone.
  const u = Math.max(1, W / elWidth);
  const fs = (px) => Math.round(px * u);
  const L = Math.max(92, Math.round(8 * 0.42 * fs(20)) + 14);
  const r = state.result;
  const showReplay = state.mode === "replay";
  // Safety cushion in cents (Requirement 9.7, 9.8): drives the dashed cushion line and the
  // warning colour on the replay low when the replay worst balance sits below it.
  const bufferCents = bufferCentsNow();
  const lines = [];
  const [on, ghost] = r.baseline;
  const [ron, rghost] = r.replay.timelines;
  const replayBelowCushion = showReplay && r.replay.worst < bufferCents;
  const replayColor = replayBelowCushion ? "#FF8994" : "#72E0B4";
  lines.push({ tl: on, color: "#F9DC89", dash: "", label: "On time", dim: showReplay });
  const lateCount = state.scenario.transactions.filter((t) => t.kind === "income" && t.delayable !== false).length;
  const ghostLabel = lateCount === 0
    ? "Ghost: no paycheck is marked CAN BE LATE"
    : `Ghost: ${lateCount === 1 ? "paycheck" : lateCount + " paychecks"} ${r.ghost_delay} day${r.ghost_delay !== 1 ? "s" : ""} late`;
  if (ghost) lines.push({ tl: ghost, color: "#B6A4FF", dash: "10 6", label: ghostLabel, dim: showReplay });
  if (showReplay) {
    lines.push({ tl: ron, color: replayColor, dash: "", label: "Replay on time" });
    if (rghost) lines.push({ tl: rghost, color: replayColor, dash: "10 6", label: "Replay ghost" });
  }
  const all = lines.flatMap((l) => [...l.tl.lows, ...l.tl.ends]).concat([r.start, 0]);
  if (bufferCents > 0) all.push(bufferCents);
  let lo = Math.min(...all), hi = Math.max(...all);
  // Room under the lowest point for the 44 px ghost, so it never sits on the day labels.
  const pad = Math.max(2000, (hi - lo) * 0.08);
  const padLow = Math.max(pad, ((hi - lo + pad) * 64) / (H - T - B - 64));
  lo -= padLow; hi += pad;
  const n = r.horizon;
  const x = (d) => L + (d / n) * (W - L - R);
  const y = (c) => T + ((hi - c) / (hi - lo)) * (H - T - B);
  let s = `<svg viewBox="0 0 ${W} ${H}" data-w="${W}" data-h="${H}" data-l="${L}" data-r="${R}" data-t="${T}" data-b="${B}" data-n="${n}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">`;
  s += `<rect x="${L}" y="${y(0)}" width="${W - L - R}" height="${H - B - y(0)}" fill="#FF8994" opacity="0.12"/>`;
  for (let d = 0; d <= n; d += 1) s += `<rect x="${x(d) - 1}" y="${H - B}" width="2" height="${d % 5 === 0 ? 10 : 5}" fill="#425475"/>`;
  // Item 6.28: at narrow widths the day labels would collide, so thin them. The screen gap between
  // two adjacent multiple-of-five ticks (in CSS pixels) tells us how many to skip, and the "Start"
  // label is shortened to "0" when a full word would run into the next tick.
  const scale = elWidth / W;
  const tickGapPx = ((5 / n) * (W - L - R)) * scale;   // CSS px between D05, D10, ... ticks
  const labelStep = tickGapPx < 56 ? 10 : 5;           // one label per 10 days when tight
  const shortStart = tickGapPx < 56;
  for (let d = labelStep; d <= n; d += labelStep) {
    // Item 6.37: the last day label (e.g. D30) is anchored to the end so it is not clipped by the SVG.
    const anchor = d === n ? "end" : "middle";
    s += `<text x="${x(d)}" y="${H - 12}" fill="#cfd6ea" font-family="VT323" font-size="${fs(20)}" text-anchor="${anchor}">D${dd(d)}</text>`;
  }
  // Item 8: Day 0 labeled as "Start" (shortened to "0" at narrow widths so it never overlaps D05/D10).
  s += `<text x="${x(0)}" y="${H - 12}" fill="#cfd6ea" font-family="VT323" font-size="${fs(20)}" text-anchor="${shortStart ? "start" : "middle"}">${shortStart ? "0" : "Start"}</text>`;
  const step = niceStep((hi - lo) / 5);
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    s += `<rect x="${L}" y="${y(v)}" width="${W - L - R}" height="1" fill="#2a3452"/>`;
    s += `<text x="${L - 8}" y="${y(v) + 6}" fill="#cfd6ea" font-family="VT323" font-size="${fs(20)}" text-anchor="end">${money(v).replace(".00", "")}</text>`;
  }
  s += `<rect x="${L}" y="${y(0) - 2}" width="${W - L - R}" height="4" fill="#FF8994"/>`;
  s += `<text x="${W - R - 4}" y="${y(0) - 8}" fill="#FF8994" font-family="VT323" font-size="${fs(20)}" text-anchor="end">ZERO</text>`;
  // Safety cushion line (Requirement 9.7): a dashed horizontal line at the cushion, labelled with the
  // amount in use, drawn only when the cushion is above $0 and in addition to the ZERO line.
  if (bufferCents > 0) {
    s += `<line x1="${L}" y1="${y(bufferCents)}" x2="${W - R}" y2="${y(bufferCents)}" stroke="#CFD6EA" stroke-width="2" stroke-dasharray="6 5"/>`;
    s += `<text x="${W - R - 4}" y="${y(bufferCents) - 8}" fill="#CFD6EA" font-family="VT323" font-size="${fs(20)}" text-anchor="end">CUSHION ${money(bufferCents).replace(".00", "")}</text>`;
  }
  lines.forEach((l) => {
    // Item 9: dim opacity raised from 0.28 to 0.65 for legibility
    s += `<path d="${stepPath(l.tl, r.start, x, y)}" fill="none" stroke="${l.color}" stroke-width="5" stroke-dasharray="${l.dash}" opacity="${l.dim ? 0.65 : 1}"/>`;
  });
  lines.filter((l) => !l.dim).forEach((l) => {
    const wd = l.tl.worst_day, cx = x(Math.max(wd - 0.75, 0)), cy = y(l.tl.worst);
    s += `<rect x="${cx - 7}" y="${cy - 7}" width="14" height="14" fill="${l.tl.worst < 0 ? "#FF8994" : l.color}" stroke="#070A14" stroke-width="3"/>`;
  });
  const g = showReplay ? rghost : ghost;
  if (g) {
    const gx = x(Math.max(g.worst_day - 0.75, 0)), gy = y(g.worst);
    // Below the low point when it is under zero, but never over the day labels; above it otherwise.
    let gyTop = g.worst < 0 ? gy + 12 : gy - 60;
    if (gyTop + 44 > H - B - 4) gyTop = gy - 60;
    gyTop = Math.max(T, gyTop);
    s += `<image href="assets/ghost.svg?v=${BUILD}" x="${gx - 22}" y="${gyTop}" width="44" height="44" style="image-rendering:pixelated"/>`;
  }
  s += "</svg>";
  $("chart").innerHTML = s;
  $("chart").setAttribute("aria-label", lines.filter((l) => !l.dim).map((l) => `${l.label}: worst ${money(l.tl.worst)} on day ${l.tl.worst_day}`).join(". "));
  $("legend").innerHTML = lines.map((l) => `<span style="opacity:${l.dim ? 0.65 : 1}"><i style="border-color:${l.color};border-top-style:${l.dash ? "dashed" : "solid"}"></i>${l.label}</span>`).join("");
}
// Daily balance table (text alternative to the chart). Values come from the Python timelines.
function renderDaily() {
  const table = $("daily-table");
  if (!table) return;
  const { columns, rows } = state.result && state.valid !== false ? dailyRows(state.result, state.mode === "replay") : { columns: [], rows: [] };
  table.tHead.innerHTML = columns.length
    ? `<tr><th scope="col">Day</th>${columns.map((c) => `<th scope="col">${esc(c.label)}</th>`).join("")}</tr>` : "";
  const startIso = monthStartIso();
  table.tBodies[0].innerHTML = rows.map((r) => {
    const lbl = dayLabel(r.day, startIso);
    // Keep the long-standing zero-padded "Day 09" when there is no start date; append the calendar
    // date in parentheses when there is (Requirement 6.42).
    const head = startIso && lbl.includes("(") ? `Day ${dd(r.day)} ${lbl.slice(lbl.indexOf("("))}` : `Day ${dd(r.day)}`;
    return `<tr><th scope="row">${esc(head)}</th>${r.cells.map((c) => `<td class="${c < 0 ? "neg" : ""}">${money(c)}</td>`).join("")}</tr>`;
  }).join("");
}
function niceStep(raw) {
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((v) => v >= raw);
}

// ---------- scores and result ----------
function setScore(id, cents, dim = false, warnBelow = null) {
  const b = $(id).querySelector("b");
  $(id).classList.toggle("dim", dim);
  if (cents === null) { b.textContent = "--"; b.className = ""; b.removeAttribute("data-long"); return; }
  b.textContent = money(cents);
  // Item 6.36: long amounts (for example -$1,020.00, nine glyphs) get a data-long marker so CSS can
  // shrink them to fit the tile at narrow widths, keeping white-space: nowrap on one line.
  setAmountLength(b);
  // warnBelow (Requirement 9.8): when the value is below the cushion, use the warning class even
  // when it is at or above zero, so a replay low under the cushion never reads as success-coloured.
  if (warnBelow !== null && cents < warnBelow) { b.className = "neg"; return; }
  b.className = cents < 0 ? "neg" : "pos";
}
// Mark a score amount with its glyph length so CSS can step the font size down for long strings.
function setAmountLength(b) {
  const len = (b.textContent || "").length;
  if (len >= 9) b.setAttribute("data-long", "xl");       // -$1,020.00 and longer
  else if (len >= 8) b.setAttribute("data-long", "l");   // -$130.00 / $1,020.00
  else b.removeAttribute("data-long");
}

function renderResult() {
  const r = state.result, [on, ghost] = r.baseline, rep = r.replay;
  const bufC = bufferCentsNow();
  // Before REPLAY the on-time and ghost lows follow the cushion too: a low above zero but under the
  // cushion is shown in the warning colour, not success green (Requirement 9.9).
  setScore("s-on", on.worst, state.mode === "replay", state.mode === "replay" ? null : bufC);
  setScore("s-ghost", ghost ? ghost.worst : null, state.mode === "replay", state.mode === "replay" ? null : bufC);
  setScore("s-replay", state.mode === "replay" ? rep.worst : null, state.mode !== "replay", bufC);

  // Item: ON-TIME ENDING label kept. baseline[1].ending is the late-payday ending.
  $("s-end").querySelector("b").textContent = money(on.ending);
  $("s-end").querySelector("b").className = "";
  setAmountLength($("s-end").querySelector("b"));
  // Second small line under the ending: the ghost (late payday) ending when that timeline is on screen.
  const endGhost = $("s-end-ghost");
  const ghostOwLabels = ghost ? (ghost.outside_window_labels || []) : [];
  if (ghost) {
    if (ghostOwLabels.length > 0) {
      // A delayed deposit fell past the horizon, so it is not in the ghost ending.
      const word = ghostOwLabels.length === 1 ? "paycheck lands" : "paychecks land";
      endGhost.textContent = `Late payday ending ${money(ghost.ending)} (${word} after day ${r.horizon}, not counted)`;
    } else {
      endGhost.textContent = `Late payday ending ${money(ghost.ending)}`;
    }
    endGhost.classList.remove("hidden");
  } else {
    endGhost.textContent = "";
    endGhost.classList.add("hidden");
  }

  // Item 8: update score labels — keep them short, put shortfall detail in proof/message
  $("s-on").querySelector("span").textContent = "ON-TIME LOW";
  $("s-ghost").querySelector("span").textContent = "GHOST LOW";
  $("s-replay").querySelector("span").textContent = "REPLAY LOW";

  const v = $("verdict"), moves = $("moves"), proof = $("proof");

  // Outside-window note (req 2.5)
  const owNote = $("outside-window-note");
  const owLabels = ghost ? (ghost.outside_window_labels || []) : [];
  if (owLabels.length > 0) {
    const names = owLabels.map((l) => `"${l}"`).join(", ");
    const plural = owLabels.length === 1 ? "deposit was" : "deposits were";
    owNote.textContent = `\u26A0 Ghost timeline: ${names} ${plural} delayed past day ${r.horizon} and left out.`;
    owNote.classList.remove("hidden");
  } else {
    owNote.classList.add("hidden");
  }

  if (state.mode !== "replay") {
    const short = r.worst_before < 0;
    const cushion = cushionVerdictNote(r.worst_before, bufC);
    // Item 11: ghost-voice copy for LOOKING SAFE and READY.
    // Requirement 9.9: before REPLAY the cushion counts too, so a low above zero but under the
    // cushion shows the under-cushion warning and colour, not the green LOOKING SAFE.
    const underCushion = !short && cushion.warn;
    v.textContent = short ? "SHORTFALL AHEAD" : underCushion ? cushion.verdict : "LOOKING SAFE... FOR NOW";
    v.className = "verdict " + (short || underCushion ? "bad" : "clear");
    const worstTl = ghost && ghost.worst < on.worst ? ghost : on;
    // Item 8: shortfall days in message
    const days = (n) => `${n} day${n !== 1 ? "s" : ""}`;
    let sfDays = "";
    if (ghost && ghost.shortfall_days !== on.shortfall_days) {
      sfDays = `. Below zero for ${days(on.shortfall_days)} on time and ${days(ghost.shortfall_days)} if the paycheck is late`;
    } else if (worstTl.shortfall_days > 0) {
      sfDays = ` with ${days(worstTl.shortfall_days)} below zero`;
    }
    $("message").textContent = short
      ? `Worst point: ${money(worstTl.worst)} on ${dayTag(worstTl.worst_day)}${worstTl === ghost ? " if the paycheck is late" : ""}${sfDays}.${state.scenario.transactions.some((t) => t.kind === "flexible") ? " Press Replay to look for a safe schedule." : " Mark a purchase Flexible and give it one other day, then Replay can help."}`
      : underCushion
        ? cushion.message
        : ghostBoredNote(state.scenario.ghost_delay_days);
    moves.innerHTML = ""; proof.textContent = "";
    $("shortfall").classList.add("hidden"); $("shortfall").innerHTML = "";
    setPlanVisible(false);
    const srd = $("s-replay-day"); if (srd) { srd.textContent = ""; srd.classList.add("hidden"); }
    return;
  }

  v.textContent = r.verdict;
  v.className = "verdict " + (rep.feasible ? "clear" : "bad");
  $("message").textContent = r.message;
  // REPLAY LOW text: when a start date is set, name the calendar date of the replay low's worst day
  // (Requirement 6.42). Hidden otherwise, so the tile is unchanged with no start date.
  const sRepDay = $("s-replay-day");
  if (sRepDay) {
    const startIso = monthStartIso();
    // rep.worst is the shown REPLAY LOW; find the timeline that holds it to get its day.
    const tls = rep && rep.timelines ? rep.timelines : [];
    const holder = tls.find((t) => t && t.worst === rep.worst) || tls[0];
    if (startIso && holder && typeof holder.worst_day === "number") {
      sRepDay.textContent = `lowest on ${dayLabel(holder.worst_day, startIso)}`;
      sRepDay.classList.remove("hidden");
    } else {
      sRepDay.textContent = "";
      sRepDay.classList.add("hidden");
    }
  }
  moves.innerHTML = rep.moves.map((m) => `<li>${esc(m.label)}: <span class="nowrap">Day ${dd(m.from_day)} to Day ${dd(m.to_day)}</span></li>`).join("");
  // SAVE PLAN (Requirement 6.53): shown only when the replay is feasible and has at least one move.
  // A NO SAFE REPLAY (infeasible) has no plan to save, even though its closest option lists moves.
  setPlanVisible(rep.feasible && rep.moves.length > 0);

  // Item 8: feasible_count and shortfall days in proof line
  const sameEnd = rep.timelines[0].ending === on.ending;
  const feasNote = rep.feasible_count !== undefined ? ` ${rep.feasible_count} feasible.` : "";
  const shortNote = replayShortNote(rep.timelines);
  proof.textContent =
    `${rep.schedules_checked.toLocaleString("en-CA")} permitted schedule${rep.schedules_checked === 1 ? "" : "s"} checked.${feasNote} ` +
    `${rep.changes} authorized change${rep.changes === 1 ? "" : "s"}.` +
    (sameEnd ? " Same ending balance." : "") + shortNote;

  // Buffer shortfall explanation: shown only when a cushion is set and no safe
  // replay exists. Informational, under the model's assumptions, never advice.
  const sf = r.shortfall;
  const sfBox = $("shortfall");
  if (sf && !rep.feasible) {
    // With no cushion the line is "below zero"; with one it names the cushion.
    const line = sf.buffer > 0 ? `your ${esc(money(sf.buffer))} cushion` : "zero";
    const head = sf.buffer > 0
      ? `With a ${esc(money(sf.buffer))} cushion, no schedule you allow stays at or above it. The closest option:`
      : "No schedule you allow stays at or above zero. The closest option:";
    sfBox.innerHTML =
      `<p class="sf-head">${head}</p>` +
      `<ul class="sf-list">` +
      `<li>Lowest achievable balance: <b>${esc(money(sf.lowest))}</b></li>` +
      `<li>First day below ${line}: <b>day ${esc(dd(sf.first_day))}</b></li>` +
      `<li>Days below ${line}: <b>${esc(sf.days)} day${sf.days === 1 ? "" : "s"}</b></li>` +
      `<li>Extra cash needed at the start of the month to stay at or above ${sf.buffer > 0 ? "the cushion" : "zero"}: <b>${esc(money(sf.cash_needed))}</b></li>` +
      `</ul>` +
      `<p class="sf-note">Informational only, under these assumptions. Not advice.</p>`;
    sfBox.classList.remove("hidden");
  } else {
    sfBox.innerHTML = "";
    sfBox.classList.add("hidden");
  }
}

// Item 7 + item 20: clear result panel when invalid
function clearResult() {
  // Say why the timeline is paused instead of showing a blank panel.
  const flexMissing = state.scenario && state.scenario.transactions.some((t) => t.kind === "flexible" && !t.alt_day);
  const why = flexMissing
    ? "Type one other day for each flexible purchase and the timeline comes back."
    : "One field needs fixing before the ghost can run the month. The field with the red outline shows what to change.";
  $("verdict").textContent = flexMissing ? "ONE MORE DAY NEEDED" : "REGISTER NEEDS A FIX";
  $("verdict").className = "verdict bad";
  $("message").textContent = why;
  $("moves").innerHTML = "";
  $("proof").textContent = "";
  setPlanVisible(false);
  $("shortfall").innerHTML = ""; $("shortfall").classList.add("hidden");
  $("outside-window-note").classList.add("hidden");
  $("chart").innerHTML = "";
  const note = document.createElement("p"); note.className = "chart-empty"; note.textContent = why;
  $("chart").appendChild(note);
  $("legend").innerHTML = "";
  if ($("stress-btns")) $("stress-btns").innerHTML = "";
  if ($("stress-max")) $("stress-max").textContent = "";
  state.stress = null;
  renderDaily();
  setScore("s-on", null); setScore("s-ghost", null); setScore("s-replay", null);
  markBalances();
  $("s-end").querySelector("b").textContent = "--";
  $("s-end").querySelector("b").className = "";
  $("s-end").querySelector("b").removeAttribute("data-long");
  const endGhostClear = $("s-end-ghost");
  if (endGhostClear) { endGhostClear.textContent = ""; endGhostClear.classList.add("hidden"); }
}

let wasNeg = null;
function refresh(quiet = false) {
  const ok = analyze(quiet);
  // The register hint follows every edit, so a fixed row clears "Enter one alternative day" at once.
  updateReplayHint();
  if (!ok) {
    clearResult();
    document.dispatchEvent(new CustomEvent("payday:refresh", { detail: { ok: false } }));   // add-on modules clear their blocks
    return false;
  }
  renderChart(); renderDaily(); renderResult(); ensureOrder(); markMoves(); markBalances(); renderStress(); saveSlot();
  document.dispatchEvent(new CustomEvent("payday:refresh", { detail: { ok: true } }));   // add-on modules redraw from window.__payday.state
  // A falling ghost tone when the balance newly goes below zero (not on the first reveal).
  const neg = state.result.worst_before < 0;
  if (wasNeg === false && neg) sfx.ghost();
  wasNeg = neg;
  return true;
}

// ---------- payday stress test row (Requirement 8) ----------
// All money math is in Python; this only formats what stress_test returns.
function renderStress() {
  const btns = $("stress-btns");
  const maxLine = $("stress-max");
  if (!state.valid || !state.scenario) {
    btns.innerHTML = ""; maxLine.textContent = ""; state.stress = null; return;
  }
  let out;
  try { out = JSON.parse(state.api.run_stress(JSON.stringify(state.scenario))); }
  catch { btns.innerHTML = ""; maxLine.textContent = ""; state.stress = null; return; }
  if (!out.ok) { btns.innerHTML = ""; maxLine.textContent = ""; state.stress = null; return; }
  state.stress = out;
  const current = state.scenario.ghost_delay_days;
  btns.innerHTML = out.rows.map((row) => {
    const tag = row.safe ? "SAFE" : "SHORT";
    const changes = row.changes === 0 ? "no moves" : `${row.changes} move${row.changes === 1 ? "" : "s"}`;
    const worst = money(row.worst);
    const label = `Paycheck ${row.delay === 0 ? "on time" : row.delay + " day" + (row.delay === 1 ? "" : "s") + " late"}: `
      + `${row.safe ? "safe" : "short"}, ${changes}, worst balance ${worst}`;
    return `<button type="button" class="stress-btn ${row.safe ? "safe" : "short"}" data-delay="${row.delay}"`
      + ` aria-pressed="${row.delay === current}" aria-label="${esc(label)}">`
      + `<span class="st-d">+${row.delay}</span>`
      + `<span class="st-tag">${tag}</span>`
      + `<span class="st-moves">${changes}</span>`
      + `<span class="st-worst">${worst}</span>`
      + `</button>`;
  }).join("");
  const msd = out.max_survivable_delay;
  maxLine.textContent = msd === null
    ? "Maximum survivable delay: not safe even on time"
    : `Maximum survivable delay: ${msd} day${msd === 1 ? "" : "s"}`;
}

// ---------- ghost delay buttons — built once, updated with aria-pressed (item 9) ----------
function renderDelay() {
  const container = $("delay-btns");
  const current = state.scenario.ghost_delay_days;
  // If buttons already exist, just update aria-pressed (keep DOM stable for keyboard focus)
  const existing = container.querySelectorAll("button");
  if (existing.length === 6) {
    existing.forEach((btn) => {
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.delay) === current));
    });
    return;
  }
  // Build once
  container.innerHTML = [0, 1, 2, 3, 4, 5].map((d) =>
    `<button type="button" data-delay="${d}" aria-pressed="${current === d}" aria-label="${d === 0 ? "Off" : d === 1 ? "1 day late" : d + " days late"}">${d === 0 ? "OFF" : "+" + d}</button>`).join("");
}

// ---------- save files and slot ----------
function download() {
  if (!state.result) return;
  const save = { format: "payday-replay-save", version: 1, saved: new Date().toISOString(), scenario: state.scenario,
    replay: state.result ? { verdict: state.result.verdict, moves: state.result.replay.moves, worst: state.result.replay.worst } : null };
  const blob = new Blob([JSON.stringify(save, null, 2)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "payday-replay-save.json" });
  a.click(); URL.revokeObjectURL(a.href); sfx.save();
  state.baseline = fingerprint(state.scenario);   // saved, so replacing it loses nothing
  state.played = false;
}
async function upload(file) {
  const text = await file.text();
  let out;
  try { out = JSON.parse(state.api.run_save(text)); }
  catch (e) { showErrors(["That file is not a Payday Replay save."], "BOO! THAT SAVE FILE CANNOT BE LOADED"); sfx.bad(); return; }
  if (!out.ok) { showErrors(out.errors, "BOO! THAT SAVE FILE CANNOT BE LOADED"); sfx.bad(); return; }
  // Load the scenario the engine validated, never a re-read of the file.
  if (!out.scenario) { showErrors(["That file is not a Payday Replay save."], "BOO! THAT SAVE FILE CANNOT BE LOADED"); sfx.bad(); return; }
  if (!(await confirmReplace("Load this save? The changes you made to the month on screen will be replaced. Press SAVE first if you want to keep them."))) return;
  load(out.scenario); sfx.load();
}

// Item 10: wrap localStorage in try/catch.
// The slot is written only when slotWriteAllowed is true (rules.js): the box is ticked, no deep link
// is driving the interface, and the slot is not being held open over a kept saved month. So a shared
// link never overwrites a kept saved month (Requirement 6.35, 10.12, 10.15, 10.16).
function saveSlot() {
  if (!slotWriteAllowed({ checked: $("slot").checked, deepActive: state.deepActive, held: state.slotHeld })) return;
  try { localStorage.setItem(SLOT_KEY, JSON.stringify(state.scenario)); } catch { /* storage blocked */ }
}

function load(sc, { touched = false, sampleId = null } = {}) {
  clearTimeout(editTimer);  // Item 6: cancel any pending edit timer
  state.scenario = JSON.parse(JSON.stringify(sc));
  state.baseline = touched ? null : fingerprint(state.scenario);
  state.sampleId = sampleId;   // which sample this is, for share links; null for a starter/loaded month
  // The rows of the sample as loaded, so a share link can tell whether they are still unchanged
  // (Requirement 10.17). Null for a starter or loaded month, which never names a sample.
  state.sampleRows = sampleId ? rowsKey(state.scenario) : null;
  state.played = false;
  state.mode = "original";
  renderRegister(); renderDelay(); refresh();
}
function blank() {
  return { name: "Starter month", start_balance: "1200.00", horizon_days: 30, ghost_delay_days: 0, transactions: [
    { id: "rent", label: "Rent", amount: "-700.00", day: 1, kind: "fixed" },
    { id: "pay1", label: "Paycheck", amount: "1000.00", day: 15, kind: "income", delayable: true }] };
}

// ---------- 1986 view: the same register as green text on black (display only, nothing recalculates) ----------
function setup1986() {
  const btn = $("btn-1986");
  btn.addEventListener("click", () => {
    const on = btn.getAttribute("aria-pressed") !== "true";
    btn.setAttribute("aria-pressed", String(on));
    document.querySelector(".register").classList.toggle("v1986", on);
    sfx.blip();
  });
}

// Turn 1986 VIEW on (used by the 1986 DEMO, which forces the view on).
function set1986ViewOn() {
  const btn = $("btn-1986");
  if (btn.getAttribute("aria-pressed") !== "true") {
    btn.setAttribute("aria-pressed", "true");
    document.querySelector(".register").classList.add("v1986");
  }
}

// Count recurring paycheck day-streams in a set of QIF rows (Requirement 6.54): income rows (a
// positive amount, or an income word) grouped by calendar day-of-month, kept when that day recurs in
// at least two months. No money math: the amount is only tested for its sign as written.
const QIF_INCOME_WORDS = ["payroll", "deposit", "salary", "refund", "interest", "transfer from", "transfer in", "from savings"];
function countQifPaychecks(rows) {
  const byDay = {};
  for (const r of rows) {
    const n = parseFloat(String(r.amount).replace(/,/g, ""));
    const desc = String(r.desc || "").toLowerCase();
    const income = n > 0 || QIF_INCOME_WORDS.some((w) => desc.includes(w));
    if (!income) continue;
    const day = Number(String(r.date).slice(8, 10));
    const month = String(r.date).slice(0, 7);
    (byDay[day] = byDay[day] || new Set()).add(month);
  }
  return Object.values(byDay).filter((months) => months.size >= 2).length;
}

// Turn QIF rows into the small CSV the Python importer reads, exactly as bills.js does. No money math:
// the amount string is passed through unchanged; the engine parses it to cents with decimal.Decimal.
function qifRowsToCsv(rows) {
  const esc = (v) => { const s = String(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const lines = ["Date,Description,Amount"];
  for (const r of rows) lines.push([r.date, r.desc, r.amount].map(esc).join(","));
  return lines.join("\n");
}

// 1986 DEMO (Requirement 6.54): one press reads the bundled QIF through the real import path, loads
// the resulting month, turns 1986 VIEW on, sets the paycheck 2 days late and runs REPLAY.
function setup1986Demo() {
  const btn = $("btn-1986-demo");
  if (!btn) return;
  const status = $("demo-1986-status");
  btn.addEventListener("click", async () => {
    audio.unlock(); sfx.blip();
    if (!(await confirmReplace("Load the 1986 resurrection demo? " +
      "Your changes to this month will be replaced. Press SAVE first if you want to keep them."))) return;
    if (status) status.textContent = "Reading a 1986-style QIF file in this browser...";
    let qifText, base;
    try {
      [qifText, base] = await Promise.all([
        fetch(`sample-1986.qif?v=${BUILD}`).then((r) => { if (!r.ok) throw new Error(); return r.text(); }),
        fetch(`sample-1986.json?v=${BUILD}`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }),
      ]);
    } catch {
      if (status) status.textContent = "The 1986 demo files could not be loaded. Check your connection.";
      sfx.bad(); return;
    }
    const rows = qifToRows(qifText);                     // same reader IMPORT BILLS uses
    const paychecks = countQifPaychecks(rows);
    const csv = qifRowsToCsv(rows);
    let billsOut, merged;
    try {
      billsOut = JSON.parse(state.api.run_bills(csv, "csv", "auto", "auto"));
      if (!billsOut.ok) throw new Error();
      const picked = billsOut.bills.map((b) => ({ label: b.name, amount: b.amount, day: b.day }));
      merged = JSON.parse(state.api.run_add_bills(JSON.stringify(base), JSON.stringify(picked)));
      if (!merged.ok) throw new Error();
    } catch {
      if (status) status.textContent = "The 1986 demo could not be read.";
      sfx.bad(); return;
    }
    const billCount = billsOut.bills.length;
    // Load the resulting month (touched, so it is treated as a worked-on month, not a pristine sample).
    load(merged.scenario, { touched: true });
    set1986ViewOn();
    // Set the paycheck 2 days late, then run REPLAY, in one press.
    state.scenario.ghost_delay_days = 2;
    state.played = true;
    state.mode = "replay";
    renderDelay();
    if (!refresh()) { state.mode = "original"; return; }
    state.result.replay.feasible ? sfx.clear() : sfx.bad();
    scrollResultIntoView();
    if (status) {
      status.textContent = `Read ${rows.length} QIF records from a 1986-style file, ` +
        `found ${billCount} bill${billCount === 1 ? "" : "s"} and ${paychecks} paycheck${paychecks === 1 ? "" : "s"}.`;
    }
  });
}

// ---------- three steps hint ----------
const STEPS_KEY = "payday-replay-steps-seen";
function hideSteps(remember) {
  $("steps").classList.add("hidden");
  if (remember) { try { localStorage.setItem(STEPS_KEY, "1"); } catch { /* storage blocked */ } }
}
function setupSteps() {
  let seen = false;
  try { seen = localStorage.getItem(STEPS_KEY) === "1"; } catch { /* storage blocked */ }
  if (seen) hideSteps(false);
  $("steps-x").addEventListener("click", () => { hideSteps(true); sfx.blip(); });
}

// ---------- Kiro evidence panel ----------
function setupEvidence() {
  const dlg = $("evidence-dialog");
  if (typeof dlg.showModal !== "function") { $("evidence-open").hidden = true; return; }
  $("evidence-open").addEventListener("click", async () => {
    sfx.blip();
    dlg.showModal();
    // Item 6.39: open at the top and focus the heading, never scrolled past it.
    dlg.scrollTop = 0;
    const h = $("evidence-h");
    if (h) { h.setAttribute("tabindex", "-1"); h.focus({ preventScroll: true }); }
    try {
      const r = await fetch(`kiro-share.json?v=${BUILD}`);
      if (!r.ok) throw new Error();
      const j = await r.json();
      $("evidence-share").textContent = `Counted from git up to commit ${j.commit}: Kiro session commits added ${j.code[0].toLocaleString()} of ${j.code[1].toLocaleString()} lines of code ` +
        `(${j.code[2]} percent) and ${j.tests[0].toLocaleString()} of ${j.tests[1].toLocaleString()} lines of tests (${j.tests[2]} percent). The session 6 commit is mixed (Kiro hit its free plan limit partway through), so its ${j.mixed ? j.mixed.code.toLocaleString() : "0"} code lines are not credited to Kiro. The first 12 tasks, the sound, IMPORT BILLS and the fixes between sessions were made outside Kiro.`;
    } catch { /* keep the plain sentence */ }
  });
  $("evidence-close").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
}

// ---------- errors ----------
function showErrors(list, heading = "BOO! THE REGISTER HAS A PROBLEM") {
  // Item 11: ghost-voice error heading; a bad save file gets its own heading
  $("errors").innerHTML = `<b>${esc(heading)}</b><ul>${list.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>`;
  $("errors").classList.remove("hidden");
}
function hideErrors() { $("errors").classList.add("hidden"); }

// ---------- wire up ----------
let sample = null;
let scenarioMenu = [];
// Fills the SAMPLE menu. If the file cannot be read the menu still offers the demo month.
async function loadScenarioMenu() {
  try {
    const r = await fetch(`scenarios.json?v=${BUILD}`);
    if (!r.ok) throw new Error();
    scenarioMenu = await r.json();
  } catch { scenarioMenu = []; return; }
  const list = $("sample-list");
  for (const x of scenarioMenu) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button"; b.className = "btn"; b.dataset.sample = x.id; b.textContent = x.scenario.name.toUpperCase();
    const span = document.createElement("span"); span.textContent = x.about;
    li.append(b, " ", span); list.append(li);
  }
}
async function fetchSample() {
  // One build-stamped fetch of the demo month. Returns the parsed scenario or throws.
  const r = await fetch(`sample.json?v=${BUILD}`);
  if (!r.ok) throw new Error(`sample.json: ${r.status}`);
  return r.json();
}

// Item: when the sample month cannot be downloaded, say so and offer RETRY.
// The warning sits at the top of the Timeline panel (Requirement 6.26), before the register and
// chart in reading order and inside the first screen at 1024x768, without stealing keyboard focus.
// The rest of the app keeps working: the register holds the STARTER MONTH and every control is live.
function showSampleWarning() {
  const panel = document.querySelector("section.play");
  if ($("sample-warning")) return; // only one at a time
  const box = document.createElement("div");
  box.id = "sample-warning";
  box.className = "sample-warning";
  box.setAttribute("role", "alert");
  const p = document.createElement("p");
  p.textContent = "The sample month did not load. Check your connection and press RETRY.";
  const retry = document.createElement("button");
  retry.id = "sample-retry";
  retry.className = "btn btn-gold";
  retry.type = "button";
  retry.textContent = "RETRY";
  retry.addEventListener("click", async () => {
    retry.disabled = true;
    try {
      const data = await fetchSample();
      sample = data;
      box.remove();
      load(data);
    } catch {
      retry.disabled = false;
      p.textContent = "Still could not load the sample month. Check your connection and press RETRY.";
    }
  });
  box.append(p, retry);
  // Prepend to the panel head's parent so it lands above the register/chart content. Focus is not moved.
  panel.insertBefore(box, panel.firstChild);
}

// Deep links (Requirement 10). Puts the app straight into a state from the URL query. The boot
// screen already auto-advanced (see boot(auto)); here we apply the parsed settings in order:
// sample, buffer, delay, then REPLAY and the evidence dialog, and finally any ignored-parameter
// notices. parseDeepLink in rules.js did the pure parsing; this only drives the interface.
function showDeepLinkNotice(ignored) {
  if (!ignored.length) return;
  const panel = document.querySelector("section.play");
  const box = document.createElement("div");
  box.className = "deeplink-notice";
  box.setAttribute("role", "note");
  box.id = "deeplink-notice";
  for (const ig of ignored) {
    const p = document.createElement("p");
    // "Link setting delay=9 was ignored. Delay must be 0 to 5."
    p.textContent = `Link setting ${ig.param}=${ig.value} was ignored. ${ig.reason}`;
    box.append(p);
  }
  // Near the top of the first screen: above the register and chart in the Timeline panel.
  panel.insertBefore(box, panel.firstChild);
}
async function applyDeepLink(deep, deepActive) {
  if (!deepActive) return;
  // Resolve the sample. The demo month is `sample`; the six worked months come from the menu,
  // which loads in parallel at startup, so wait briefly for it if a non-demo id was asked.
  if (deep.sample) {
    let sc = null;
    if (deep.sample === "demo") {
      sc = sample;
    } else {
      for (let i = 0; i < 40 && !scenarioMenu.length; i++) await new Promise((r) => setTimeout(r, 50));
      const hit = scenarioMenu.find((x) => x.id === deep.sample);
      sc = hit ? hit.scenario : null;
    }
    if (sc) load(sc, { sampleId: deep.sample });
    else if (deep.sample === "demo") showSampleWarning(); // the demo month never downloaded
  }
  if (!state.scenario) return;
  // Start date (Requirement 6.42, 10.14): display-only, set before buffer/delay so it labels days.
  if (deep.start) {
    const el = $("month-start");
    if (el) el.value = deep.start;
  }
  // Buffer before delay so the cushion is in place when the stress row and chart render. Any whole
  // dollar 0..1000 is accepted (Requirement 10.18): a preset selects its option, a non-preset selects
  // "Custom..." with the number filled in via paintBuffer().
  if (deep.buffer !== null) {
    if (deep.buffer === 0) delete state.scenario.min_buffer;
    else state.scenario.min_buffer = `${deep.buffer}.00`;
    paintBuffer();
    state.mode = "original"; refresh();
  }
  if (deep.delay !== null) {
    state.scenario.ghost_delay_days = deep.delay;
    state.mode = "original"; renderDelay(); refresh();
  }
  if (deep.replay) {
    hideSteps(true);
    state.played = true;
    state.mode = "replay";
    if (!refresh()) state.mode = "original";
    else scrollResultIntoView();
  }
  if (deep.evidence) {
    const dlg = $("evidence-dialog");
    if (typeof dlg.showModal === "function" && !dlg.open) $("evidence-open").click();
  }
  showDeepLinkNotice(deep.ignored);
}

async function main() {
  const deep = parseDeepLink(location.search);
  const deepActive = deep.sample !== null || deep.delay !== null || deep.buffer !== null || deep.replay || deep.evidence || deep.start !== null || deep.ignored.length > 0;
  // While a deep link drives the interface and the month is unedited, saveSlot() is a no-op so a
  // shared link never overwrites a kept saved month (Requirement 6.35). Cleared on the first real gesture.
  state.deepActive = deepActive;
  loadScenarioMenu();
  const pyPromise = loadPython().catch((err) => { throw new Error(`Python failed to load: ${err.message}`); });
  // Try the sample month while boot runs. A failure no longer swaps in a blank month
  // silently; the app starts on the STARTER MONTH and the result area shows a RETRY warning.
  let sampleData = null;
  let sampleFailed = false;
  try {
    sampleData = await fetchSample();
  } catch (e) {
    sampleFailed = true;
  }
  sample = sampleData; // null until a successful load or RETRY

  try {
    // Deep link: the boot screen advances on its own once Python is ready, no PRESS START click.
    await boot(pyPromise, deepActive);
  } catch (err) {
    // Item 10: startup error with Retry button
    $("boot-text").textContent += `\n\nCOULD NOT START:\n${err.message}`;
    const retry = document.createElement("button");
    retry.className = "btn btn-gold";
    retry.textContent = "RETRY";
    retry.style.marginTop = "20px";
    retry.addEventListener("click", () => location.reload());
    $("boot").querySelector(".crt").appendChild(retry);
    return;
  }

  // Unlock header/main/footer (item 9 — inert until PRESS START)
  document.querySelectorAll("[inert]").forEach((el) => el.removeAttribute("inert"));

  // Item 10: safe localStorage read. The month the app opens on: the saved slot if it loads,
  // otherwise the sample, otherwise (sample download failed) the STARTER MONTH.
  let first = sample || blank();
  try {
    const saved = localStorage.getItem(SLOT_KEY);
    if (saved) {
      let slotOut;
      try { slotOut = JSON.parse(state.api.run_save(saved)); } catch { slotOut = { ok: false }; }
      if (slotOut.ok) {
        $("slot").checked = true;
        first = slotOut.scenario;
        // A deep link opened over a kept save slot: hold the slot for the whole visit so no later
        // action replaces it by surprise (Requirement 10.15). The box shows unticked and the notice
        // says the saved month is kept and how to replace it.
        if (deepActive) {
          state.slotHeld = true;
          $("slot").checked = false;
          const keep = document.createElement("p");
          keep.className = "deeplink-kept";
          keep.textContent = "Opened a shared link. Your saved month is still kept. Tick the box to replace it with this month.";
          $("result").prepend(keep);
        }
      } else {
        try { localStorage.removeItem(SLOT_KEY); } catch { /* blocked */ }
        // Item 10: show a warning (not an error) so the user knows the slot was cleared
        const warn = document.createElement("p");
        warn.className = "hint";
        warn.textContent = "\u26A0 Saved slot was unreadable and has been cleared. Loaded the sample instead.";
        $("result").prepend(warn);
        setTimeout(() => warn.remove(), 8000);
      }
    }
  } catch { /* localStorage blocked entirely — ignore */ }
  load(first);
  if (sampleFailed) showSampleWarning();

  // Item 9: focus moves into app after start
  // Keyboard users land on the skip link. After a mouse or touch start, focus goes to the title so the
  // yellow skip link does not pop up over the logo.
  if (state.startedByKeyboard) $("skip").focus({ preventScroll: true });
  else document.querySelector("h1.title").focus({ preventScroll: true });

  $("rows").addEventListener("input", onEdit);
  $("rows").addEventListener("change", onEdit);
  $("rows").addEventListener("click", (e) => {
    const i = e.target.dataset.del;
    if (i === undefined) return;
    state.deepActive = false;
    // Remember position so focus lands somewhere sensible after the row disappears
    const pos = [...document.querySelectorAll("#rows .del")].indexOf(e.target);
    state.scenario.transactions.splice(+i, 1); state.mode = "original"; renderRegister(); refresh(); sfx.blip();
    const dels = document.querySelectorAll("#rows .del");
    (dels[Math.min(pos, dels.length - 1)] || $("btn-add")).focus();
  });
  $("start-bal").addEventListener("change", (e) => { state.deepActive = false; state.scenario.start_balance = e.target.value; state.mode = "original"; refresh(); });
  $("horizon").addEventListener("change", (e) => { state.deepActive = false; state.scenario.horizon_days = Number(e.target.value); state.mode = "original"; refresh(); });
  $("buffer").addEventListener("change", (e) => {
    // A $0 cushion is the default; keep it off the scenario so saves stay byte-identical.
    state.deepActive = false;
    const v = e.target.value;
    const wrap = $("buffer-custom-wrap"), input = $("buffer-custom");
    if (v === "custom") {
      // Reveal the whole-dollar input. Apply its current value if valid, else keep the last cushion.
      if (wrap) wrap.hidden = false;
      if (input) {
        if (!input.value) input.value = String(bufferDollarsNow() || 0);
        input.focus();
      }
      applyCustomBuffer();
      return;
    }
    if (wrap) wrap.hidden = true;
    if (input) { input.removeAttribute("aria-invalid"); input.removeAttribute("aria-describedby"); }
    if (v === "0.00" || v === "0") delete state.scenario.min_buffer;
    else state.scenario.min_buffer = v;
    state.mode = "original"; refresh();
  });
  // Custom cushion input (Requirement 9.11): a whole dollar 0..1000 sets min_buffer and recomputes;
  // an out-of-range or non-whole value shows the field's real error and keeps the last good cushion.
  $("buffer-custom").addEventListener("input", () => applyCustomBuffer());
  $("buffer-custom").addEventListener("change", () => applyCustomBuffer());
  // "Month starts on": a display-only calendar date. It changes no money, only how day numbers are
  // labelled (Requirement 6.42), so it re-renders the chart, table and result without a new analyze.
  $("month-start").addEventListener("change", () => {
    renderDaily(); if (state.result && state.valid !== false) renderResult();
  });
  // COPY SHARE LINK (Requirement 10.13): build a deep link for the current state and copy it.
  $("btn-share").addEventListener("click", shareLink);
  // SAVE PLAN (Requirement 6.53): download the plan text built from what the page already shows.
  $("btn-plan").addEventListener("click", savePlan);
  $("btn-add").addEventListener("click", () => {
    const n = state.scenario.transactions.length;
    state.deepActive = false;
    const newId = `e${Date.now()}`;
    state.scenario.transactions.push({ id: newId, label: `Entry ${n + 1}`, amount: "-10.00", day: 1, kind: "fixed" });
    renderRegister(); refresh(); sfx.blip();
    // Item 9: focus the new row's label input after ADD ENTRY
    const newTr = document.querySelector(`#rows tr[data-id="${CSS.escape(newId)}"]`);
    const labelIn = newTr?.querySelector('[data-f="label"]');
    if (labelIn) { labelIn.focus(); labelIn.select(); }
  });
  $("delay-btns").addEventListener("click", (e) => {
    const btn = e.target.closest("button");
    if (!btn) return;
    const d = btn.dataset.delay;
    if (d === undefined) return;
    state.deepActive = false;
    clearTimeout(editTimer); // Item 6: cancel pending edit timer
    state.scenario.ghost_delay_days = Number(d); state.mode = "original";
    renderDelay(); refresh(); Number(d) > 0 ? sfx.ghost() : sfx.blip();
  });
  // Clicking a stress result sets the Ghost delay to that value and runs Replay for it.
  $("stress-btns").addEventListener("click", (e) => {
    const btn = e.target.closest("button");
    if (!btn) return;
    const d = btn.dataset.delay;
    if (d === undefined) return;
    state.deepActive = false;
    clearTimeout(editTimer);
    hideSteps(true);
    state.scenario.ghost_delay_days = Number(d);
    state.played = true;
    state.mode = "replay";
    renderDelay();
    if (!refresh()) { state.mode = "original"; return; }
    state.result.replay.feasible ? sfx.clear() : sfx.bad();
    scrollResultIntoView();
  });
  $("btn-replay").addEventListener("click", () => {
    state.deepActive = false;
    clearTimeout(editTimer); // Item 6: cancel pending edit timer
    hideSteps(true);
    state.played = true;
    state.mode = "replay";
    if (!refresh()) { state.mode = "original"; return; }
    state.result.replay.feasible ? sfx.clear() : sfx.bad();
    // The verdict can sit below the first screen, so bring it into view after the press (every width).
    scrollResultIntoView();
  });
  $("btn-rewind").addEventListener("click", () => {
    state.deepActive = false;
    clearTimeout(editTimer); // Item 6
    state.mode = "original"; refresh(); sfx.rewind();
  });
  const REPLACE_MSG = "Your changes to this month will be replaced. Press SAVE first if you want to keep them.";
  // SAMPLE opens a menu: the demo month plus the six worked scenarios from tests/fixtures/scenarios.
  const sampleDlg = $("sample-dialog");
  $("btn-sample").addEventListener("click", () => { audio.unlock(); sfx.blip(); sampleDlg.showModal(); });
  sampleDlg.addEventListener("click", async (e) => {
    if (e.target === sampleDlg) { sampleDlg.close(); return; }
    const b = e.target.closest("button[data-sample]");
    if (!b) return;
    sampleDlg.close();
    const pick = b.dataset.sample === "demo" ? sample : (scenarioMenu.find((x) => x.id === b.dataset.sample) || {}).scenario;
    if (!pick) {
      // The demo month never downloaded; point the user at the RETRY warning.
      if (b.dataset.sample === "demo") showSampleWarning();
      return;
    }
    clearTimeout(editTimer);
    const what = b.dataset.sample === "demo" ? "the demo month" : `"${pick.name}"`;
    if (!(await confirmReplace(`Load ${what}? ` + REPLACE_MSG))) return;
    load(pick, { sampleId: b.dataset.sample }); sfx.blip();
  });
  $("btn-new").addEventListener("click", async () => {
    clearTimeout(editTimer);
    if (!(await confirmReplace("Start a new starter month? " + REPLACE_MSG))) return;
    load(blank()); sfx.blip();
  });
  $("btn-save").addEventListener("click", download);
  // Item 9: LOAD SAVE is a real button (not a label) that opens the file input
  $("btn-load").addEventListener("click", () => { audio.unlock(); sfx.blip(); $("file-in").click(); });
  $("file-in").addEventListener("change", async (e) => {
    if (e.target.files[0]) await upload(e.target.files[0]);
    e.target.value = "";
  });
  $("slot").addEventListener("change", async (e) => {
    if (e.target.checked) {
      // While the slot is held (a deep link opened over a kept saved month), ask before replacing,
      // even when the month on screen is unedited (Requirement 10.16).
      if (state.slotHeld) {
        const ok = await confirmAlways("Replace your saved month with the month on screen?");
        if (!ok) {
          // KEEP MY MONTH: untick the box and leave the stored slot byte for byte unchanged.
          e.target.checked = false;
          return;
        }
        // REPLACE IT: end the hold and the deep-link state, then write the month on screen.
        state.slotHeld = false;
        state.deepActive = false;
        saveSlot();
        const keep = $("result").querySelector(".deeplink-kept");
        if (keep) keep.textContent = "Saved. This month replaced your saved month.";
        return;
      }
      saveSlot();
    } else {
      // While the slot is held, unticking must not remove the stored saved month.
      if (state.slotHeld) return;
      try { localStorage.removeItem(SLOT_KEY); } catch { /* blocked */ }
    }
  });
  // Re-render chart on resize so the viewBox adapts (item 1)
  let resizeTimer = null;
  addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => state.result && renderChart(), 150); });
  window.__payday = { state, load, refresh, audio, isDirty };
  setupSteps();
  setup1986();
  setup1986Demo();
  setupEvidence();
  setupBills({ api: () => state.api, getScenario: () => state.scenario, confirmReplace,
    applyScenario: (sc) => { load(sc, { touched: true }); sfx.blip(); }, audio, sfx });
  await applyDeepLink(deep, deepActive);
  document.body.dataset.ready = "1";
}
main().catch((err) => {
  $("boot-text").textContent += `\n\nCOULD NOT START: ${err.message}\nPlease reload the page.`;
});
