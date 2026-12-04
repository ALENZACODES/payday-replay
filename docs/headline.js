// Answer-first headline (spec .kiro/specs/transport, Requirement 1). An add-on module that
// puts the verdict and one plain sentence at the top of the Timeline panel. It never does money
// math: every amount it shows is copied, as text, from a score tile the page already rendered.
// It reads window.__payday.state and listens for the payday:refresh events app.js dispatches.
import { dayLabel } from "./rules.js?v=19";

const BUILD = new URL(import.meta.url).searchParams.get("v") || "";

// This module injects its own stylesheet, stamped with the same build as the module.
(function addStyles() {
  const href = `headline.css?v=${BUILD}`;
  if ([...document.styleSheets].some((s) => s.href && s.href.includes("headline.css"))) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = href;
  document.head.appendChild(link);
})();

const $ = (id) => document.getElementById(id);

// Build the card once and put it first inside the Timeline panel, before the panel head's siblings.
function ensureCard() {
  let card = $("headline");
  if (card) return card;
  const panel = document.querySelector("section.play");
  if (!panel) return null;
  card = document.createElement("button");
  card.id = "headline";
  card.type = "button";
  card.className = "headline hidden";
  card.innerHTML =
    '<strong class="headline-verdict"></strong>' +
    '<span class="headline-sentence"></span>';
  // Insert directly after .panel-head so it reads first; fall back to the panel start.
  const head = panel.querySelector(".panel-head");
  if (head && head.nextSibling) panel.insertBefore(card, head.nextSibling);
  else panel.insertBefore(card, panel.firstChild);
  // Activating the card brings the result box into view, matching the app's reduced-motion handling.
  const bringIntoView = () => {
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("result").scrollIntoView(reduce ? { block: "nearest" } : { block: "center" });
  };
  card.addEventListener("click", bringIntoView);
  return card;
}

function monthStartIso() {
  const el = $("month-start");
  return el ? el.value : "";
}

// The day number, carrying its calendar date when a start date is set (via rules.js dayLabel).
function dayText(day) {
  return dayLabel(day, monthStartIso());
}

// Copy an amount, as text, from a score tile's <b>, mirroring the colour class the tile set.
// Returns {text, cls} where cls is "pos", "neg" or "" — never a computed or reformatted value.
function tileAmount(id) {
  const b = $(id) && $(id).querySelector("b");
  if (!b) return { text: "", cls: "" };
  const cls = b.classList.contains("neg") ? "neg" : b.classList.contains("pos") ? "pos" : "";
  return { text: b.textContent, cls };
}

// Decide which baseline timeline holds the lower low. A comparison of integer worst values,
// never arithmetic. Returns {tile, timeline, late} where late marks the late (ghost) timeline.
function lowerBaseline(state) {
  const base = state.result.baseline;
  const on = base[0];
  const ghost = base.length > 1 ? base[1] : null;
  if (ghost && ghost.worst < on.worst) {
    return { tile: "s-ghost", timeline: ghost, late: true };
  }
  return { tile: "s-on", timeline: on, late: false };
}

function setAmount(span, amt) {
  span.textContent = amt.text;
  span.className = "headline-amount" + (amt.cls ? " " + amt.cls : "");
}

function render(ok) {
  const card = ensureCard();
  if (!card) return;
  const pd = window.__payday;
  const state = pd && pd.state;
  // window.__payday is set by main() just after the first refresh, so the very first
  // payday:refresh can arrive before it exists. Retry on the next tick in that case.
  if (ok && !state) { setTimeout(() => render(ok), 0); return; }
  if (!ok || !state || !state.result || state.valid === false) {
    card.classList.add("hidden");
    return;
  }

  const verdictEl = $("verdict");
  card.querySelector(".headline-verdict").textContent = verdictEl ? verdictEl.textContent.trim() : "";

  const sentence = card.querySelector(".headline-sentence");
  sentence.textContent = "";

  const low = lowerBaseline(state);
  const ghostDelay = state.result.ghost_delay;

  if (state.mode === "replay") {
    // "<lowest before> → <replay low>" plus a tail that depends on the verdict.
    const before = tileAmount(low.tile);
    const replay = tileAmount("s-replay");
    const beforeSpan = document.createElement("span");
    setAmount(beforeSpan, before);
    const arrow = document.createTextNode(" \u2192 ");
    const afterSpan = document.createElement("span");
    setAmount(afterSpan, replay);
    sentence.append(beforeSpan, arrow, afterSpan);
    const verdict = card.querySelector(".headline-verdict").textContent;
    if (verdict === "NO SAFE REPLAY") {
      sentence.append(document.createTextNode(" closest option, still short"));
    } else {
      const n = state.result.replay.moves.length;
      sentence.append(document.createTextNode(` with ${n} change${n === 1 ? "" : "s"} you allowed`));
    }
  } else {
    // "Lowest point: <amount> on day <d>." with the late suffix when the late low is the lower.
    sentence.append(document.createTextNode("Lowest point: "));
    const amtSpan = document.createElement("span");
    setAmount(amtSpan, tileAmount(low.tile));
    sentence.append(amtSpan);
    sentence.append(document.createTextNode(` on ${dayText(low.timeline.worst_day)}`));
    if (low.late && ghostDelay > 0) {
      sentence.append(document.createTextNode(`, if payday is ${ghostDelay} day${ghostDelay === 1 ? "" : "s"} late`));
    }
    sentence.append(document.createTextNode("."));
  }

  card.classList.remove("hidden");
}

document.addEventListener("payday:refresh", (e) => {
  render(!!(e.detail && e.detail.ok));
});
