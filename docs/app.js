// Payday Replay interface. All money math happens in Python (docs/py); this file only draws.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const PY_FILES = ["model.py", "engine.py", "optimizer.py", "api.py"];
const SLOT_KEY = "payday-replay-slot";
const $ = (id) => document.getElementById(id);
// All user-supplied strings go through esc() before touching innerHTML.
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

const state = { scenario: null, result: null, mode: "original", sound: false, api: null };

// ---------- money display (formatting only, values come from Python as cents) ----------
function money(c) {
  const s = c < 0 ? "-" : "";
  const a = Math.abs(c);
  return `${s}$${Math.floor(a / 100).toLocaleString("en-CA")}.${String(a % 100).padStart(2, "0")}`;
}
const dd = (n) => String(n).padStart(2, "0");

// ---------- chiptune sound effects, original, made with square and triangle waves ----------
let ctx = null;
function tone(freq, start, dur, type = "square", vol = 0.06) {
  if (!state.sound) return;
  ctx = ctx || new AudioContext();
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.value = freq;
  g.gain.setValueAtTime(vol, ctx.currentTime + start);
  g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + start + dur);
  o.connect(g).connect(ctx.destination);
  o.start(ctx.currentTime + start); o.stop(ctx.currentTime + start + dur + 0.02);
}
const sfx = {
  blip: () => tone(880, 0, 0.06),
  ghost: () => [523, 494, 440, 392, 370].forEach((f, i) => tone(f, i * 0.09, 0.12, "triangle", 0.08)),
  clear: () => [523, 659, 784, 1047, 1319].forEach((f, i) => tone(f, i * 0.08, 0.14)),
  bad: () => [220, 196, 165].forEach((f, i) => tone(f, i * 0.14, 0.2)),
  rewind: () => [1047, 880, 698, 523].forEach((f, i) => tone(f, i * 0.05, 0.06)),
};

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
async function boot(pyReady) {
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
  start.focus();
  return new Promise((resolve) => start.addEventListener("click", () => {
    $("boot").classList.add("hidden"); sfx.clear(); resolve();
  }, { once: true }));
}

// ---------- Python runtime ----------
async function loadPython() {
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: PYODIDE });
  py.FS.mkdirTree("/home/pyodide/payday");
  for (const f of PY_FILES) {
    const src = await (await fetch(`py/${f}?v=2`)).text();
    py.FS.writeFile(`/home/pyodide/payday/${f}`, src);
  }
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide/payday')");
  state.api = py.pyimport("api");
  window.__paydayPython = py.runPython("import sys; sys.version.split()[0]");
}

function analyze() {
  const out = JSON.parse(state.api.run(JSON.stringify(state.scenario)));
  if (!out.ok) { showErrors(out.errors); return false; }
  hideErrors();
  state.result = out;
  return true;
}

