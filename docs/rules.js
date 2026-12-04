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

// Rows for the daily balance table, the text version of the chart. Each cell is the lowest balance
// of that day (after bills, before deposits), straight from the Python timelines.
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
