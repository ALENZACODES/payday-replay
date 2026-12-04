// Small pure helpers with no page access, so tests can import them in Node as well as the browser.
// No money is added up here: every balance comes from the Python engine (docs/py/engine.py).

const daysWord = (n) => `${n} day${n !== 1 ? "s" : ""}`;

// Days below zero, reported per timeline. The same calendar day can be short on time and with the
// late paycheck, so the two counts are listed side by side and never added together.
export function replayShortNote(timelines) {
  const [on, ghost] = timelines || [];
  const parts = [];
  if (on && on.shortfall_days > 0) parts.push(`${daysWord(on.shortfall_days)} on time`);
  if (ghost && ghost.shortfall_days > 0) parts.push(`${daysWord(ghost.shortfall_days)} with the late paycheck`);
  return parts.length ? ` Replay is below zero for ${parts.join(" and ")}.` : "";
}

// PDF statements longer than this are refused instead of being read in part.
export const MAX_PDF_PAGES = 30;
export function pdfPageProblem(numPages, max = MAX_PDF_PAGES) {
  if (!Number.isInteger(numPages) || numPages < 1) return "This PDF has no pages that can be read.";
  if (numPages > max) {
    return `This PDF has ${numPages} pages. IMPORT BILLS reads statements of up to ${max} pages, and it will not read only part of a file. Save the pages for one or two months as a separate PDF, or export a CSV from your bank, and try again.`;
  }
  return null;
}

// Rows for the daily balance table, the text version of the chart. Each cell is the lowest balance// of that day (after bills, before deposits), straight from the Python timelines.
export function dailyRows(result, showReplay) {
  if (!result) return { columns: [], rows: [] };
  const [on, ghost] = result.baseline;
  const [ron, rghost] = result.replay.timelines;
  const cols = [{ key: "on", label: "On time", tl: on }];
  if (ghost) cols.push({ key: "ghost", label: `Paycheck ${result.ghost_delay} day${result.ghost_delay !== 1 ? "s" : ""} late`, tl: ghost });
  if (showReplay) {
    cols.push({ key: "replay", label: "Replay, on time", tl: ron });
    if (rghost) cols.push({ key: "replay-ghost", label: "Replay, paycheck late", tl: rghost });
  }
  const rows = [];
  for (let i = 0; i < result.horizon; i++) {
    rows.push({ day: i + 1, cells: cols.map((c) => c.tl.lows[i]) });
  }
  return { columns: cols.map(({ key, label }) => ({ key, label })), rows };
}

// Deep links (Requirement 10). Pure: query string in, a plain object out, no page access, so it is
// unit tested in Node. Recognises sample, delay, buffer, replay and evidence; every other key
// (including v) is ignored silently. A known key with a value outside its set is dropped and listed
// in `ignored` as {param, value, reason} so the interface can name it in one short notice. A repeated
// parameter resolves to its first value (URLSearchParams.get returns the first).
export const DEEP_LINK_SAMPLES = ["demo", "student", "hourly-worker", "freelancer", "multiple-paychecks", "bills-exceed-funds", "deposit-outside-window"];
export const DEEP_LINK_BUFFERS = [0, 25, 50, 100];
export function parseDeepLink(search) {
  const q = new URLSearchParams(search || "");
  const ignored = [];
  const has = (k) => q.has(k);
  // sample
  let sample = null;
  if (has("sample")) {
    const v = q.get("sample");
    if (DEEP_LINK_SAMPLES.includes(v)) sample = v;
    else { ignored.push({ param: "sample", value: v, reason: `Sample must be one of: ${DEEP_LINK_SAMPLES.join(", ")}.` }); }
  }
  // delay 0..5
  let delay = null;
  if (has("delay")) {
    const v = q.get("delay");
    if (/^[0-5]$/.test(v)) delay = Number(v);
    else ignored.push({ param: "delay", value: v, reason: "Delay must be 0 to 5." });
  }
  // buffer 0, 25, 50, 100
  let buffer = null;
  if (has("buffer")) {
    const v = q.get("buffer");
    if (/^\d+$/.test(v) && DEEP_LINK_BUFFERS.includes(Number(v))) buffer = Number(v);
    else ignored.push({ param: "buffer", value: v, reason: "Cushion must be 0, 25, 50 or 100." });
  }
  // replay exactly 1
  let replay = false;
  if (has("replay")) {
    const v = q.get("replay");
    if (v === "1") replay = true;
    else ignored.push({ param: "replay", value: v, reason: "Replay must be 1." });
  }
  // evidence exactly 1
  let evidence = false;
  if (has("evidence")) {
    const v = q.get("evidence");
    if (v === "1") evidence = true;
    else ignored.push({ param: "evidence", value: v, reason: "Evidence must be 1." });
  }
  // Any recognised key present (valid or not) means the app is being deep-linked, so the sample
  // defaults to the demo month when it was not set to a valid id.
  const anyRecognised = ["sample", "delay", "buffer", "replay", "evidence"].some(has);
  if (anyRecognised && sample === null) sample = "demo";
  return { sample, delay, buffer, replay, evidence, ignored };
}
