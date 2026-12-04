"""Every button label must use only characters the bundled Press Start 2P font can draw.

Requirement 6.55 (Session 20, Part A). A button label with a character the font's
cmap does not map renders a browser fallback box or a stray dot in front of the text
(what the Build 17 screenshots showed for EXTRA LIFE and HAUNT ALL). This test reads
the font's character map with the Python standard library only (a tiny TrueType cmap
format-4 parser below, no third-party font library), collects every character used in
a button label across docs/index.html and docs/*.js, and fails on any code point the
font does not cover.
"""
import html
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "docs" / "fonts" / "PressStart2P-Regular.ttf"
DOCS = ROOT / "docs"


# ---------------------------------------------------------------------------
# A minimal TrueType cmap reader: returns the set of Unicode code points the
# font maps. Reads the sfnt table directory, finds 'cmap', and parses a
# Unicode BMP subtable (platform 3 encoding 1, or platform 0), format 4.
# ---------------------------------------------------------------------------
def font_code_points(path: Path) -> set[int]:
    data = path.read_bytes()
    num_tables = struct.unpack_from(">H", data, 4)[0]
    cmap_off = None
    for i in range(num_tables):
        tag, _checksum, offset, _length = struct.unpack_from(">4sIII", data, 12 + 16 * i)
        if tag == b"cmap":
            cmap_off = offset
            break
    assert cmap_off is not None, "font has no cmap table"

    n_sub = struct.unpack_from(">H", data, cmap_off + 2)[0]
    best = None  # (platform, encoding, subtable_offset)
    for i in range(n_sub):
        plat, enc, sub_off = struct.unpack_from(">HHI", data, cmap_off + 4 + 8 * i)
        abs_off = cmap_off + sub_off
        fmt = struct.unpack_from(">H", data, abs_off)[0]
        if fmt != 4:
            continue
        # Prefer the Windows Unicode BMP subtable (3,1), then Unicode (0,*).
        score = {(3, 1): 3, (0, 3): 2, (0, 4): 2}.get((plat, enc), 1 if plat == 0 else 0)
        if best is None or score > best[0]:
            best = (score, abs_off)
    assert best is not None, "font has no format-4 Unicode cmap subtable"

    off = best[1]
    seg_x2 = struct.unpack_from(">H", data, off + 6)[0]
    seg_count = seg_x2 // 2
    end_off = off + 14
    start_off = end_off + seg_x2 + 2  # +2 for reservedPad
    delta_off = start_off + seg_x2
    range_off = delta_off + seg_x2

    end_codes = struct.unpack_from(f">{seg_count}H", data, end_off)
    start_codes = struct.unpack_from(f">{seg_count}H", data, start_off)
    deltas = struct.unpack_from(f">{seg_count}h", data, delta_off)
    range_offsets = struct.unpack_from(f">{seg_count}H", data, range_off)

    points: set[int] = set()
    for seg in range(seg_count):
        start, end = start_codes[seg], end_codes[seg]
        if start == 0xFFFF:
            continue
        for cp in range(start, end + 1):
            ro = range_offsets[seg]
            if ro == 0:
                gid = (cp + deltas[seg]) & 0xFFFF
            else:
                # glyphIdArray index, per the TrueType spec.
                idx = range_off + seg * 2 + ro + (cp - start) * 2
                gid = struct.unpack_from(">H", data, idx)[0]
                if gid != 0:
                    gid = (gid + deltas[seg]) & 0xFFFF
            if gid != 0:
                points.add(cp)
    return points


# ---------------------------------------------------------------------------
# Collect every character used in a button label.
#   - docs/index.html: text inside <button ...>...</button>.
#   - docs/*.js: button labels built in template literals, matched as
#     `<button ...>LABEL</button>` (covers EXTRA LIFE and HAUNT ALL).
# Entities are decoded to their code points; tags and ${...} holes are dropped.
# ---------------------------------------------------------------------------
_BUTTON = re.compile(r"<button\b[^>]*>(.*?)</button>", re.IGNORECASE | re.DOTALL)
_TAG = re.compile(r"<[^>]*>")
_HOLE = re.compile(r"\$\{[^}]*\}")


def _label_text(raw: str) -> str:
    raw = _HOLE.sub("", raw)          # drop ${...} interpolation holes
    raw = _TAG.sub("", raw)           # drop any nested tags (e.g. <img>, <b>)
    return html.unescape(raw)         # &#9760; -> the actual character


def button_labels() -> list[tuple[str, str]]:
    """Return (source_name, decoded_label) for every button label found."""
    out: list[tuple[str, str]] = []
    for path in [DOCS / "index.html", *sorted(DOCS.glob("*.js"))]:
        text = path.read_text(encoding="utf-8")
        for m in _BUTTON.finditer(text):
            label = _label_text(m.group(1)).strip()
            if label:
                out.append((path.name, label))
    return out


def test_font_cmap_parser_matches_known_coverage():
    """Sanity-check the standard-library cmap reader against known code points."""
    cps = font_code_points(FONT)
    assert ord("A") in cps and ord("0") in cps and ord(" ") in cps
    assert 0x25B6 in cps, "the REPLAY triangle (U+25B6) should be covered"
    assert 0x271F not in cps, "U+271F (old EXTRA LIFE glyph) is not in the font"
    assert 0x2620 not in cps, "U+2620 (old HAUNT ALL glyph) is not in the font"


def test_we_actually_find_button_labels():
    labels = button_labels()
    joined = {lbl for _, lbl in labels}
    assert any("REPLAY" in lbl for lbl in joined), labels
    assert any("EXTRA LIFE" in lbl for lbl in joined), labels
    assert any("HAUNT ALL" in lbl for lbl in joined), labels


def test_every_button_label_char_is_in_press_start_2p():
    cps = font_code_points(FONT)
    offenders = []
    for src, label in button_labels():
        for ch in label:
            if ch in ("\n", "\t", "\r"):
                continue
            if ord(ch) not in cps:
                offenders.append((src, label, hex(ord(ch)), ch))
    assert not offenders, (
        "button labels use characters Press Start 2P cannot draw "
        "(they render as a fallback box/dot): " + repr(offenders)
    )
