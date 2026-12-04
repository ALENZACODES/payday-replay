// Part C of "Files in and out": BUILD A MONTH FROM THIS FILE, added to the IMPORT BILLS dialog.
// docs/bills.js keeps the file text it read private, so this module listens for `change` on the
// file input itself, reads the same File again, and decides whether to offer the button. A CSV or
// QIF file that holds deposits from one payer in two or more calendar months qualifies; a PDF or a
// picture never does. All money math stays in Python: the month is built by bills.run_build_month
// and loaded through window.__payday.load. No amounts are computed here.
import { qifToRows } from "./bills.js?v=16";
import { fileKind } from "./bills.js?v=16";

export function setupBuildMonth({ BUILD }) {
  const fileIn = document.getElementById("bills-file");
  const dialog = document.getElementById("bills-dialog");
  const review = document.getElementById("bills-review");
  if (!fileIn || !dialog || !review) return;

  // The button lives in the import dialog's own DOM, after the review block's ADD button.
  let btn = document.getElementById("build-month-btn");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "build-month-btn";
    btn.type = "button";
    btn.className = "btn btn-gold";
    btn.textContent = "BUILD A MONTH FROM THIS FILE";
    btn.hidden = true;
    btn.style.marginTop = "10px";
    const addBtn = document.getElementById("bills-add");
    (addBtn ? addBtn.parentNode : review).insertBefore(btn, addBtn ? addBtn.nextSibling : null);
  }
  const say = (msg) => {
    const status = document.getElementById("bills-status");
    if (status) status.textContent = msg;
  };

  let pendingCsv = null;   // CSV text of the last qualifying file, ready to build from

  // Turn QIF rows into a tiny CSV in the shape the Python importer reads (same as bills.js does).
  function qifToCsv(text) {
    const rows = qifToRows(text);
    const esc = (v) => { const s = String(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    const lines = ["Date,Description,Amount"];
    for (const r of rows) lines.push([r.date, r.desc, r.amount].map(esc).join(","));
    return lines.join("\n");
  }

  // Decide if a CSV holds deposits from one payer in two or more calendar months. Pure string work:
  // group positive-amount rows by a coarse payee key and a (year, month) and look for a repeat.
  function qualifies(csv) {
    const lines = csv.split(/\r\n|\r|\n/).filter((l) => l.trim());
    if (lines.length < 2) return false;
    const groups = new Map();
    for (let i = 1; i < lines.length; i++) {
      const cols = splitCsvLine(lines[i]);
      if (cols.length < 3) continue;
      const iso = cols[0].trim();
      const desc = cols[1].trim();
      const amt = cols[2].trim();
      const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
      if (!m) continue;
      // money in: a positive amount (no leading minus), with a number in it
      if (/^-/.test(amt) || !/\d/.test(amt)) continue;
      const key = payeeKey(desc);
      if (!key) continue;
      const ym = `${m[1]}-${m[2]}`;
      if (!groups.has(key)) groups.set(key, new Set());
      groups.get(key).add(ym);
    }
    for (const months of groups.values()) if (months.size >= 2) return true;
    return false;
  }

  function payeeKey(desc) {
    let s = desc.toUpperCase();
    s = s.replace(/\b(POS|PURCHASE|PAYMENT|DEBIT|ONLINE|VISA)\b/g, " ");
    s = s.replace(/[#*]\s?\d+|\b\d[\d-]*\b|[^A-Z ]/g, " ");
    return s.split(/\s+/).filter((w) => w.length > 1).slice(0, 3).join(" ");
  }

  function splitCsvLine(line) {
    const out = [];
    let cur = "", inq = false;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (inq) {
        if (c === '"' && line[i + 1] === '"') { cur += '"'; i++; }
        else if (c === '"') inq = false;
        else cur += c;
      } else if (c === '"') inq = true;
      else if (c === ",") { out.push(cur); cur = ""; }
      else cur += c;
    }
    out.push(cur);
    return out;
  }

  async function examine(file) {
    btn.hidden = true;
    pendingCsv = null;
    if (!file) return;
    const kind = fileKind(file);
    if (kind !== "csv" && kind !== "qif") return;   // PDF and pictures never offer the button
    let csv;
    try {
      const text = await file.text();
      csv = kind === "qif" ? qifToCsv(text) : text;
    } catch { return; }
    if (qualifies(csv)) {
      pendingCsv = csv;
      btn.hidden = false;
    }
  }

  fileIn.addEventListener("change", () => examine(fileIn.files[0]));

  // The existing confirm dialog, reused.
  function confirmReplace(what) {
    const dlg = document.getElementById("confirm-dialog");
    const st = window.__payday && window.__payday.state;
    const dirty = window.__payday && window.__payday.isDirty && window.__payday.isDirty();
    if (!dirty) return Promise.resolve(true);
    if (!dlg || typeof dlg.showModal !== "function") return Promise.resolve(window.confirm(what));
    const txt = document.getElementById("confirm-text");
    if (txt) txt.textContent = what;
    dlg.returnValue = "";
    return new Promise((resolve) => {
      dlg.addEventListener("close", () => resolve(dlg.returnValue === "yes"), { once: true });
      dlg.showModal();
    });
  }

  btn.addEventListener("click", async () => {
    if (!pendingCsv) return;
    const st = window.__payday.state;
    const startBal = (document.getElementById("start-bal") || {}).value || (st.scenario && st.scenario.start_balance) || "0.00";
    let out;
    try {
      const bills = st.py.pyimport("bills");
      out = JSON.parse(bills.run_build_month(pendingCsv, "csv", "auto", "auto", String(startBal)));
    } catch (e) {
      say("Could not build a month from that file.");
      return;
    }
    if (!out.ok) { say(out.errors.join(" ")); return; }
    if (!(await confirmReplace("Build a month from this file? It replaces the month on screen. Press SAVE first if you want to keep it."))) return;
    window.__payday.load(out.scenario, { touched: true });
    dialog.close();
    const note = document.createElement("p");
    note.className = "hint";
    note.setAttribute("role", "status");
    note.textContent = `Built from your file: ${out.bills} bills and ${out.paychecks} paychecks. Check the starting balance, then mark what can wait as Flexible.`;
    const result = document.getElementById("result");
    if (result) { result.prepend(note); setTimeout(() => note.remove(), 12000); }
  });
}
