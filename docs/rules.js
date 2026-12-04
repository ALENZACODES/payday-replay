// Small pure helpers with no page access, so tests can import them in Node as well as the browser.
// No money is added up here: every balance comes from the Python engine (docs/py/engine.py).

const daysWord = (n) => `${n} day${n !== 1 ? "s" : ""}`;

// Format a cent integer like app.js money(): "-$1,234.50". Kept here too so the pure caption
// helpers below do not depend on page code and can be unit tested in Node.
export function money(c) {
  const s = c < 0 ? "-" : "";
  const a = Math.abs(c);
  const whole = Math.floor(a / 100).toLocaleString("en-CA");
  return `${s}$${whole}.${String(a % 100).padStart(2, "0")}`;
}

// Replay balance caption (Requirement 6.29). Pure: the analyze() result in, the caption string out.
// When the replay is feasible it is the proposed schedule. When it is not (NO SAFE REPLAY) the shown
// column is the on-time replay timeline (timelines[0]). If that timeline is itself short it says so,
// naming its lowest and day; otherwise it names the first other timeline on screen that goes short
// (the late-paycheck timeline), so the caption never reads "still short" over on-time balances that
// are all at or above zero. Balances come from the Python engine; this only formats them.
export function replayBalanceNote(result) {
  const rep = result && result.replay;
  if (!rep) return "";
  if (rep.feasible) {
    return "Replay balance: the proposed schedule, paychecks on time. Moved purchases sit on their new day; the Day box still shows the original day.";
  }
  const tls = rep.timelines || [];
  const onTime = tls[0];
  if (onTime && onTime.worst < 0) {
    return `Replay balance: the closest option, on time. The on-time balance itself goes short (lowest ${money(onTime.worst)} on day ${onTime.worst_day}).`;
  }
  const shortTl = tls.find((t) => t && t.worst < 0);
  if (shortTl) {
    return `Replay balance: the closest option, on time. It goes short in the late-paycheck timeline (lowest ${money(shortTl.worst)} on day ${shortTl.worst_day}).`;
  }
  // No timeline below zero but still not feasible (a cushion above the low): name the timeline that
  // actually holds the lowest achievable balance, so a late-paycheck low is never labelled "on time".
  let lowIdx = -1;
  tls.forEach((t, i) => { if (t && (lowIdx === -1 || t.worst < tls[lowIdx].worst)) lowIdx = i; });
  if (lowIdx === -1) return "Replay balance: the closest option, on time.";
  const low = tls[lowIdx];
  const delay = result.ghost_delay;
  const where = lowIdx === 0
    ? "on time"
    : `the late-paycheck timeline, ${daysWord(delay != null ? delay : lowIdx)} late`;
  return `Replay balance: the closest option, on time. Its lowest is ${money(low.worst)} on day ${low.worst_day}, in ${where}, under the cushion.`;
}

// Pre-REPLAY verdict against the cushion (Requirement 9.9). Pure: the lowest on-screen balance
// before REPLAY (in cents) and the cushion (in cents) in, a {warn, verdict, message} object out.
// When the lowest is below the cushion (even at or above zero) it warns and names the cushion, so
// the pre-REPLAY verdict and colour follow the cushion, not just zero. A $0 cushion never warns on
// its own; a true below-zero shortfall is left to the existing SHORTFALL path (warn is true so the
// caller does not paint it green, but the wording defers to that path).
export function cushionVerdictNote(worstBeforeCents, bufferCents) {
  const buffer = bufferCents || 0;
  if (worstBeforeCents < 0) {
    // A real shortfall: warn, but let the caller's SHORTFALL wording stand.
    return { warn: true, verdict: "", message: "" };
  }
  if (buffer > 0 && worstBeforeCents < buffer) {
    return {
      warn: true,
      verdict: "UNDER CUSHION",
      message: `The lowest point ${money(worstBeforeCents)} stays above zero but dips under your ${money(buffer)} cushion. Press Replay to look for a schedule that keeps the cushion.`,
    };
  }
  return { warn: false, verdict: "", message: "" };
}

