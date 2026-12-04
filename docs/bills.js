// IMPORT BILLS: read a CSV, PDF or picture of a bank or card statement in the browser, find the
// recurring bills with the Python in docs/py/bills.py, let the user review them, then merge them.
// The file is never uploaded. The PDF and picture readers are code fetched on demand from a CDN.
const PDFJS = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/";
const TESSERACT = "https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js";
import { pdfPageProblem } from "./rules.js?v=16";
const MAX_TEXT = 2 * 1024 * 1024, MAX_BINARY = 15 * 1024 * 1024;
const IMAGE_EXT = ["jpg", "jpeg", "png", "webp", "bmp"];
const TEXT_EXT = ["csv", "tsv", "txt"];

const $ = (id) => document.getElementById(id);
const ext = (name) => (name.split(".").pop() || "").toLowerCase();
const nextFrame = () => new Promise((r) => setTimeout(r, 30));

// QIF (Quicken Interchange Format) parser (Requirement 7.23). Pure: QIF text in, an array of rows
// {date: "YYYY-MM-DD", desc, amount} out, each the same shape the CSV path hands the Python importer.
// The amount is kept exactly as written (thousands commas and sign); no cents math happens here, so
// a positive T stays positive (money in) and a negative T stays negative (money out). The browser
// turns these rows into a small CSV and runs them through the existing Python importer (bills.extract),
// which parses amounts to cents with decimal.Decimal. Only !Type:Bank records are read.
export function qifToRows(text) {
  return qifScan(text).rows;
}

// Scan QIF text, returning both the rows and the number of records that produced no row (no readable
// date, no amount, or no payee or memo), for the status line (Requirement 7.25). A record is any
// block ended by a `^` terminator, plus a trailing block with at least one field. Pure: QIF text in,
// { rows, skipped } out. No cents math here; the Python importer parses amounts.
export function qifScan(text) {
  if (typeof text !== "string") return { rows: [], skipped: 0 };
  const rows = [];
  let skipped = 0;
  let cur = {};
  let started = false;
  let hasFields = false;
  const flush = () => {
    const row = recordToRow(cur);
    if (row) rows.push(row);
    else if (hasFields) skipped += 1;   // a real record that produced no row
    cur = {};
    hasFields = false;
  };
  for (const raw of text.split(/\r\n|\r|\n/)) {
    const line = raw.replace(/\s+$/, "");
    if (!line) continue;
    if (line[0] === "!") { started = true; cur = {}; hasFields = false; continue; }   // header such as !Type:Bank
    if (line === "^") { flush(); continue; }
    const code = line[0];
    const val = line.slice(1).trim();
    hasFields = true;
    // First field wins for a given code within a record (a well-formed QIF has one each).
    if (!(code in cur)) cur[code] = val;
  }
  // A file may end without a trailing ^; flush the last record too.
  flush();
  return started ? { rows, skipped } : { rows: [], skipped: 0 };
}

function recordToRow(cur) {
  const iso = qifDateToIso(cur.D);
  const amount = qifAmount(cur.T);
  if (!iso || amount === null) return null;
  const desc = (cur.P || cur.M || "").trim();
  if (!desc) return null;
  return { date: iso, desc, amount };
}

// A QIF amount field kept exactly as written, trimmed. Returns the string, or null when absent. No
// cents conversion is done here (money math stays in Python); the Python importer parses it.
function qifAmount(t) {
  if (t == null) return null;
  const s = String(t).trim();
  return s ? s : null;
}

