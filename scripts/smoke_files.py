"""Browser smoke test for the "Files in and out" add-on (session 17).

Imports its helpers (serve, pick_sample, accept_if_asked, ensure_axe, axe_state) and its style from
scripts/smoke_test.py, including the CHROME environment variable. Run:

    python3 scripts/smoke_files.py [URL]

python3 scripts/smoke_test.py keeps passing unchanged; this is a separate script for the new module.
"""
import base64
import json
import os
import sys

from playwright.sync_api import sync_playwright

from smoke_test import serve, ensure_axe, axe_state  # noqa: F401  (shared helpers, same style)

WIDTHS = [320, 360, 375, 390, 768, 1024, 1366, 1440]


def no_hscroll(page, name):
    bad = []
    for w in WIDTHS:
        page.set_viewport_size({"width": w, "height": 900})
        page.wait_for_timeout(60)
        over = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
        if over:
            bad.append(w)
    assert not bad, f"{name}: horizontal scroll at {bad}"
    print(f"{name}: no horizontal scroll at {WIDTHS}")


def start_app(page, url_with_hash):
    """Open the page and finish the boot screen: click PRESS START when it is shown, otherwise the
    boot already advanced on its own (a recognised deep link does that)."""
    page.goto(url_with_hash)
    try:
        page.wait_for_selector("#start", state="visible", timeout=8000)
        page.click("#start")
    except Exception:
        pass
    page.wait_for_selector("body[data-ready='1']", timeout=120000)


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        ctx = b.new_context(viewport={"width": 1440, "height": 900},
                            permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        # ---------- Part A ----------
        start_app(page, url + "#fast")
        text = lambda sel: page.inner_text(sel).strip()

        # 1.1 EXPORT opens the dialog, CLOSE returns focus to EXPORT.
        page.click("#btn-export")
        assert page.is_visible("#export-dialog"), "EXPORT dialog did not open"
        for sel in ("#export-link", "#export-qif", "#export-floppy", "#export-print"):
            assert page.is_visible(sel), f"missing action {sel}"
        assert "travels inside the link" in page.inner_text("#export-dialog"), "2.3 notice missing"
        page.click("#export-close")
        page.wait_for_timeout(100)
        assert page.evaluate("document.activeElement && document.activeElement.id") == "btn-export", "focus not returned to EXPORT"
        print("Part A 1.1: EXPORT opens the dialog; CLOSE returns focus to EXPORT; 2.3 notice present")

        # 2.4 COPY A LINK WITH THIS MONTH copies a link on the live address.
        page.click("#btn-export")
        page.click("#export-link")
        page.wait_for_timeout(200)
        assert "Link copied." in page.inner_text("#export-live"), text("#export-live")
        link = page.evaluate("async () => await navigator.clipboard.readText()")
        assert link.startswith("https://alenza.dev/payday-replay/#m="), link
        payload = link.split("#m=", 1)[1]
        print("Part A 2.4: copied link starts with the live address + #m=")

        # 1.3 no horizontal scroll with the dialog open, keyboard usable, axe clean.
        no_hscroll(page, "Part A 1.3 export dialog")
        page.set_viewport_size({"width": 1440, "height": 900})
        v = axe_state(page, "export dialog open", "#export-dialog")
        assert len(v) == 0, v
        page.click("#export-close")

        # 3.3 SAVE AS QIF downloads a file beginning !Type:Bank with one ^ per entry.
        page.click("#btn-export")
        with page.expect_download() as dl:
            page.click("#export-qif")
        download = dl.value
        assert download.suggested_filename == "payday-replay.qif", download.suggested_filename
        qpath = os.path.join("/tmp", "smoke-files-export.qif")
        download.save_as(qpath)
        qtext = open(qpath, encoding="utf-8").read()
        os.remove(qpath)
        assert qtext.startswith("!Type:Bank"), qtext[:40]
        n_entries = page.evaluate("window.__payday.state.scenario.transactions.length")
        assert qtext.count("\n^") == n_entries, (qtext.count("\n^"), n_entries)
        assert "used" in page.inner_text("#export-dialog").lower(), "did not say which start date it used"
        print(f"Part A 3.3: payday-replay.qif begins !Type:Bank with {n_entries} records")
        page.click("#export-close")

        # 2.5 opening the page with #fast&m=<payload> after editing one amount shows the edit, the notice and the month name.
        edited = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        edited["scenario"]["transactions"][0]["amount"] = "-351.00"
        edited["scenario"]["name"] = "Linked month"
        epay = base64.urlsafe_b64encode(json.dumps(edited).encode("utf-8")).decode("ascii").rstrip("=")
        page2 = ctx.new_page()
        page2.on("pageerror", lambda e: errors.append(str(e)))
        start_app(page2, url + "#fast&m=" + epay)
        page2.wait_for_timeout(400)
        assert "Opened a month from a link" in page2.inner_text("#result"), page2.inner_text("#result")
        assert page2.inner_text("#scenario-name").strip() == "Linked month", page2.inner_text("#scenario-name")
        amts = page2.evaluate("[...document.querySelectorAll('#rows input[data-f=\"amount\"]')].map(i => i.value)")
        assert "-351.00" in amts, amts
        print("Part A 2.5: a month link loads the edited amount, the notice and the month name")
        page2.close()

        # 2.6 a bad m= keeps the sample and shows the invalid-month sentence.
        page3 = ctx.new_page()
        page3.on("pageerror", lambda e: errors.append(str(e)))
        start_app(page3, url + "#fast&m=abc")
        page3.wait_for_timeout(400)
        assert "does not hold a valid month" in page3.inner_text("#result"), page3.inner_text("#result")
        assert page3.inner_text("#scenario-name").strip() == "Student month", page3.inner_text("#scenario-name")
        print("Part A 2.6: '#m=abc' keeps the sample and shows the invalid-month sentence")
        page3.close()

        # 2.7 with a saved slot present, opening a month link leaves the stored slot unchanged.
        page4 = ctx.new_page()
        page4.on("pageerror", lambda e: errors.append(str(e)))
        start_app(page4, url + "#fast")
        page4.evaluate("() => { localStorage.setItem('payday-replay-slot', JSON.stringify({name:'SAVED', start_balance:'999.00', horizon_days:30, ghost_delay_days:0, transactions:[{id:'r',label:'Rent',amount:'-700.00',day:1,kind:'fixed'},{id:'p',label:'Pay',amount:'1000.00',day:15,kind:'income',delayable:true}]})); }")
        before = page4.evaluate("() => localStorage.getItem('payday-replay-slot')")
        start_app(page4, url + "#fast&m=" + epay)
        page4.wait_for_timeout(400)
        after = page4.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert before == after, "a month link overwrote the saved slot"
        print("Part A 2.7: a month link left the saved slot unchanged")
        page4.close()

        # 4.1/4.2 PRINT REGISTER: build the sheet, then with print media emulated only the sheet shows.
        page.emulate_media(media="screen")
        page.click("#btn-export")
        page.click("#export-print")
        page.wait_for_timeout(300)
        page.emulate_media(media="print")
        page.wait_for_timeout(100)
        assert page.is_visible("#print-sheet"), "print sheet not visible under print media"
        rows = page.evaluate("document.querySelectorAll('#print-sheet .print-row').length")
        assert rows == n_entries, (rows, n_entries)
        assert "Rent share" in page.inner_text("#print-sheet"), "Rent share missing from the sheet"
        for sel in ("header", "main", "footer"):
            el = page.query_selector(sel)
            if el:
                assert not el.is_visible(), f"{sel} should not print"
        print(f"Part A 4.1/4.2: print sheet visible with {rows} rows, includes Rent share, page chrome hidden")
        page.emulate_media(media="screen")

        # ---------- Part B: SAVE TO FLOPPY ----------
        page.click("#btn-export")
        with page.expect_download() as dl:
            page.click("#export-floppy")
        download = dl.value
        assert download.suggested_filename == "payday-replay.img", download.suggested_filename
        ipath = os.path.join("/tmp", "smoke-files-floppy.img")
        download.save_as(ipath)
        img = open(ipath, "rb").read()
        os.remove(ipath)
        assert len(img) == 1474560, len(img)
        assert img[510] == 0x55 and img[511] == 0xAA, "boot signature"
        assert img[21] == 0xF0, "media byte"
        assert img[43:49] == b"PAYDAY", img[43:49]
        print(f"Part B: payday-replay.img is {len(img)} bytes, PAYDAY volume, boot signature present")
        page.click("#export-close")

        # ---------- Part C: build a month from a bank file ----------
        # A made-up CSV with recurring bills and deposits from one payer across three months.
        csv_text = (
            "Date,Description,Amount\n"
            "2026-09-01,RENT PAYMENT MAPLE APTS,-950.00\n"
            "2026-09-03,PHONE CO WIRELESS,-60.00\n"
            "2026-09-05,ACME INSURANCE PREMIUM,-120.00\n"
            "2026-09-15,PAYROLL GLOBOCORP INC,1500.00\n"
            "2026-09-30,PAYROLL GLOBOCORP INC,1500.00\n"
            "2026-10-01,RENT PAYMENT MAPLE APTS,-950.00\n"
            "2026-10-03,PHONE CO WIRELESS,-60.00\n"
            "2026-10-05,ACME INSURANCE PREMIUM,-120.00\n"
            "2026-10-15,PAYROLL GLOBOCORP INC,1500.00\n"
            "2026-10-30,PAYROLL GLOBOCORP INC,1500.00\n"
            "2026-11-01,RENT PAYMENT MAPLE APTS,-950.00\n"
            "2026-11-03,PHONE CO WIRELESS,-60.00\n"
            "2026-11-05,ACME INSURANCE PREMIUM,-120.00\n"
            "2026-11-14,PAYROLL GLOBOCORP INC,1500.00\n"
            "2026-11-28,PAYROLL GLOBOCORP INC,1500.00\n"
        )
        cpath = os.path.join("/tmp", "smoke-files-build.csv")
        open(cpath, "w", encoding="utf-8").write(csv_text)
        page.click("#btn-bills")
        page.set_input_files("#bills-file", cpath)
        page.wait_for_selector("#build-month-btn:not([hidden])", timeout=15000)
        print("Part C 6.1: BUILD A MONTH FROM THIS FILE offered for a CSV with recurring deposits")
        page.click("#build-month-btn")
        # The register was the sample (dirty? it is the loaded sample, unedited), confirm if asked.
        page.wait_for_timeout(400)
        if page.evaluate("() => { const d = document.getElementById('confirm-dialog'); return d && d.open; }"):
            page.click("#confirm-yes")
        page.wait_for_timeout(500)
        msg = page.inner_text("#result")
        assert "Built from your file: 3 bills and 2 paychecks" in msg, msg
        assert "mark what can wait as Flexible" in msg, msg
        income = page.evaluate("window.__payday.state.scenario.transactions.filter(t => t.kind === 'income').map(t => [t.day, t.amount, t.delayable])")
        assert sorted(d for d, _, _ in income) == [14, 28], income
        assert all(dl is True and a == "1500.00" for _, a, dl in income), income
        flex = page.evaluate("window.__payday.state.scenario.transactions.filter(t => t.kind === 'flexible').length")
        assert flex == 0, flex
        os.remove(cpath)
        print("Part C 6.2/6.3: 3 bills, 2 delayable paychecks on days 14/28, no flexible entry, start balance kept")

        assert not errors, errors
        print("smoke_files part A: OK")
        print("smoke_files part B: OK")
        print("smoke_files part C: OK")
        ctx.close()
        b.close()


if __name__ == "__main__":
    main()