// Ghost "bored" line (Requirement 6.30). Delay 0 keeps the original invitation to try Ghost Mode;
// a delay above 0 says nothing dips even with the paycheck that many days late.
export function ghostBoredNote(delay) {
  if (delay > 0) {
    return `Nothing dips below zero, even with the paycheck ${daysWord(delay)} late. The ghost is bored.`;
  }
  return "Nothing dips below zero. The ghost is bored. Try Ghost Mode to see a late paycheck.";
}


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

// Custom safety cushion (Requirement 9.11). Pure: the raw text of the custom whole-dollar input in,
// an error string out, or null when the value is a whole dollar from 0 to 1000. The engine already
// accepts any cushion 0 to $1,000.00 (model.MAX_BUFFER_CENTS); this only guards the input text so the
// interface can show the field's real error and keep the last good cushion. No money math here: the
// value is a whole-dollar count, never a cents calculation.
export function customBufferProblem(value) {
  const s = String(value ?? "").trim();
  if (/^-\d+$/.test(s)) return "Safety cushion must be a whole dollar amount from 0 to 1000.";
  if (!/^\d+$/.test(s)) return "Safety cushion must be a whole dollar amount, like 75.";
  const n = Number(s);
  if (n < 0 || n > 1000) return "Safety cushion must be a whole dollar amount from 0 to 1000.";
  return null;
}

// The action plan text (Requirement 6.53). Pure: a context object built only from strings the engine
// returned or the page already shows, a plain-text plan out. It does no money math; the four tile
// amounts arrive as already-formatted strings read from the DOM, and the move days arrive as labels.
// ctx = { name, delayDays, cushionLabel, verdict, onTimeLow, ghostLow, replayLow, ending,
//         moves: [{ label, fromDay, toDay, fromLabel, toLabel }] }
export function buildPlanText(ctx) {
  const c = ctx || {};
  const moves = Array.isArray(c.moves) ? c.moves : [];
  const delayWord = c.delayDays === 0 ? "on time" : `${c.delayDays} day${c.delayDays === 1 ? "" : "s"} late`;
  const lines = [];
  lines.push("PAYDAY REPLAY — ACTION PLAN");
  lines.push(`Month: ${c.name}`);
  lines.push(`Paycheck: ${delayWord}`);
  lines.push(`Safety cushion: ${c.cushionLabel}`);
  lines.push("");
  lines.push("Moves:");
  for (const m of moves) {
    const from = m.fromLabel || `day ${m.fromDay}`;
    const to = m.toLabel || `day ${m.toDay}`;
    lines.push(`Move ${m.label} from ${from} to ${to}`);
  }
  lines.push("");
  lines.push(`On-time low: ${c.onTimeLow}`);
  lines.push(`Ghost low: ${c.ghostLow}`);
  lines.push(`Replay low: ${c.replayLow}`);
  lines.push(`Ending balance: ${c.ending}`);
  lines.push("");
  lines.push(`Verdict: ${c.verdict}`);
  lines.push("");
  lines.push("This is a simple daily model with no fees, interest or pending holds.");
  return lines.join("\n") + "\n";
}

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
  // buffer: any whole dollar 0 to 1000 (Requirement 10.18). Presets still select their option in the
  // interface; non-preset whole values select "Custom..." with the number filled in.
  let buffer = null;
  if (has("buffer")) {
    const v = q.get("buffer");
    if (/^\d+$/.test(v) && Number(v) >= 0 && Number(v) <= 1000) buffer = Number(v);
    else ignored.push({ param: "buffer", value: v, reason: "Cushion must be a whole dollar amount from 0 to 1000." });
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
  // start YYYY-MM-DD, a real calendar date (Requirement 10.14). Validated by rebuilding it.
  let start = null;
  if (has("start")) {
    const v = q.get("start");
    if (isValidIsoDate(v)) start = v;
    else ignored.push({ param: "start", value: v, reason: "Start date must be a real date like 2026-12-04." });
  }
  // Any recognised key present (valid or not) means the app is being deep-linked, so the sample
  // defaults to the demo month when it was not set to a valid id.
  const anyRecognised = ["sample", "delay", "buffer", "replay", "evidence", "start"].some(has);
  if (anyRecognised && sample === null) sample = "demo";
  return { sample, delay, buffer, replay, evidence, start, ignored };
}

