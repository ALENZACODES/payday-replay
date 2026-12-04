// Extra Life and Haunt All: two advisory add-on blocks (Requirements 1 and 2).
//
// This module builds its own DOM and injects its own stylesheet. It does no money arithmetic:
// every amount it shows is text that came from Python (docs/py/rescue.py, docs/py/odds.py).
// It reads everything else from window.__payday, which app.js main() sets. EXTRA LIFE and
// HAUNT ALL run only when their button is pressed, so ordinary edits stay fast.
//
// The build stamp comes from this module's own URL, so the stylesheet and any local fetch
// carry the same ?v= as the rest of the deploy.
import { dayLabel } from "./rules.js?v=18";

const BUILD = new URL(import.meta.url).searchParams.get("v") || "";

// Inject the stylesheet once, stamped with this module's build.
(function injectStyle() {
  const href = `extra-life.css?v=${BUILD}`;
  if ([...document.styleSheets].some((s) => s.href && s.href.includes("extra-life.css"))) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = href;
  document.head.appendChild(link);
})();

const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// Original pixel-grid icons for the two gold action buttons. Drawn on a coarse integer
// grid (hard edges, no curves) in the Shadow colour #070A14 from .kiro/steering/visual-design.md,
// so they read as a hard pixel mark on the gold button face and draw identically on every
// machine (no font-glyph fallback box; Requirement 6.55). aria-hidden and sized to the button
// text, so the accessible name is still the button's own label/aria-label.
const ICON_FILL = "#070A14"; // Shadow
// Small pixel heart (an "extra life"): a 7-wide, 6-tall grid.
const EL_ICON =
  `<svg class="btn-ico" aria-hidden="true" focusable="false" width="1em" height="1em" viewBox="0 0 7 6" shape-rendering="crispEdges">` +
  `<path fill="${ICON_FILL}" d="M1 0h2v1H1zM4 0h2v1H4zM0 1h7v2H0zM1 3h5v1H1zM2 4h3v1H2zM3 5h1v1H3z"/></svg>`;
// Small pixel ghost (echoes the Ghost Mode sprite): a 7-wide, 7-tall grid. The two eye
// cells are left empty so the gold button face shows through as eyes (no second colour).
const HA_ICON =
  `<svg class="btn-ico" aria-hidden="true" focusable="false" width="1em" height="1em" viewBox="0 0 7 7" shape-rendering="crispEdges">` +
  `<path fill="${ICON_FILL}" d="M2 0h3v1H2zM1 1h5v1H1zM0 2h7v1H0zM0 3h2v1H0zM3 3h1v1H3zM5 3h2v1H5zM0 4h7v2H0zM0 6h1v1H0zM2 6h1v1H2zM4 6h1v1H4zM6 6h1v1H6z"/></svg>`;

// ---------- helpers that mirror app.js so the add-on never disagrees with the chart ----------
function monthStartIso() {
  const el = $("month-start");
  return el ? el.value : "";
}
// "day 9" normally, "day 9 (Dec 12)" when a start date is set, through the shared rules.js helper.
const dayTag = (day) => dayLabel(day, monthStartIso());

// Paychecks that can be late: kind income and delayable not false — the exact rule renderChart() uses.
function delayablePaychecks() {
  const sc = window.__payday && window.__payday.state && window.__payday.state.scenario;
  if (!sc) return 0;
  return sc.transactions.filter((t) => t.kind === "income" && t.delayable !== false).length;
}

function pyModule(name) {
  const st = window.__payday && window.__payday.state;
  if (!st || !st.py) return null;
  try { return st.py.pyimport(name); } catch { return null; }
}

// =====================================================================================
// Extra Life block (Requirement 1): inside #result, after #shortfall.
// =====================================================================================
let elBox = null;

function ensureExtraLifeBox() {
  if (elBox && document.body.contains(elBox)) return elBox;
  const result = $("result");
  if (!result) return null;
  elBox = document.createElement("div");
  elBox.id = "extra-life";
  elBox.className = "extra-life hidden";
  // #result is already an aria-live region, so this block is announced without a second one.
  const shortfall = $("shortfall");
  if (shortfall && shortfall.parentNode === result) shortfall.insertAdjacentElement("afterend", elBox);
  else result.appendChild(elBox);
  return elBox;
}

function clearExtraLife() {
  const box = ensureExtraLifeBox();
  if (!box) return;
  box.innerHTML = "";
  box.classList.add("hidden");
}

// Show the EXTRA LIFE button only on a REPLAY result whose verdict is NO SAFE REPLAY.
function maybeShowExtraLifeButton() {
  const st = window.__payday && window.__payday.state;
  const box = ensureExtraLifeBox();
  if (!box || !st) return;
  const onReplayNoSafe = st.mode === "replay" && st.result && st.result.verdict === "NO SAFE REPLAY";
  if (!onReplayNoSafe) { clearExtraLife(); return; }
  box.classList.remove("hidden");
  box.innerHTML =
    `<button id="el-btn" class="btn btn-gold" type="button" aria-label="Extra Life: look for one fixed bill to ask about">` +
    `${EL_ICON} EXTRA LIFE</button>` +
    `<div id="el-out" class="el-out" role="status"></div>`;
  $("el-btn").addEventListener("click", runExtraLife);
}