// ---------- register editor ----------
function rowHtml(t, i) {
  const kinds = ["fixed", "flexible", "income"].map((k) =>
    `<option value="${k}" ${t.kind === k ? "selected" : ""}>${k[0].toUpperCase() + k.slice(1)}</option>`).join("");
  return `<tr class="${esc(t.kind)}" data-i="${i}" data-id="${esc(t.id)}">
    <td class="day"><input aria-label="Day" data-f="day" type="number" min="1" value="${esc(t.day)}"></td>
    <td><input aria-label="Description" data-f="label" maxlength="40" value="${esc(t.label)}"></td>
    <td class="amt"><input aria-label="Amount in dollars" data-f="amount" inputmode="decimal" value="${esc(t.amount)}"></td>
    <td><select aria-label="Type" data-f="kind">${kinds}</select></td>
    <td class="alt"><input aria-label="Alternative day" data-f="alt_day" type="number" min="1" value="${t.kind === "flexible" ? esc(t.alt_day ?? "") : ""}" ${t.kind === "flexible" ? "" : "disabled"}></td>
    <td><button class="del" type="button" aria-label="Remove ${esc(t.label)}" data-del="${i}">X</button></td></tr>`;
}
function renderRegister() {
  const sc = state.scenario;
  $("scenario-name").textContent = sc.name;
  $("start-bal").value = sc.start_balance;
  $("horizon").value = sc.horizon_days;
  const order = sc.transactions.map((t, i) => [t, i]).sort((a, b) => a[0].day - b[0].day || a[1] - b[1]);
  $("rows").innerHTML = order.map(([t, i]) => rowHtml(t, i)).join("");
  markMoves();
}
function markMoves() {
  const moves = state.mode === "replay" && state.result ? state.result.replay.moves : [];
  document.querySelectorAll("#rows tr").forEach((tr) => {
    const m = moves.find((x) => x.id === tr.dataset.id);
    tr.classList.toggle("moved", !!m);
    const dayIn = tr.querySelector('[data-f="day"]');
    const t = state.scenario.transactions[+tr.dataset.i];
    dayIn.value = m ? m.to_day : t.day;
  });
}
let editTimer = null;
function onEdit(e) {
  const el = e.target, tr = el.closest("tr");
  if (!tr || !el.dataset.f) return;
  const t = state.scenario.transactions[+tr.dataset.i];
  const f = el.dataset.f;
  const val = f === "day" || f === "alt_day" ? (el.value === "" ? null : Number(el.value)) : el.value;
  if (f === "day" && state.mode === "replay" && state.result && state.result.replay.moves.some((m) => m.id === t.id && m.to_day === val)) return;
  if (val === t[f]) return; // a change event after input already applied
  t[f] = val;
  if (f === "kind") {
    if (t.kind === "income") { t.delayable = true; t.amount = String(t.amount).replace("-", ""); }
    else { delete t.delayable; if (!String(t.amount).startsWith("-")) t.amount = "-" + t.amount; }
    if (t.kind === "flexible" && !t.alt_day) t.alt_day = Math.min(t.day + 7, state.scenario.horizon_days);
    renderRegister();
  }
  clearTimeout(editTimer);
  editTimer = setTimeout(() => { state.mode = "original"; refresh(); }, 250);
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
  const r = state.result, W = 960, H = 400, L = 92, R = 20, T = 24, B = 44;
  const showReplay = state.mode === "replay";
  const lines = [];
  const [on, ghost] = r.baseline;
  const [ron, rghost] = r.replay.timelines;
  lines.push({ tl: on, color: "#F9DC89", dash: "", label: "On time", dim: showReplay });
  if (ghost) lines.push({ tl: ghost, color: "#B6A4FF", dash: "10 6", label: `Ghost: paycheck ${r.ghost_delay} day${r.ghost_delay > 1 ? "s" : ""} late`, dim: showReplay });
  if (showReplay) {
    lines.push({ tl: ron, color: "#72E0B4", dash: "", label: "Replay on time" });
    if (rghost) lines.push({ tl: rghost, color: "#72E0B4", dash: "10 6", label: "Replay ghost" });
  }
  const all = lines.flatMap((l) => [...l.tl.lows, ...l.tl.ends]).concat([r.start, 0]);
  let lo = Math.min(...all), hi = Math.max(...all);
  const pad = Math.max(2000, (hi - lo) * 0.08); lo -= pad; hi += pad;
  const n = r.horizon;
  const x = (d) => L + (d / n) * (W - L - R);
  const y = (c) => T + ((hi - c) / (hi - lo)) * (H - T - B);
  let s = `<svg viewBox="0 0 ${W} ${H}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">`;
  s += `<rect x="${L}" y="${y(0)}" width="${W - L - R}" height="${H - B - y(0)}" fill="#FF8994" opacity="0.12"/>`;
  for (let d = 0; d <= n; d += 1) s += `<rect x="${x(d) - 1}" y="${H - B}" width="2" height="${d % 5 === 0 ? 10 : 5}" fill="#425475"/>`;
  for (let d = 5; d <= n; d += 5) s += `<text x="${x(d)}" y="${H - 12}" fill="#cfd6ea" font-family="VT323" font-size="22" text-anchor="middle">D${dd(d)}</text>`;
  const step = niceStep((hi - lo) / 5);
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    s += `<rect x="${L}" y="${y(v)}" width="${W - L - R}" height="1" fill="#2a3452"/>`;
    s += `<text x="${L - 8}" y="${y(v) + 6}" fill="#cfd6ea" font-family="VT323" font-size="20" text-anchor="end">${money(v).replace(".00", "")}</text>`;
  }
  s += `<rect x="${L}" y="${y(0) - 2}" width="${W - L - R}" height="4" fill="#FF8994"/>`;
  s += `<text x="${W - R - 4}" y="${y(0) - 8}" fill="#FF8994" font-family="Press Start 2P" font-size="11" text-anchor="end">ZERO</text>`;
  lines.forEach((l) => {
    s += `<path d="${stepPath(l.tl, r.start, x, y)}" fill="none" stroke="${l.color}" stroke-width="5" stroke-dasharray="${l.dash}" opacity="${l.dim ? 0.28 : 1}"/>`;
  });
  lines.filter((l) => !l.dim).forEach((l) => {
    const wd = l.tl.worst_day, cx = x(Math.max(wd - 0.75, 0)), cy = y(l.tl.worst);
    s += `<rect x="${cx - 7}" y="${cy - 7}" width="14" height="14" fill="${l.tl.worst < 0 ? "#FF8994" : l.color}" stroke="#070A14" stroke-width="3"/>`;
  });
  const g = showReplay ? rghost : ghost;
  if (g) {
    const gx = x(Math.max(g.worst_day - 0.75, 0)), gy = y(g.worst);
    s += `<image href="assets/ghost.svg" x="${gx - 22}" y="${gy + (g.worst < 0 ? 12 : -60)}" width="44" height="44" style="image-rendering:pixelated"/>`;
  }
  s += "</svg>";
  $("chart").innerHTML = s;
  $("chart").setAttribute("aria-label", lines.filter((l) => !l.dim).map((l) => `${l.label}: worst ${money(l.tl.worst)} on day ${l.tl.worst_day}`).join(". "));
  $("legend").innerHTML = lines.map((l) => `<span style="opacity:${l.dim ? 0.5 : 1}"><i style="border-color:${l.color};border-top-style:${l.dash ? "dashed" : "solid"}"></i>${l.label}</span>`).join("");
}
function niceStep(raw) {
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((v) => v >= raw);
}

