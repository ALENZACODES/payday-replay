// IMPORT BILLS: read a CSV, PDF or picture of a bank or card statement in the browser, find the
// recurring bills with the Python in docs/py/bills.py, let the user review them, then merge them.
// The file is never uploaded. The PDF and picture readers are code fetched on demand from a CDN.
const PDFJS = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/";
const TESSERACT = "https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js";
const MAX_TEXT = 2 * 1024 * 1024, MAX_BINARY = 15 * 1024 * 1024, MAX_PAGES = 30;
const IMAGE_EXT = ["jpg", "jpeg", "png", "webp", "bmp"];
const TEXT_EXT = ["csv", "tsv", "txt"];

const $ = (id) => document.getElementById(id);
const ext = (name) => (name.split(".").pop() || "").toLowerCase();
const nextFrame = () => new Promise((r) => setTimeout(r, 30));

export function fileKind(file) {
  const e = ext(file.name), t = file.type || "";
  if (TEXT_EXT.includes(e) || t === "text/csv" || t === "text/plain") return "csv";
  if (e === "pdf" || t === "application/pdf") return "pdf";
  if (IMAGE_EXT.includes(e) || /^image\/(jpeg|png|webp|bmp)$/.test(t)) return "image";
  return null;
}

async function pdfText(file) {
  const pdfjs = await import(PDFJS + "pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = PDFJS + "pdf.worker.min.mjs";
  const doc = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) }).promise;
  const lines = [];
  for (let p = 1; p <= Math.min(doc.numPages, MAX_PAGES); p++) {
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

export function setupBills({ api, getScenario, applyScenario, audio, sfx }) {
  const dlg = $("bills-dialog");
  if (!dlg || typeof dlg.showModal !== "function") { $("btn-bills")?.setAttribute("hidden", ""); return; }
  const status = $("bills-status"), list = $("bills-list"), review = $("bills-review"), fileIn = $("bills-file");
  let found = [];
  let pairedBase = null;   // set by TRY A SAMPLE STATEMENT: the month the sample bills belong to

  const say = (msg, bad = false) => { status.textContent = msg; status.className = "bills-status" + (bad ? " bad" : ""); };
  const reset = () => { found = []; pairedBase = null; list.replaceChildren(); review.classList.add("hidden"); say(""); };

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
      day.inputMode = "numeric"; day.setAttribute("aria-label", `Due day of the month for ${b.name}`); day.dataset.f = "day";
      const conf = document.createElement("span"); conf.className = "conf";
      conf.textContent = (b.confidence === "low" ? "CHECK: " : b.confidence === "high" ? "SURE: " : "LIKELY: ") + b.why;
      li.append(cb, name, amt, day, conf); list.appendChild(li);
    });
  }

  async function handle(file) {
    reset();
    if (!file) return;
    const kind = fileKind(file);
    if (!kind) { say("That file type is not supported. Use CSV, PDF, JPG, PNG or WEBP.", true); sfx.bad(); return; }
    if (file.size === 0) { say("That file is empty.", true); sfx.bad(); return; }
    if (file.size > (kind === "csv" ? MAX_TEXT : MAX_BINARY)) { say("That file is too large to read here.", true); sfx.bad(); return; }
    say("Reading your file in this browser...");
    await nextFrame();
    let text;
    try {
      if (kind === "csv") text = await file.text();
      else if (kind === "pdf") text = await pdfText(file);
      else text = await imageText(file, say);
    } catch (e) {
      say(kind === "pdf" ? "That PDF could not be read. It may be protected or damaged." : (e && e.message) || "That file could not be read.", true);
      sfx.bad(); return;
    }
    if (!text || !text.trim()) {
      say(kind === "csv" ? "The file has no text." : "No readable text was found. A scanned or very small picture can fail. Try a CSV export.", true);
      sfx.bad(); return;
    }
    analyse(text, kind === "csv" ? "csv" : "text");
  }

  function analyse(text, mode) {
    let out;
    try { out = JSON.parse(api().run_bills(text, mode)); }
    catch { say("Could not read that file.", true); sfx.bad(); return; }
    if (!out.ok) { say(out.errors.join(" "), true); sfx.bad(); return; }
    found = out.bills;
    renderRows();
    review.classList.remove("hidden");
    const low = found.filter((b) => b.confidence === "low").length;
    say(`Found ${found.length} possible bill${found.length === 1 ? "" : "s"}.` + (low ? ` ${low} marked CHECK and not ticked.` : "") +
      (pairedBase ? " Adding them sets up the sample month they belong to, so it replaces your register." : " Review them, fix anything, then add."));
    sfx.start();
  }

  async function trySample() {
    reset();
    say("Loading the sample statement...");
    try {
      const [csv, base] = await Promise.all([
        fetch("sample-statement.csv?v=7").then((r) => { if (!r.ok) throw new Error(); return r.text(); }),
        fetch("sample-month.json?v=7").then((r) => { if (!r.ok) throw new Error(); return r.json(); }),
      ]);
      pairedBase = base;
      analyse(csv, "csv");
    } catch { say("The sample statement could not be loaded. Check your connection.", true); sfx.bad(); }
  }

  function addSelected() {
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
      (out.skipped.length ? ` Skipped ${out.skipped.length} already in the register.` : "") +
      (out.moved.length ? ` ${out.moved.length} due day moved to the last day of the month.` : "");
    $("result").prepend(note); setTimeout(() => note.remove(), 10000);
    sfx.load();
  }

  $("btn-bills").addEventListener("click", () => {
    if (!getScenario()) return;
    audio.unlock(); sfx.blip(); reset(); fileIn.value = ""; dlg.showModal();
  });
  $("bills-choose").addEventListener("click", () => fileIn.click());
  $("bills-sample").addEventListener("click", trySample);
  fileIn.addEventListener("change", () => handle(fileIn.files[0]));
  $("bills-add").addEventListener("click", addSelected);
  $("bills-close").addEventListener("click", () => dlg.close());
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
  window.__payday && (window.__payday.bills = { handle });
  return { handle };
}