function runExtraLife() {
  const btn = $("el-btn");
  const out = $("el-out");
  const st = window.__payday.state;
  const mod = pyModule("rescue");
  if (!mod || !out) return;
  let res;
  try { res = JSON.parse(mod.run_rescue(JSON.stringify(st.scenario))); }
  catch { out.textContent = "EXTRA LIFE could not run."; return; }
  if (!res.ok) { out.textContent = "EXTRA LIFE could not run."; return; }
  if (res.stopped_early) {
    out.textContent = "EXTRA LIFE stopped: this month has too many combinations to search here.";
  } else if (!res.found) {
    out.textContent = "NO EXTRA LIFE: no single fixed bill, moved up to 14 days later, saves this month.";
  } else {
    const s = res.suggestion;
    const from = dayTag(s.from_day), to = dayTag(s.to_day);
    const tail = s.can_try ? "" : " Change that date in the register to try it.";
    const sentence =
      `EXTRA LIFE: one bill you marked fixed would save this month. ` +
      `${s.label}: ${from} to ${to} (${s.days_later} day${s.days_later === 1 ? "" : "s"} later). ` +
      `Lowest balance would be ${s.worst_after_text}. ` +
      `Replay did not move it because you did not allow it.${tail}`;
    out.innerHTML = `<p class="el-sentence">${esc(sentence)}</p>`;
    if (s.can_try) {
      const tryBtn = document.createElement("button");
      tryBtn.id = "el-try";
      tryBtn.type = "button";
      tryBtn.className = "btn btn-replay";
      tryBtn.textContent = "TRY IT";
      tryBtn.setAttribute("aria-label", `Try it: move ${s.label} to day ${s.to_day} and run Replay`);
      tryBtn.addEventListener("click", () => tryIt(s));
      out.appendChild(tryBtn);
    }
  }
  // Keep focus on the button that was pressed (EXTRA LIFE).
  if (btn) btn.focus();
}

// TRY IT makes the same edits a person would, through the register's own handlers (Requirement 1.6).
// No new code path writes the month, and it never calls window.__payday.load.
function tryIt(s) {
  const row = () => document.querySelector(`#rows tr[data-id="${CSS.escape(s.id)}"]`);
  let tr = row();
  if (!tr) return;
  const kindSel = tr.querySelector('[data-f="kind"]');
  if (kindSel) {
    kindSel.value = "flexible";
    kindSel.dispatchEvent(new Event("change", { bubbles: true }));
  }
  // The register may redraw the row after the type change, so find it again.
  tr = row();
  if (!tr) return;
  const altIn = tr.querySelector('[data-f="alt_day"]');
  if (altIn) {
    altIn.value = String(s.to_day);
    altIn.dispatchEvent(new Event("input", { bubbles: true }));
    altIn.dispatchEvent(new Event("change", { bubbles: true }));
  }
  const replayBtn = $("btn-replay");
  if (replayBtn) replayBtn.click();
}

// =====================================================================================
// Haunt All block (Requirement 2): a block after #stress-max.
// =====================================================================================
let haBox = null;

function ensureHauntBox() {
  if (haBox && document.body.contains(haBox)) return haBox;
  const anchor = $("stress-max");
  if (!anchor) return null;
  haBox = document.createElement("div");
  haBox.id = "haunt-all";
  haBox.className = "haunt-all hidden";
  anchor.insertAdjacentElement("afterend", haBox);
  return haBox;
}

function clearHaunt() {
  const box = ensureHauntBox();
  if (!box) return;
  box.innerHTML = "";
  box.classList.add("hidden");
}

function maybeShowHauntButton() {
  const box = ensureHauntBox();
  if (!box) return;
  const st = window.__payday && window.__payday.state;
  const n = delayablePaychecks();
  if (!st || !st.valid || !(n === 2 || n === 3 || n === 4)) { clearHaunt(); return; }
  box.classList.remove("hidden");
  box.innerHTML =
    `<button id="ha-btn" class="btn btn-gold" type="button" ` +
    `aria-label="Haunt All: count how many late-payday combinations this month survives">` +
    `${HA_ICON} HAUNT ALL</button>` +
    `<div id="ha-out" class="ha-out" role="status"></div>`;
  $("ha-btn").addEventListener("click", runHaunt);
}

function runHaunt() {
  const btn = $("ha-btn");
  const out = $("ha-out");
  const st = window.__payday.state;
  const mod = pyModule("odds");
  if (!mod || !out) return;
  let res;
  try { res = JSON.parse(mod.run_haunt(JSON.stringify(st.scenario))); }
  catch { out.textContent = "HAUNT ALL could not run."; return; }
  if (!res.ok || !res.offered) { out.textContent = "HAUNT ALL could not run."; return; }
  const n = res.combinations.toLocaleString("en-CA");
  const x = res.as_entered_safe.toLocaleString("en-CA");
  let sentence = `HAUNT ALL: ${n} late-payday combinations. As entered the month holds in ${x} of ${n}.`;
  if (res.replay_safe !== null && res.replay_safe !== undefined) {
    const y = res.replay_safe.toLocaleString("en-CA");
    sentence += ` With the Replay moves it holds in ${y} of ${n}.`;
  }
  // Name the worst combination and its lowest balance.
  const w = res.worst;
  const parts = w.delays.map((d) => `${d.label} ${d.days === 0 ? "on time" : d.days + " day" + (d.days === 1 ? "" : "s") + " late"}`);
  sentence += ` Worst combination: ${parts.join(", ")}; lowest balance ${w.worst_text}.`;
  out.innerHTML = `<p class="ha-sentence">${esc(sentence)}</p>`;
  if (btn) btn.focus();
}

// =====================================================================================
// Wire into the app's refresh cycle. On every refresh the add-on redraws its buttons from
// window.__payday.state; on an invalid refresh it clears both blocks (Requirement 1.9).
// =====================================================================================
document.addEventListener("payday:refresh", (e) => {
  if (e.detail && e.detail.ok === false) {
    clearExtraLife();
    clearHaunt();
    return;
  }
  maybeShowExtraLifeButton();
  maybeShowHauntButton();
});
