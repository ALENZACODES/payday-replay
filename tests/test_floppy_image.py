"""Checks fat12Image in docs/exports.js by running it in Node and reading the bytes back with an
independent FAT12 reader written here (part B of the "Files in and out" spec).

Node writes the image as base64 to stdout; the reader parses the BIOS parameter block, walks the
root directory and follows the FAT chains, so the test never shares code with the writer. No money
is involved here; these are raw bytes.
"""
import base64
import json
import pathlib
import shutil
import struct
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
MTOOLS = shutil.which("mdir")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

EXPORTS = (ROOT / "docs" / "exports.js").as_uri()


def make_image(files):
    """files: list of {name, data_b64}. Returns the image bytes, or raises with the JS error text."""
    spec = json.dumps(files)
    body = (
        f"import * as X from {json.dumps(EXPORTS)};\n"
        "import { createRequire } from 'module';\n"
        "const require = createRequire(import.meta.url);\n"
        "const fs = require('fs');\n"
        "const spec = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
        "const files = spec.map(f => ({ name: f.name, data: Buffer.from(f.data_b64, 'base64') }));\n"
        "try {\n"
        "  const img = X.fat12Image(files);\n"
        "  process.stdout.write('OK' + Buffer.from(img).toString('base64'));\n"
        "} catch (e) {\n"
        "  process.stdout.write('ERR' + (e && e.message ? e.message : String(e)));\n"
        "}\n"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", body], input=spec,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    res = out.stdout
    if res.startswith("ERR"):
        raise ValueError(res[3:])
    assert res.startswith("OK"), res[:40]
    return base64.b64decode(res[2:])


# ---------- independent FAT12 reader ----------
SECTOR = 512


class Fat12:
    def __init__(self, img):
        assert len(img) == 1474560, len(img)
        self.img = img
        self.bytes_per_sector = struct.unpack_from("<H", img, 11)[0]
        self.sectors_per_cluster = img[13]
        self.reserved = struct.unpack_from("<H", img, 14)[0]
        self.num_fats = img[16]
        self.root_entries = struct.unpack_from("<H", img, 17)[0]
        self.total_sectors = struct.unpack_from("<H", img, 19)[0]
        self.media = img[21]
        self.sectors_per_fat = struct.unpack_from("<H", img, 22)[0]
        self.sectors_per_track = struct.unpack_from("<H", img, 24)[0]
        self.heads = struct.unpack_from("<H", img, 26)[0]
        self.boot_sig = img[510], img[511]
        # Layout
        self.fat_start = self.reserved
        self.root_start = self.fat_start + self.num_fats * self.sectors_per_fat
        self.root_sectors = (self.root_entries * 32 + self.bytes_per_sector - 1) // self.bytes_per_sector
        self.data_start = self.root_start + self.root_sectors

    def fat_copy(self, which):
        off = (self.fat_start + which * self.sectors_per_fat) * self.bytes_per_sector
        return self.img[off:off + self.sectors_per_fat * self.bytes_per_sector]

    def fat_entry(self, fat, n):
        # 12-bit entry n, two per three bytes.
        i = (n * 3) // 2
        if n % 2 == 0:
            return fat[i] | ((fat[i + 1] & 0x0F) << 8)
        return (fat[i] >> 4) | (fat[i + 1] << 4)

    def root_dir(self):
        entries = []
        off = self.root_start * self.bytes_per_sector
        for e in range(self.root_entries):
            ent = self.img[off + e * 32: off + e * 32 + 32]
            if ent[0] == 0x00:
                break
            if ent[0] == 0xE5:
                continue
            entries.append(ent)
        return entries

    def read_file(self, start_cluster, size):
        fat = self.fat_copy(0)
        out = bytearray()
        cl = start_cluster
        guard = 0
        while cl < 0xFF8 and cl >= 2:
            off = (self.data_start + (cl - 2) * self.sectors_per_cluster) * self.bytes_per_sector
            out += self.img[off:off + self.sectors_per_cluster * self.bytes_per_sector]
            cl = self.fat_entry(fat, cl)
            guard += 1
            assert guard < 4000, "cluster chain loop"
        return bytes(out[:size])


def dirname(ent):
    name = ent[0:8].decode("ascii", "replace").rstrip(" ")
    extn = ent[8:11].decode("ascii", "replace").rstrip(" ")
    return (name + "." + extn) if extn else name


def test_bios_parameter_block_numbers():
    img = make_image([{"name": "A.TXT", "data_b64": base64.b64encode(b"hi").decode()}])
    fs = Fat12(img)
    assert len(img) == 1474560
    assert fs.bytes_per_sector == 512
    assert fs.sectors_per_cluster == 1
    assert fs.reserved == 1
    assert fs.num_fats == 2
    assert fs.sectors_per_fat == 9
    assert fs.root_entries == 224
    assert fs.total_sectors == 2880
    assert fs.media == 0xF0
    assert fs.sectors_per_track == 18
    assert fs.heads == 2
    assert fs.boot_sig == (0x55, 0xAA)
    # Volume label entry (attribute 0x08) named PAYDAY.
    root = fs.root_dir()
    vol = [e for e in root if e[11] == 0x08]
    assert vol, "no volume label entry"
    label = vol[0][0:11].decode("ascii").rstrip(" ")
    assert label == "PAYDAY", label
    # Both FAT copies identical, entries 0 and 1 the standard marks.
    assert fs.fat_copy(0) == fs.fat_copy(1)
    assert fs.fat_entry(fs.fat_copy(0), 0) == 0xFF0
    assert fs.fat_entry(fs.fat_copy(0), 1) == 0xFFF


def _recover(files):
    """Build the image, return {name: bytes} recovered by the independent reader."""
    img = make_image([{"name": n, "data_b64": base64.b64encode(d).decode()} for n, d in files])
    fs = Fat12(img)
    assert fs.fat_copy(0) == fs.fat_copy(1), "FAT copies differ"
    got = {}
    for ent in fs.root_dir():
        if ent[11] == 0x08:   # volume label, not a file
            continue
        start = struct.unpack_from("<H", ent, 26)[0]
        size = struct.unpack_from("<I", ent, 28)[0]
        got[dirname(ent)] = fs.read_file(start, size)
    return img, got


def test_one_empty_file():
    img, got = _recover([("EMPTY.TXT", b"")])
    assert got["EMPTY.TXT"] == b""


def test_three_small_files():
    files = [("ONE.TXT", b"one"), ("TWO.TXT", b"two two"), ("THREE.TXT", b"three" * 100)]
    img, got = _recover(files)
    for n, d in files:
        assert got[n] == d, n


def test_one_million_byte_file():
    data = bytes((i * 37 + 11) % 256 for i in range(1000000))
    img, got = _recover([("BIG.BIN", data)])
    assert got["BIG.BIN"] == data


def test_files_exactly_filling_the_data_area():
    # 2,847 data clusters of 512 bytes each: fill them exactly with two files whose sizes are
    # whole clusters, so no cluster is wasted on rounding.
    clusters_a = 1400
    clusters_b = 2847 - clusters_a
    da = bytes((i * 3) % 256 for i in range(clusters_a * 512))
    db = bytes((i * 7 + 1) % 256 for i in range(clusters_b * 512))
    img, got = _recover([("FILLA.BIN", da), ("FILLB.BIN", db)])
    assert got["FILLA.BIN"] == da
    assert got["FILLB.BIN"] == db


def test_one_byte_too_many_errors():
    # One byte past a full disk needs one more cluster than exists.
    total = 2847 * 512
    with pytest.raises(ValueError) as ei:
        _recover([("TOO.BIN", bytes(total + 1))])
    assert "fit" in str(ei.value).lower() or "too" in str(ei.value).lower(), str(ei.value)


def test_a_bad_8_3_name_errors():
    with pytest.raises(ValueError) as ei:
        make_image([{"name": "not a valid name.txt", "data_b64": base64.b64encode(b"x").decode()}])
    assert "name" in str(ei.value).lower(), str(ei.value)


def test_duplicate_name_errors():
    with pytest.raises(ValueError) as ei:
        make_image([
            {"name": "DUP.TXT", "data_b64": base64.b64encode(b"a").decode()},
            {"name": "DUP.TXT", "data_b64": base64.b64encode(b"b").decode()},
        ])
    assert "dup" in str(ei.value).lower() or "collide" in str(ei.value).lower() or "name" in str(ei.value).lower(), str(ei.value)


def test_deterministic_bytes():
    f = [{"name": "A.TXT", "data_b64": base64.b64encode(b"same").decode()}]
    assert make_image(f) == make_image(f)


@pytest.mark.skipif(MTOOLS is None, reason="mtools (mdir) not installed")
def test_mdir_lists_the_names(tmp_path):
    img, _ = _recover([("PAYDAY.QIF", b"!Type:Bank\n"), ("README.TXT", b"hi")])
    p = tmp_path / "disk.img"
    p.write_bytes(img)
    out = subprocess.run([MTOOLS, "-i", str(p), "::"], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert "PAYDAY" in out.stdout and "QIF" in out.stdout and "README" in out.stdout, out.stdout