// Parse a QIF date into "YYYY-MM-DD" in local-calendar terms (no time zones). Quicken pads the day
// and month with spaces (e.g. "6/ 1/94", "12/ 5'03"), so whitespace is stripped before matching.
// Years after an apostrophe may be one to four digits: a one-digit year means 2000 plus the digit
// ("' 8" -> 2008, "' 0" -> 2000); a two-digit year uses the 'YY convention; a three-digit year is
// rejected. Returns null when it is not a date.
function qifDateToIso(d) {
  if (d == null) return null;
  const s = String(d).replace(/\s+/g, "");   // Quicken pads with spaces; ignore them all
  const m = /^(\d{1,2})[\/\-.](\d{1,2})(['\/\-.])(\d{1,4})$/.exec(s);
  if (!m) return null;
  const mo = Number(m[1]), day = Number(m[2]);
  const sep = m[3], yDigits = m[4];
  let yr;
  if (yDigits.length === 1) {
    if (sep !== "'") return null;   // one digit is valid only after an apostrophe
    yr = 2000 + Number(yDigits);
  } else if (yDigits.length === 2) {
    const y2 = Number(yDigits);
    yr = y2 < 70 ? 2000 + y2 : 1900 + y2;    // Quicken 'YY convention
  } else if (yDigits.length === 3) {
    return null;   // three-digit years are not a Quicken form
  } else {
    yr = Number(yDigits);   // four-digit year as written
  }
  if (mo < 1 || mo > 12 || day < 1 || day > 31) return null;
  return `${yr}-${String(mo).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}


export function fileKind(file) {
  const e = ext(file.name), t = file.type || "";
  if (e === "qif") return "qif";
  if (TEXT_EXT.includes(e) || t === "text/csv" || t === "text/plain") return "csv";
  if (e === "pdf" || t === "application/pdf") return "pdf";
  if (IMAGE_EXT.includes(e) || /^image\/(jpeg|png|webp|bmp)$/.test(t)) return "image";
  return null;
}

// A QIF file's rows become a small CSV in exactly the shape the CSV path feeds Python, so the same
// recurring detection, review table, validation and merge are reused. No cents math in JavaScript.
function qifToCsv(text) {
  const { rows, skipped } = qifScan(text);
  const esc = (v) => {
    const s = String(v);
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  };
  const lines = ["Date,Description,Amount"];
  for (const r of rows) lines.push([r.date, r.desc, r.amount].map(esc).join(","));
  return { csv: lines.join("\n"), count: rows.length, skipped, total: rows.length + skipped };
}

async function pdfText(file) {
  const pdfjs = await import(PDFJS + "pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = PDFJS + "pdf.worker.min.mjs";
  const doc = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) }).promise;
  // A long PDF is refused with a clear message instead of being read in part (rules.js).
  const tooLong = pdfPageProblem(doc.numPages);
  if (tooLong) { const err = new Error(tooLong); err.userMessage = tooLong; throw err; }
  const lines = [];
  for (let p = 1; p <= doc.numPages; p++) {
    const content = await (await doc.getPage(p)).getTextContent();
    const rows = [];
    for (const it of content.items) {
      if (!it.str || !it.str.trim()) continue;
      const y = it.transform[5], x = it.transform[4];
      let row = rows.find((r) => Math.abs(r.y - y) < 3);
      if (!row) { row = { y, parts: [] }; rows.push(row); }
      row.parts.push({ x, s: it.str });
    }
    rows.sort((a, b) => b.y - a.y);
    for (const r of rows) {
      r.parts.sort((a, b) => a.x - b.x);
      lines.push(r.parts.map((q) => q.s).join("  "));
    }
  }
  return lines.join("\n");
}

function loadScript(src) {
  return new Promise((resolve, reject) => {
    if (window.Tesseract) return resolve();
    const s = document.createElement("script");
    s.src = src; s.crossOrigin = "anonymous"; s.onload = resolve;
    s.onerror = () => reject(new Error("The picture reader could not be loaded. Check your connection and try again."));
    document.head.appendChild(s);
  });
}
async function imageText(file, onStatus) {
  onStatus("Loading the picture reader. This happens once and downloads the reader, not your file.");
  await loadScript(TESSERACT);
  onStatus("Reading the picture on this device. This can take a little while.");
  const { data } = await window.Tesseract.recognize(file, "eng");
  return data.text || "";
}

export function setupBills({ api, getScenario, applyScenario, confirmReplace = async () => true, audio, sfx }) {
  const dlg = $("bills-dialog");
  if (!dlg || typeof dlg.showModal !== "function") { $("btn-bills")?.setAttribute("hidden", ""); return; }
  const status = $("bills-status"), list = $("bills-list"), review = $("bills-review"), fileIn = $("bills-file");
  let found = [];
  let pairedBase = null;   // set by TRY A SAMPLE STATEMENT: the month the sample bills belong to
  let lastRead = null;     // { text, mode } so the two options below can re-read the same file
  let qifSkip = null;      // { total, skipped } for the QIF status sentence (Requirement 7.25)
  let ticket = 0;          // every read gets a number; an older read that finishes late is dropped
  const signSel = $("bills-sign"), dateSel = $("bills-datefmt");
  const busy = (on) => ["bills-choose", "bills-sample", "bills-add", "bills-sign", "bills-datefmt"].forEach((id) => { $(id).disabled = on; });

  const say = (msg, bad = false) => { status.textContent = msg; status.className = "bills-status" + (bad ? " bad" : ""); };
  const reset = () => { found = []; pairedBase = null; lastRead = null; qifSkip = null; list.replaceChildren(); review.classList.add("hidden"); say(""); };

  function renderRows() {
    list.replaceChildren();
    found.forEach((b, i) => {
      const li = document.createElement("li"); li.className = "bill-row" + (b.confidence === "low" ? " low" : "");
      const cb = Object.assign(document.createElement("input"), { type: "checkbox", checked: b.confidence !== "low" });
      cb.setAttribute("aria-label", `Include ${b.name}`); cb.dataset.i = i; cb.dataset.f = "pick";
      const name = Object.assign(document.createElement("input"), { type: "text", value: b.name, maxLength: 40 });
      name.setAttribute("aria-label", `Name for bill ${i + 1}`); name.dataset.f = "label";
      const amt = Object.assign(document.createElement("input"), { type: "text", value: b.amount });
      amt.inputMode = "decimal"; amt.setAttribute("aria-label", `Amount in dollars for ${b.name}`); amt.dataset.f = "amount";
      const day = Object.assign(document.createElement("input"), { type: "text", value: String(b.day) });
      day.inputMode = "numeric"; day.setAttribute("aria-label", `Estimated payment day of the month for ${b.name}`); day.dataset.f = "day";
      const conf = document.createElement("span"); conf.className = "conf";
      conf.textContent = (b.confidence === "low" ? "CHECK: " : b.confidence === "high" ? "HIGH CONFIDENCE: " : "LIKELY: ") + b.why;
      li.append(cb, name, amt, day, conf); list.appendChild(li);
    });
  }

  async function handle(file) {
    const mine = ++ticket;
    reset();
    if (!file) return;
    const kind = fileKind(file);
    if (!kind) { say("That file type is not supported. Use CSV, QIF, PDF, JPG, PNG or WEBP.", true); sfx.bad(); return; }
    if (file.size === 0) { say("That file is empty.", true); sfx.bad(); return; }
    if (file.size > (kind === "csv" || kind === "qif" ? MAX_TEXT : MAX_BINARY)) { say("That file is too large to read here.", true); sfx.bad(); return; }
    say("Reading your file in this browser...");
    busy(true);
    await nextFrame();
    let text;
    let qifCount = null;
    try {
      if (kind === "csv") text = await file.text();
      else if (kind === "qif") {
        const out = qifToCsv(await file.text());
        text = out.csv;
        qifCount = out.count;
        qifSkip = { total: out.total, skipped: out.skipped };
      } else if (kind === "pdf") text = await pdfText(file);
      else text = await imageText(file, say);
    } catch (e) {
      if (mine !== ticket) return;
      busy(false);
      say(e && e.userMessage ? e.userMessage
        : kind === "pdf" ? "That PDF could not be read. It may be protected or damaged." : (e && e.message) || "That file could not be read.", true);
      sfx.bad(); return;
    }
    if (mine !== ticket) return;      // a newer read started while this one was working
    busy(false);
    if (kind === "qif" && !qifCount) {
      say("No Quicken (QIF) bank records were found in that file. IMPORT BILLS reads !Type:Bank records with a date, an amount and a payee.", true);
      sfx.bad(); return;
    }
    if (!text || !text.trim()) {
      say(kind === "csv" || kind === "qif" ? "The file has no text." : "No readable text was found. A scanned or very small picture can fail. Try a CSV export.", true);
      sfx.bad(); return;
    }
    // QIF was converted to CSV text; everything else keeps its own reader's mode.
    analyse(text, kind === "pdf" || kind === "image" ? "text" : "csv");
  }

  function analyse(text, mode) {
    lastRead = { text, mode };
    let out;
    try { out = JSON.parse(api().run_bills(text, mode, signSel.value, dateSel.value)); }
    catch { say("Could not read that file.", true); sfx.bad(); return; }
    found = []; list.replaceChildren(); review.classList.add("hidden");
    if (!out.ok) {
      // Never guess an ambiguous date: say what each reading would find and wait for a choice.
      say(out.errors.join(" "), true); sfx.bad();
      if (out.needs_date_format) dateSel.focus();
      return;
    }
    found = out.bills;
    renderRows();
    review.classList.remove("hidden");
    const low = found.filter((b) => b.confidence === "low").length;
    const how = out.money_out === "positive" ? " Money out was read as a plain positive number."
      : out.money_out === "negative" ? " Money out was read as a minus number." : "";
    // QIF files report how many records were skipped for having no readable date, amount or payee
    // (Requirement 7.25). The sentence appears only when something was skipped.
    const qifNote = (qifSkip && qifSkip.skipped > 0)
      ? ` Read ${qifSkip.total} QIF records, skipped ${qifSkip.skipped} that had no readable date, amount or payee.`
      : "";
    say(`Found ${found.length} possible bill${found.length === 1 ? "" : "s"}.` + (low ? ` ${low} marked CHECK and not ticked.` : "") + how + qifNote +
      (pairedBase ? " Adding them sets up the sample month they belong to, so it replaces your register." : " Review them, fix anything, then add. If the bills look wrong, change the options above."));
    sfx.start();
  }

  // Changing an option reads the same file again with the new choice.
  const reread = () => { if (lastRead && !pairedBase) analyse(lastRead.text, lastRead.mode); };
  signSel.addEventListener("change", reread);
  dateSel.addEventListener("change", reread);

  async function trySample() {
    const mine = ++ticket;
    reset();
    signSel.value = "auto"; dateSel.value = "auto";
    say("Loading the sample statement...");
    busy(true);
    try {
      const [csv, base] = await Promise.all([
        fetch("sample-statement.csv?v=16").then((r) => { if (!r.ok) throw new Error(); return r.text(); }),
        fetch("sample-month.json?v=16").then((r) => { if (!r.ok) throw new Error(); return r.json(); }),
      ]);
      if (mine !== ticket) return;
      busy(false);
      pairedBase = base;
      analyse(csv, "csv");
    } catch {
      if (mine !== ticket) return;
      busy(false);
      say("The sample statement could not be loaded. Check your connection.", true); sfx.bad();
    }
  }

  async function addSelected() {
    const rows = [];
    for (const li of list.children) {
      if (!li.querySelector('[data-f="pick"]').checked) continue;
      rows.push({
        label: li.querySelector('[data-f="label"]').value,
        amount: li.querySelector('[data-f="amount"]').value,
        day: li.querySelector('[data-f="day"]').value.trim(),
      });
    }
    if (!rows.length) { say("Tick at least one bill to add.", true); return; }
    if (pairedBase && !(await confirmReplace("The sample statement comes with its own sample month, so adding it replaces the month on screen. Press SAVE first if you want to keep your changes."))) return;
    let out;
    try { out = JSON.parse(api().run_add_bills(JSON.stringify(pairedBase || getScenario()), JSON.stringify(rows))); }
    catch { say("Could not add those bills.", true); return; }
    if (!out.ok) { say(out.errors.join(" "), true); sfx.bad(); return; }
    applyScenario(out.scenario);
    pairedBase = null;
    dlg.close();
    const note = document.createElement("p");
    note.className = "hint"; note.setAttribute("role", "status");
    note.textContent = `Added ${out.added} bill${out.added === 1 ? "" : "s"} from your file.` +
      (out.skipped.length ? ` Skipped ${out.skipped.length} already in the register with the same name, amount and day. If you really owe it twice on that day, add the second one in the register yourself.` : "") +
      (out.moved.length ? ` ${out.moved.length} due day moved to the last day of the month.` : "");
    $("result").prepend(note); setTimeout(() => note.remove(), 10000);
    sfx.load();
  }

  $("btn-bills").addEventListener("click", () => {
    if (!getScenario()) return;
    audio.unlock(); sfx.blip(); ++ticket; busy(false); reset(); fileIn.value = ""; signSel.value = "auto"; dateSel.value = "auto"; dlg.showModal();
  });
  $("bills-choose").addEventListener("click", () => fileIn.click());
  $("bills-sample").addEventListener("click", trySample);
  fileIn.addEventListener("change", () => handle(fileIn.files[0]));
  $("bills-add").addEventListener("click", addSelected);
  $("bills-close").addEventListener("click", () => dlg.close());
  dlg.addEventListener("close", () => { ++ticket; busy(false); });   // Esc or CLOSE: drop any read still running
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
  window.__payday && (window.__payday.bills = { handle });
  return { handle };
}