// A strict YYYY-MM-DD that names a real calendar day (so 2026-13-40 and 2026-02-30 are rejected).
// No Date parsing of the string (that would be UTC); the parts are rebuilt in local time and compared.
export function isValidIsoDate(v) {
  if (typeof v !== "string") return false;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v);
  if (!m) return false;
  const y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
  if (mo < 1 || mo > 12 || d < 1 || d > 31) return false;
  const dt = new Date(y, mo - 1, d);
  return dt.getFullYear() === y && dt.getMonth() === mo - 1 && dt.getDate() === d;
}

// Build a deep link for the current state (Requirement 10.13). Pure: a small state object in, an
// absolute URL on the live site out, carrying only parameters parseDeepLink accepts, so that
// parseDeepLink(new URL(buildDeepLink(state)).search) returns the same settings. Default-equal
// values are omitted to keep the link short; the parser treats their absence as the default once
// the link is recognised (sample is always present). No money or math here, only URL text.
const SHARE_BASE = "https://alenza.dev/payday-replay/";
export function buildDeepLink(state) {
  const s = state || {};
  const q = new URLSearchParams();
  // Always include sample so the link is recognised and every other default resolves correctly.
  const sample = DEEP_LINK_SAMPLES.includes(s.sample) ? s.sample : "demo";
  q.set("sample", sample);
  const delay = Number(s.delay);
  if (Number.isInteger(delay) && delay >= 1 && delay <= 5) q.set("delay", String(delay));
  const buffer = Number(s.buffer);
  if (Number.isInteger(buffer) && buffer > 0 && buffer <= 1000) q.set("buffer", String(buffer));
  if (s.replay === true) q.set("replay", "1");
  if (s.start && isValidIsoDate(s.start)) q.set("start", s.start);
  return SHARE_BASE + "?" + q.toString();
}

// Where to scroll a REPLAY result (Requirement 6.50). Pure: the result box height and the viewport
// height in, "verdict" or "result" out. Centring a box taller than the viewport pushes its top above
// the screen, so when the box is taller than the viewport minus 24 px the caller scrolls the verdict
// headline to the top instead; otherwise it centres the box as before.
export function resultScrollTarget(resultHeight, viewportHeight) {
  return resultHeight > viewportHeight - 24 ? "verdict" : "result";
}

// Whether the browser save slot may be written (Requirement 10.16). Pure: a small state object in,
// a boolean out. Writing is allowed only when the save-slot box is ticked, no deep link is driving
// the interface, and the slot is not being held open (a deep link opened over a kept saved month).
// The hold is cleared only by a confirmed tick, so the first gesture on a linked month cannot replace
// the saved month by surprise.
export function slotWriteAllowed({ checked, deepActive, held } = {}) {
  return checked === true && deepActive !== true && held !== true;
}

// A stable key for a month's rows (Requirement 10.17), used to tell whether a sample on screen is
// still the sample as loaded. Pure: a scenario in, a string out. It covers the starting balance, the
// number of days and every transaction, and ignores the Ghost Mode delay, the cushion and the name,
// so a share link names the sample whatever the delay, cushion, start date or REPLAY state, and only
// says "not your own rows" once a row actually differs. No money math: the amounts stay as written.
export function rowsKey(scenario) {
  const sc = scenario || {};
  const txns = (sc.transactions || []).map((t) => ({
    id: t.id, label: t.label, amount: t.amount, day: t.day, kind: t.kind,
    alt_day: t.alt_day ?? null, delayable: t.delayable ?? null,
  }));
  return JSON.stringify([sc.start_balance ?? null, sc.horizon_days ?? null, txns]);
}

// Calendar label for a day number (Requirement 6.42). Pure: a 1-based day and an ISO start date in,
// "day N (Mon D)" out; with no start (empty or invalid) it returns "day N" unchanged, so every
// existing caption is untouched. The date is built in local time from the ISO parts (never
// new Date(iso), which is UTC and can drift a day), then day-1 days are added by a fresh local Date.
export function dayLabel(day, startIso) {
  if (!isValidIsoDate(startIso)) return `day ${day}`;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(startIso);
  const y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
  const dt = new Date(y, mo - 1, d + (day - 1));   // local time; Date normalises month/leap days
  const mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][dt.getMonth()];
  return `day ${day} (${mon} ${dt.getDate()})`;
}
