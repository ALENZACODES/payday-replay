// Transport bar (spec .kiro/specs/transport, Requirement 2). An add-on module that plays the
// month one day at a time under the chart. It never does money math: the readout is copied, as
// text, from the daily balance table rows the page already rendered, and the overlay draws only
// a playhead line and a dimming rectangle (no numbers). It reads window.__payday.state and the
// chart's own scale from the data attributes app.js puts on the chart <svg>.

const BUILD = new URL(import.meta.url).searchParams.get("v") || "";

(function addStyles() {
  if ([...document.styleSheets].some((s) => s.href && s.href.includes("transport.css"))) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = `transport.css?v=${BUILD}`;
  document.head.appendChild(link);
})();

const $ = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";

let timer = null;        // the one play interval
let day = 0;             // playhead day; n means the resting state
let n = 0;               // last day of the month (slider max)
let overlay = null;      // the overlay <svg> drawn over the chart
let observer = null;     // watches #chart so the overlay survives a chart re-render

// ---- the transport bar DOM, built once directly after #chart ----
function ensureBar() {
  let bar = $("transport");
  if (bar) return bar;
  const chart = $("chart");
  if (!chart) return null;
  bar = document.createElement("div");
  bar.id = "transport";
  bar.dataset.state = "rest";
  bar.innerHTML =
    '<div class="tp-row">' +
    '<button type="button" class="tp-btn tp-start" aria-label="To start">\u23EE TO START</button>' +
    '<button type="button" class="tp-btn tp-back" aria-label="Back one day">\u25C0 DAY</button>' +
    '<button type="button" class="tp-btn tp-play" aria-label="Play the month">PLAY</button>' +
    '<button type="button" class="tp-btn tp-forward" aria-label="Forward one day">DAY \u25B6</button>' +
    '<input type="range" class="tp-slider" min="0" value="0" step="1" aria-label="Day">' +
    "</div>" +
    '<p class="tp-readout" role="status" aria-live="polite"></p>';
  chart.insertAdjacentElement("afterend", bar);

  bar.querySelector(".tp-start").addEventListener("click", () => { stop(); setDay(0, true); });
  bar.querySelector(".tp-back").addEventListener("click", () => { stop(); setDay(Math.max(0, day - 1), true); });
  bar.querySelector(".tp-forward").addEventListener("click", () => { stop(); setDay(Math.min(n, day + 1), true); });
  bar.querySelector(".tp-play").addEventListener("click", togglePlay);
  const slider = bar.querySelector(".tp-slider");
  slider.addEventListener("input", () => { stop(); setDay(Number(slider.value), true); });
  return bar;
}

// ---- reading the chart's own scale from the data attributes ----
function chartSvg() {
  const chart = $("chart");
  return chart ? chart.querySelector("svg") : null;
}
function scale() {
  const svg = chartSvg();
  if (!svg || !svg.hasAttribute("data-w")) return null;
  const num = (a) => Number(svg.getAttribute(a));
  return { w: num("data-w"), h: num("data-h"), l: num("data-l"), r: num("data-r"), t: num("data-t"), b: num("data-b"), n: num("data-n"), viewBox: svg.getAttribute("viewBox") };
}
// x(d) = l + (d / n) * (w - l - r), the chart's own mapping.
function xFor(sc, d) {
  return sc.l + (d / sc.n) * (sc.w - sc.l - sc.r);
}

// ---- the overlay: one playhead line and one dimming rectangle, re-attached as the chart redraws ----
function ensureOverlay() {
  const chart = $("chart");
  const svg = chartSvg();
  if (!chart || !svg) return null;
  if (overlay && overlay.parentNode === chart) return overlay;
  overlay = document.createElementNS(SVG_NS, "svg");
  overlay.id = "transport-overlay";
  overlay.setAttribute("viewBox", svg.getAttribute("viewBox"));
  overlay.setAttribute("preserveAspectRatio", "none");
  overlay.setAttribute("aria-hidden", "true");
  // Appended after the chart's own svg, which must stay the first svg in #chart.
  if (markingSelf) { /* no-op: flag handled by observer */ }
  markingSelf = true;
  chart.appendChild(overlay);
  markingSelf = false;
  return overlay;
}

let markingSelf = false;

function drawOverlay() {
  const sc = scale();
  const chart = $("chart");
  if (!chart) return;
  const ov = ensureOverlay();
  if (!ov || !sc) return;
  ov.setAttribute("viewBox", sc.viewBox);
  // Clear whatever is there.
  while (ov.firstChild) ov.removeChild(ov.firstChild);
  // Resting state (playhead at the last day): no line, no dimming, so the chart is untouched.
  if (day >= n) return;
  const x = xFor(sc, day);
  const line = document.createElementNS(SVG_NS, "line");
  line.setAttribute("x1", x); line.setAttribute("x2", x);
  line.setAttribute("y1", sc.t); line.setAttribute("y2", sc.h - sc.b);
  line.setAttribute("stroke", "#F7EFD6");      /* Cream playhead */
  line.setAttribute("stroke-width", "3");
  const rect = document.createElementNS(SVG_NS, "rect");
  rect.setAttribute("x", x);
  rect.setAttribute("y", "0");
  rect.setAttribute("width", Math.max(0, (sc.w - sc.r) - x));
  rect.setAttribute("height", sc.h);
  rect.setAttribute("fill", "#111526");        /* Midnight, the page/chart background */
  rect.setAttribute("opacity", "0.8");
  ov.appendChild(rect);
  ov.appendChild(line);
}

