// Pure export helpers for the "Files in and out" add-on (session 17). No DOM, no money math:
// every amount is kept as the exact text the save file stores and parsed to cents only by the
// Python boundary (docs/py/model.py, decimal.Decimal). These functions run in Node from pytest
// and in the browser from docs/files.js. Part A: encodeMonth, decodeMonth, scenarioToQif.
// Part B adds fat12Image at the bottom.

// The one live address a month-carrying link uses. The month rides in the fragment after #m=,
// which browsers never send to any server.
export const SHARE_LINK_BASE = "https://alenza.dev/payday-replay/#m=";

const SAVE_FORMAT = "payday-replay-save";
const SAVE_VERSION = 1;

// --- base64url without padding, over UTF-8 ---
function bytesToBase64(bytes) {
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}
function base64ToBytes(b64) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function toBase64url(b64) {
  return b64.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function fromBase64url(s) {
  // Strict base64url alphabet only (no padding on input); reject anything else.
  if (typeof s !== "string" || s.length === 0) return null;
  if (!/^[A-Za-z0-9_-]+$/.test(s)) return null;
  let b64 = s.replace(/-/g, "+").replace(/_/g, "/");
  const pad = b64.length % 4;
  if (pad === 1) return null;                 // never a valid base64 length
  if (pad) b64 += "=".repeat(4 - pad);
  try {
    return base64ToBytes(b64);
  } catch {
    return null;
  }
}

// A valid month in the exact save shape SAVE writes: format, version and scenario only.
// encodeMonth(scenario) -> base64url(UTF-8 JSON of the envelope), no padding.
export function encodeMonth(scenario) {
  const envelope = { format: SAVE_FORMAT, version: SAVE_VERSION, scenario };
  const json = JSON.stringify(envelope);
  const bytes = new TextEncoder().encode(json);
  return toBase64url(bytesToBase64(bytes));
}

// decodeMonth(text) reverses encodeMonth. Returns the parsed object, or null for anything that is
// not base64url JSON. Never throws, so a hostile fragment cannot crash the page (F-2).
export function decodeMonth(text) {
  const bytes = fromBase64url(text);
  if (bytes === null) return null;
  let json;
  try {
    json = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return null;
  }
  let obj;
  try {
    obj = JSON.parse(json);
  } catch {
    return null;
  }
  // JSON that is not an object (a bare array, number, string) is not a month.
  if (obj === null || typeof obj !== "object" || Array.isArray(obj)) return null;
  return obj;
}

// --- QIF export ---
// A local calendar date for a 1-based day counted from an ISO start, never through UTC, exactly as
// dayLabel in rules.js builds it: split the ISO into numbers and add day-1 days with a local Date.
function dayToDate(startIso, day) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(startIso));
  if (!m) return null;
  const y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
  const dt = new Date(y, mo - 1, d + (day - 1));   // local time; Date normalises months and leap days
  return dt;
}
function qifDate(dt) {
  // Quicken D line: month/day/four-digit-year, each part as plain decimal (no leading zeros needed).
  return `${dt.getMonth() + 1}/${dt.getDate()}/${dt.getFullYear()}`;
}
function cleanLabel(label) {
  // A QIF P field is one line; a line break or a ^ would break the record, so both become a space.
  return String(label == null ? "" : label).replace(/[\r\n^]+/g, " ").replace(/\s+/g, " ").trim();
}

// scenarioToQif(scenario, startIso): !Type:Bank text, one record per entry in register order.
// D date, T amount exactly as stored, P cleaned label, then a ^ line. Pure, no money math.
export function scenarioToQif(scenario, startIso) {
  const txs = (scenario && Array.isArray(scenario.transactions)) ? scenario.transactions : [];
  const lines = ["!Type:Bank"];
  for (const t of txs) {
    const dt = dayToDate(startIso, Number(t.day));
    lines.push("D" + (dt ? qifDate(dt) : ""));
    lines.push("T" + String(t.amount));
    lines.push("P" + cleanLabel(t.label));
    lines.push("^");
  }
  return lines.join("\n") + "\n";
}