// ---------- scores and result ----------
function setScore(id, cents, dim = false) {
  const b = $(id).querySelector("b");
  $(id).classList.toggle("dim", dim);
  if (cents === null) { b.textContent = "--"; b.className = ""; return; }
  b.textContent = money(cents);
  b.className = cents < 0 ? "neg" : "pos";
}
function renderResult() {
  const r = state.result, [on, ghost] = r.baseline, rep = r.replay;
  setScore("s-on", on.worst, state.mode === "replay");
  setScore("s-ghost", ghost ? ghost.worst : null, state.mode === "replay");
  setScore("s-replay", state.mode === "replay" ? rep.worst : null, state.mode !== "replay");
  $("s-end").querySelector("b").textContent = money(on.ending);
  $("s-end").querySelector("b").className = "";
  const v = $("verdict"), moves = $("moves"), proof = $("proof");

  // Outside-window note (req 2.5): name any deposit the ghost delay pushed past the horizon.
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
    v.textContent = short ? "SHORTFALL AHEAD" : "LOOKING SAFE";
    v.className = "verdict " + (short ? "bad" : "clear");
    const worstTl = ghost && ghost.worst < on.worst ? ghost : on;
    $("message").textContent = short
      ? `Worst point: ${money(worstTl.worst)} on day ${dd(worstTl.worst_day)}${worstTl === ghost ? " if the paycheck is late" : ""}. Press Replay to search every schedule you allowed.`
      : "Every timeline stays at or above zero. Try Ghost Mode to test a late paycheck.";
    moves.innerHTML = ""; proof.textContent = "";
    return;
  }
  v.textContent = r.verdict;
  v.className = "verdict " + (rep.feasible ? "clear" : "bad");
  $("message").textContent = r.message;
  moves.innerHTML = rep.moves.map((m) => `<li>${esc(m.label)}: Day ${dd(m.from_day)} to Day ${dd(m.to_day)}</li>`).join("");
  const sameEnd = rep.timelines[0].ending === on.ending;
  proof.textContent = `${rep.schedules_checked.toLocaleString("en-CA")} permitted schedule${rep.schedules_checked === 1 ? "" : "s"} checked. ` +
    `${rep.changes} authorized change${rep.changes === 1 ? "" : "s"}.` + (sameEnd ? " Same ending balance." : "");
}

function refresh() {
  if (!analyze()) return;
  renderChart(); renderResult(); markMoves(); saveSlot();
}

// ---------- ghost delay buttons ----------
function renderDelay() {
  $("delay-btns").innerHTML = [0, 1, 2, 3, 4, 5].map((d) =>
    `<button type="button" data-delay="${d}" aria-pressed="${state.scenario.ghost_delay_days === d}" aria-label="${d === 0 ? "Off" : d + " days late"}">${d === 0 ? "OFF" : "+" + d}</button>`).join("");
}

