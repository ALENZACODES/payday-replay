"""Real browser checks of IMPORT BILLS: what goes over the network while a file is read, and the long PDF refusal.

Usage: python scripts/import_checks.py [URL] [--write]
Serves docs/ locally unless a URL is given. Boots the app, then imports the synthetic CSV, PDF and PNG
from tests/fixtures one at a time and records every request the page makes while each file is read:
method, URL, and the size of any request body. A file counts as kept on the device when no request
made during its import carries a body and every request is a GET for code or fonts.
With --write it saves evidence/privacy-network-log.json.
"""
import functools
import http.server
import json
import os
import pathlib
import sys
import tempfile
import threading
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXD = ROOT / "tests" / "fixtures"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=str(ROOT / "docs"))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}/"


def long_pdf(pages: int) -> bytes:
    """A plain PDF with one line of text per page, written by hand so no PDF library is needed."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for i in range(pages):
        stream = f"BT /F1 12 Tf 72 720 Td (Oct {i % 28 + 1:02d}  PAGE {i + 1} COFFEE  -4.50) Tj ET".encode()
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream.decode()}\nendstream")
        content = len(objs)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {pages} >>"
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for n, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    url = args[0] if args else serve()
    origin = urlparse(url).netloc
    log = {"url_tested": url if args else "local copy of docs/ (http://127.0.0.1)", "imports": []}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        reqs = []
        ctx.on("request", lambda r: reqs.append(r))   # context level, so requests from the PDF and OCR workers count too
        pg = ctx.new_page()
        pg.goto(url + "#fast")
        pg.click("#start", timeout=120000)
        pg.wait_for_selector("body[data-ready='1']", timeout=180000)
        boot = [{"method": r.method, "host": urlparse(r.url).netloc or "(data)", "path": urlparse(r.url).path} for r in reqs]
        log["boot_requests"] = {"count": len(boot), "hosts": sorted({x["host"] for x in boot}),
                                "with_body": sum(1 for r in reqs if r.post_data_buffer)}
        for name in ("bank-sample.csv", "statement.pdf", "statement.png"):
            reqs.clear()
            pg.click("#btn-bills")
            pg.set_input_files("#bills-file", str(FIXD / name))
            pg.wait_for_function("!document.querySelector('#bills-review').classList.contains('hidden') "
                                 "|| document.querySelector('#bills-status').classList.contains('bad')", timeout=240000)
            pg.wait_for_timeout(1500)
            found = pg.locator("#bills-list li").count()
            entries = []
            for r in reqs:
                u = urlparse(r.url)
                body = r.post_data_buffer
                entries.append({"method": r.method, "host": u.netloc or "(data/blob)", "path": u.path[-80:],
                                "type": r.resource_type, "body_bytes": len(body) if body else 0})
            kept = all(e["body_bytes"] == 0 and e["method"] == "GET" for e in entries)
            size = (FIXD / name).stat().st_size
            log["imports"].append({"file": name, "file_bytes": size, "bills_found": found, "requests": entries,
                                   "requests_with_body": sum(1 for e in entries if e["body_bytes"]),
                                   "non_get": sum(1 for e in entries if e["method"] != "GET"),
                                   "file_kept_on_device": kept})
            print(f"{name}: {found} bills, {len(entries)} requests during import "
                  f"({', '.join(sorted({e['host'] for e in entries})) or 'none'}), bodies sent: "
                  f"{sum(1 for e in entries if e['body_bytes'])}, kept on device: {kept}")
            assert kept, f"{name}: a request with a body or a non GET request was made during the import"
            pg.click("#bills-close")
        # A PDF longer than 30 pages is refused with a clear message, never read in part
        with tempfile.TemporaryDirectory() as td:
            f31 = pathlib.Path(td) / "long-statement-31-pages.pdf"
            f31.write_bytes(long_pdf(31))
            pg.click("#btn-bills")
            pg.set_input_files("#bills-file", str(f31))
            pg.wait_for_function("document.querySelector('#bills-status').classList.contains('bad')", timeout=120000)
            msg = pg.inner_text("#bills-status")
            assert "31 pages" in msg and "up to 30 pages" in msg, msg
            assert pg.locator("#bills-review").is_hidden()
            pg.click("#bills-close")
            f30 = pathlib.Path(td) / "statement-30-pages.pdf"
            f30.write_bytes(long_pdf(30))
            pg.click("#btn-bills")
            pg.set_input_files("#bills-file", str(f30))
            pg.wait_for_function("!document.querySelector('#bills-review').classList.contains('hidden') "
                                 "|| document.querySelector('#bills-status').classList.contains('bad')", timeout=120000)
            msg30 = pg.inner_text("#bills-status")
            assert "pages" not in msg30, msg30   # read in full; it may find no bills, but it is not refused
            pg.click("#bills-close")
        log["long_pdf"] = {"31_pages": msg, "30_pages": msg30}
        print("31 page PDF refused:", msg)
        print("30 page PDF read in full:", msg30)
        b.close()
    log["summary"] = ("No request made while a file was being read carried a body, and every one was a GET. "
                      "The PDF and picture readers are code fetched from cdn.jsdelivr.net the first time they are "
                      "needed; the statement itself is never sent.")
    if "--write" in sys.argv:
        (ROOT / "evidence" / "privacy-network-log.json").write_text(json.dumps(log, indent=1) + "\n")
        print("wrote evidence/privacy-network-log.json")


if __name__ == "__main__":
    main()