// --- FAT12 floppy image (part B) ---
// fat12Image(files) returns a Uint8Array of exactly 1,474,560 bytes holding a 1.44 MB FAT12 volume
// with the files laid out one after another from cluster 2. Pure and deterministic: the same input
// always gives the same bytes (fixed directory date and time). Throws with a message that says why
// if the files do not fit, a name is not a valid 8.3 name, or two names collide.
const FLOPPY_BYTES = 1474560;
const BYTES_PER_SECTOR = 512;
const SECTORS_PER_CLUSTER = 1;
const RESERVED = 1;
const NUM_FATS = 2;
const SECTORS_PER_FAT = 9;
const ROOT_ENTRIES = 224;
const TOTAL_SECTORS = 2880;
const MEDIA = 0xF0;
const SECTORS_PER_TRACK = 18;
const HEADS = 2;
const VOLUME_LABEL = "PAYDAY";
// Fixed directory date and time: 1986-01-01 00:00:00.
const DIR_DATE = ((1986 - 1980) << 9) | (1 << 5) | 1;   // year-1980, month, day
const DIR_TIME = 0;

function validName83(name) {
  // An upper-case 8.3 name: 1..8 chars base, optional .ext of 1..3 chars, from a safe set.
  const m = /^([A-Z0-9_$~!#%&@^(){}'`\-]{1,8})(?:\.([A-Z0-9_$~!#%&@^(){}'`\-]{1,3}))?$/.exec(name);
  if (!m) return null;
  return { base: m[1], ext: m[2] || "" };
}

function writeStr(buf, off, str, len, pad) {
  for (let i = 0; i < len; i++) buf[off + i] = i < str.length ? str.charCodeAt(i) : pad;
}

export function fat12Image(files) {
  const list = Array.isArray(files) ? files : [];
  const rootStart = RESERVED + NUM_FATS * SECTORS_PER_FAT;      // sector 19
  const rootSectors = Math.ceil((ROOT_ENTRIES * 32) / BYTES_PER_SECTOR);   // 14
  const dataStart = rootStart + rootSectors;                   // sector 33
  const dataSectors = TOTAL_SECTORS - dataStart;               // 2847
  const totalDataClusters = Math.floor(dataSectors / SECTORS_PER_CLUSTER);

  // Validate names and check for collisions.
  const seen = new Set();
  const parsed = [];
  for (const f of list) {
    const name = String(f.name || "");
    const p = validName83(name);
    if (!p) throw new Error(`"${name}" is not a valid 8.3 name.`);
    const key = (p.base + "." + p.ext);
    if (seen.has(key)) throw new Error(`Two files are named "${key}"; names must be unique.`);
    seen.add(key);
    const data = f.data instanceof Uint8Array ? f.data : new Uint8Array(f.data || []);
    parsed.push({ base: p.base, ext: p.ext, data });
  }
  if (parsed.length + 1 > ROOT_ENTRIES) {
    throw new Error(`Too many files: ${parsed.length} do not fit in ${ROOT_ENTRIES - 1} root entries.`);
  }

  // Assign cluster chains, laid out one file after another from cluster 2.
  let usedClusters = 0;
  for (const f of parsed) {
    f.clusters = Math.ceil(f.data.length / (SECTORS_PER_CLUSTER * BYTES_PER_SECTOR));
    usedClusters += f.clusters;
  }
  if (usedClusters > totalDataClusters) {
    throw new Error(`The files do not fit on the disk: need ${usedClusters} clusters, only ${totalDataClusters} free.`);
  }

  const img = new Uint8Array(FLOPPY_BYTES);

  // --- boot sector / BIOS parameter block ---
  img[0] = 0xEB; img[1] = 0x3C; img[2] = 0x90;                 // jump
  writeStr(img, 3, "MSDOS5.0", 8, 0x20);                       // OEM name
  img[11] = BYTES_PER_SECTOR & 0xFF; img[12] = BYTES_PER_SECTOR >> 8;
  img[13] = SECTORS_PER_CLUSTER;
  img[14] = RESERVED & 0xFF; img[15] = RESERVED >> 8;
  img[16] = NUM_FATS;
  img[17] = ROOT_ENTRIES & 0xFF; img[18] = ROOT_ENTRIES >> 8;
  img[19] = TOTAL_SECTORS & 0xFF; img[20] = TOTAL_SECTORS >> 8;
  img[21] = MEDIA;
  img[22] = SECTORS_PER_FAT & 0xFF; img[23] = SECTORS_PER_FAT >> 8;
  img[24] = SECTORS_PER_TRACK & 0xFF; img[25] = SECTORS_PER_TRACK >> 8;
  img[26] = HEADS & 0xFF; img[27] = HEADS >> 8;
  // hidden sectors (28..31) and large total sectors (32..35) stay zero.
  img[36] = 0x00;                                              // drive number
  img[38] = 0x29;                                              // extended boot signature
  img[39] = 0x34; img[40] = 0x12; img[41] = 0x00; img[42] = 0x00;   // fixed volume serial
  writeStr(img, 43, VOLUME_LABEL, 11, 0x20);                   // volume label
  writeStr(img, 54, "FAT12", 8, 0x20);                         // file system type
  img[510] = 0x55; img[511] = 0xAA;                            // boot sector signature

  // --- build one FAT, then copy it ---
  const fat = new Uint8Array(SECTORS_PER_FAT * BYTES_PER_SECTOR);
  const setEntry = (n, val) => {
    const i = Math.floor((n * 3) / 2);
    if (n % 2 === 0) {
      fat[i] = val & 0xFF;
      fat[i + 1] = (fat[i + 1] & 0xF0) | ((val >> 8) & 0x0F);
    } else {
      fat[i] = (fat[i] & 0x0F) | ((val << 4) & 0xF0);
      fat[i + 1] = (val >> 4) & 0xFF;
    }
  };
  setEntry(0, 0xFF0);   // media byte in the low entry
  setEntry(1, 0xFFF);   // reserved

  // Lay out files and fill the FAT chains.
  let cluster = 2;
  const EOC = 0xFFF;
  for (const f of parsed) {
    f.start = f.clusters > 0 ? cluster : 0;
    // Write file data into the data area.
    let dataOff = (dataStart + (cluster - 2) * SECTORS_PER_CLUSTER) * BYTES_PER_SECTOR;
    img.set(f.data, dataOff);
    for (let c = 0; c < f.clusters; c++) {
      const cur = cluster + c;
      const next = (c === f.clusters - 1) ? EOC : cur + 1;
      setEntry(cur, next);
    }
    cluster += f.clusters;
  }

  // Both FAT copies identical.
  for (let k = 0; k < NUM_FATS; k++) {
    img.set(fat, (RESERVED + k * SECTORS_PER_FAT) * BYTES_PER_SECTOR);
  }

  // --- root directory ---
  let dirOff = rootStart * BYTES_PER_SECTOR;
  // Volume label entry first (attribute 0x08).
  writeStr(img, dirOff, VOLUME_LABEL, 8, 0x20);
  writeStr(img, dirOff + 8, "", 3, 0x20);
  img[dirOff + 11] = 0x08;
  img[dirOff + 22] = DIR_TIME & 0xFF; img[dirOff + 23] = (DIR_TIME >> 8) & 0xFF;
  img[dirOff + 24] = DIR_DATE & 0xFF; img[dirOff + 25] = (DIR_DATE >> 8) & 0xFF;
  dirOff += 32;
  for (const f of parsed) {
    writeStr(img, dirOff, f.base, 8, 0x20);
    writeStr(img, dirOff + 8, f.ext, 3, 0x20);
    img[dirOff + 11] = 0x20;   // archive attribute
    img[dirOff + 22] = DIR_TIME & 0xFF; img[dirOff + 23] = (DIR_TIME >> 8) & 0xFF;
    img[dirOff + 24] = DIR_DATE & 0xFF; img[dirOff + 25] = (DIR_DATE >> 8) & 0xFF;
    img[dirOff + 26] = f.start & 0xFF; img[dirOff + 27] = (f.start >> 8) & 0xFF;   // first cluster
    const sz = f.data.length;
    img[dirOff + 28] = sz & 0xFF; img[dirOff + 29] = (sz >> 8) & 0xFF;
    img[dirOff + 30] = (sz >> 16) & 0xFF; img[dirOff + 31] = (sz >> 24) & 0xFF;
    dirOff += 32;
  }

  return img;
}