// ---------- save files and slot ----------
function download() {
  const save = { format: "payday-replay-save", version: 1, saved: new Date().toISOString(), scenario: state.scenario,
    replay: state.result ? { verdict: state.result.verdict, moves: state.result.replay.moves, worst: state.result.replay.worst } : null };
  const blob = new Blob([JSON.stringify(save, null, 2)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "payday-replay-save.json" });
  a.click(); URL.revokeObjectURL(a.href); sfx.blip();
}
async function upload(file) {
  const text = await file.text();
  let out;
  try { out = JSON.parse(state.api.run_save(text)); }
  catch (e) { showErrors(["That file is not a Payday Replay save."]); return; }
  if (!out.ok) { showErrors(out.errors); return; }
  let sc;
  try { const raw = JSON.parse(text); sc = raw.scenario ?? raw; }
  catch { showErrors(["That file is not a Payday Replay save."]); return; }
  load(sc);
}
function saveSlot() { if ($("slot").checked) localStorage.setItem(SLOT_KEY, JSON.stringify(state.scenario)); }

function load(sc) {
  state.scenario = JSON.parse(JSON.stringify(sc));
  state.mode = "original";
  renderRegister(); renderDelay(); refresh();
}
function blank() {
  return { name: "My month", start_balance: "500.00", horizon_days: 30, ghost_delay_days: 0, transactions: [
    { id: "rent", label: "Rent", amount: "-700.00", day: 1, kind: "fixed" },
    { id: "pay1", label: "Paycheck", amount: "1000.00", day: 15, kind: "income", delayable: true }] };
}

// ---------- errors ----------
function showErrors(list) {
  $("errors").innerHTML = `<b>CHECK YOUR REGISTER</b><ul>${list.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>`;
  $("errors").classList.remove("hidden");
}
function hideErrors() { $("errors").classList.add("hidden"); }

// ---------- wire up ----------
let sample = null;
async function main() {
  const py = loadPython();
  sample = await (await fetch("sample.json")).json();
  await boot(py);
  const saved = localStorage.getItem(SLOT_KEY);
  if (saved) {
    let slotOut;
    try { slotOut = JSON.parse(state.api.run_save(saved)); } catch { slotOut = { ok: false }; }
    if (slotOut.ok) { $("slot").checked = true; const slotData = JSON.parse(saved); load(slotData.scenario ?? slotData); }
    else { localStorage.removeItem(SLOT_KEY); load(sample); }
  } else load(sample);

  $("rows").addEventListener("input", onEdit);
  $("rows").addEventListener("change", onEdit);
  $("rows").addEventListener("click", (e) => {
    const i = e.target.dataset.del;
    if (i === undefined) return;
    state.scenario.transactions.splice(+i, 1); state.mode = "original"; renderRegister(); refresh(); sfx.blip();
  });
  $("start-bal").addEventListener("change", (e) => { state.scenario.start_balance = e.target.value; state.mode = "original"; refresh(); });
  $("horizon").addEventListener("change", (e) => { state.scenario.horizon_days = Number(e.target.value); state.mode = "original"; refresh(); });
  $("btn-add").addEventListener("click", () => {
    const n = state.scenario.transactions.length + 1;
    state.scenario.transactions.push({ id: `e${Date.now()}`, label: `Entry ${n}`, amount: "-10.00", day: 1, kind: "fixed" });
    renderRegister(); refresh(); sfx.blip();
  });
  $("delay-btns").addEventListener("click", (e) => {
    const d = e.target.closest("button")?.dataset.delay;
    if (d === undefined) return;
    state.scenario.ghost_delay_days = Number(d); state.mode = "original";
    renderDelay(); refresh(); d > 0 ? sfx.ghost() : sfx.blip();
  });
  $("btn-replay").addEventListener("click", () => {
    state.mode = "replay"; refresh();
    state.result.replay.feasible ? sfx.clear() : sfx.bad();
  });
  $("btn-rewind").addEventListener("click", () => { state.mode = "original"; refresh(); sfx.rewind(); });
  $("btn-sample").addEventListener("click", () => { load(sample); sfx.blip(); });
  $("btn-new").addEventListener("click", () => { load(blank()); sfx.blip(); });
  $("btn-save").addEventListener("click", download);
  $("file-in").addEventListener("change", async (e) => {
    if (e.target.files[0]) await upload(e.target.files[0]);
    e.target.value = "";
  });
  $("slot").addEventListener("change", (e) => { if (e.target.checked) saveSlot(); else localStorage.removeItem(SLOT_KEY); });
  $("btn-sound").addEventListener("click", (e) => {
    state.sound = !state.sound;
    e.target.setAttribute("aria-pressed", state.sound); e.target.textContent = state.sound ? "SOUND ON" : "SOUND OFF"; sfx.blip();
  });
  window.__payday = { state, load, refresh };
  document.body.dataset.ready = "1";
}
main().catch((err) => {
  $("boot-text").textContent += `\n\nCOULD NOT START: ${err.message}\nPlease reload the page.`;
});