// A MutationObserver re-attaches the overlay whenever renderChart() replaces #chart's svg
// (on a refresh or a window resize). It ignores the mutation caused by appending the overlay.
function watchChart() {
  const chart = $("chart");
  if (!chart || observer) return;
  observer = new MutationObserver(() => {
    if (markingSelf) return;
    // The chart's own svg was replaced; drop the stale overlay and redraw.
    if (overlay && overlay.parentNode !== chart) overlay = null;
    if (!chart.contains(overlay)) overlay = null;
    drawOverlay();
  });
  observer.observe(chart, { childList: true });
}

// ---- the readout: copied from the daily balance table, with day 0 showing the start balance ----
function tableNames() {
  const ths = [...document.querySelectorAll("#daily-table thead th")];
  // The first header is "Day"; the rest name the timelines on screen.
  return ths.slice(1).map((th) => th.textContent.trim());
}
function readoutFor(d) {
  if (d <= 0) {
    const sb = $("start-bal");
    const startText = sb ? sb.value : "";
    return `Start: $${startText}`;
  }
  const rows = [...document.querySelectorAll("#daily-table tbody tr")];
  const row = rows[d - 1];
  if (!row) return `Day ${d}:`;
  const names = tableNames();
  const cells = [...row.querySelectorAll("td")].map((c) => c.textContent.trim());
  const parts = cells.map((amt, i) => `${names[i] || ""} ${amt}`.trim());
  return `Day ${d}: ${parts.join(" \u00B7 ")}`;
}

// ---- playhead movement ----
function setDay(d, announce) {
  day = d;
  const bar = $("transport");
  if (!bar) return;
  const slider = bar.querySelector(".tp-slider");
  slider.value = String(d);
  const readout = readoutFor(d);
  // The readout is announced politely when stepping or dragging, not on every frame while playing.
  const live = bar.querySelector(".tp-readout");
  if (announce) {
    live.textContent = readout;
  } else {
    live.textContent = readout;              // kept current for aria-valuetext and sighted use
  }
  slider.setAttribute("aria-valuetext", readout);
  drawOverlay();
}

function restLabel() {
  const bar = $("transport");
  if (bar) bar.querySelector(".tp-play").textContent = "PLAY";
}

function stop() {
  if (timer) { clearInterval(timer); timer = null; }
  const bar = $("transport");
  if (bar) {
    bar.dataset.state = day >= n ? "rest" : "paused";
    restLabel();
  }
}

function togglePlay() {
  const bar = $("transport");
  if (!bar) return;
  if (timer) {                    // PAUSE
    clearInterval(timer); timer = null;
    bar.dataset.state = day >= n ? "rest" : "paused";
    restLabel();
    return;
  }
  // PLAY. Start from day 0 if resting at the last day.
  if (day >= n) setDay(0, false);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) {
    setDay(n, true);
    bar.dataset.state = "rest";
    restLabel();
    return;
  }
  bar.dataset.state = "playing";
  bar.querySelector(".tp-play").textContent = "PAUSE";
  const period = Math.max(16, 3000 / n);     // whole month in about three seconds
  timer = setInterval(() => {
    if (day >= n) {
      clearInterval(timer); timer = null;
      bar.dataset.state = "rest";
      restLabel();
      setDay(n, true);
      return;
    }
    setDay(day + 1, false);                   // not announced on every frame
  }, period);
}

// ---- react to a month change: stop, return to rest, take the new range ----
function reset(ok) {
  const bar = ensureBar();
  if (!bar) return;
  watchChart();
  if (timer) { clearInterval(timer); timer = null; }
  const pd = window.__payday;
  const state = pd && pd.state;
  // window.__payday is set by main() just after the first refresh, so retry if it is not ready.
  if (ok && !state) { setTimeout(() => reset(ok), 0); return; }
  if (!ok || !state || !state.result) {
    bar.classList.add("hidden");
    bar.dataset.state = "rest";
    if (overlay) { while (overlay.firstChild) overlay.removeChild(overlay.firstChild); }
    return;
  }
  bar.classList.remove("hidden");
  n = state.result.horizon;
  const slider = bar.querySelector(".tp-slider");
  slider.max = String(n);
  day = n;                        // resting state: playhead at the last day
  bar.dataset.state = "rest";
  restLabel();
  setDay(n, false);
}

document.addEventListener("payday:refresh", (e) => {
  reset(!!(e.detail && e.detail.ok));
});

// The chart is also redrawn on window resize without a refresh; redraw the overlay too.
addEventListener("resize", () => {
  // Let the chart's own resize handler run first, then re-draw the overlay from the new scale.
  setTimeout(() => { if ($("transport") && !$("transport").classList.contains("hidden")) drawOverlay(); }, 200);
});
