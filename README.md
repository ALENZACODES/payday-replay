# Payday Replay

[![CI](https://github.com/ALENZACODES/payday-replay/actions/workflows/ci.yml/badge.svg)](https://github.com/ALENZACODES/payday-replay/actions/workflows/ci.yml)

**Life has no reset button. Your budget can.**

Payday Replay brings back the electronic check register from the 1980s and gives it a new job. The old register told you where your money went. This one lets you play through the next 30 days before they happen, see the exact day you run short, test what happens if your paycheck is late, and get the smallest change that fixes it.

**Play it:** https://alenza.dev/payday-replay/?v=19&sample=demo&delay=2 · **Demo video:** [https://youtu.be/8Mp_RxXG4GQ](https://youtu.be/8Mp_RxXG4GQ) · **For judges:** [JUDGES.md](JUDGES.md) or [the judges page](https://alenza.dev/payday-replay/judges.html?v=19)

MIT licensed. No account, bank connection or backend financial processing. The Python financial engine runs locally in your browser, and statement contents are not uploaded for processing. External runtime libraries may be downloaded when needed.

Kiroween 2026 entry, Resurrection category. The thing brought back is the floppy disk era electronic check register for the 1980s home computer, which only recorded the past. The pixel art is the costume. The new part is the job: playing the next 30 days forward, so you see the day you run short while you can still do something about it.

## Judge it in 60 seconds

1. Open the [preloaded demo](https://alenza.dev/payday-replay/?v=19&sample=demo&delay=2). The app loads the demo month with the paycheck two days late, with no PRESS START click (or press SAMPLE, then pick THE DEMO MONTH). ON-TIME LOW is -$85.00, GHOST LOW is -$130.00, and the ending balance is $470.00. SHORTFALL AHEAD.
2. Press REPLAY. It says REPLAY CLEAR, the low becomes $65.00, the headphones move from day 3 to day 11 and the equipment from day 5 to day 12, and the month still ends at $470.00.
3. Press REWIND, then +3 and REPLAY. With a three day delay no allowed schedule is safe, so it says NO SAFE REPLAY and shows the closest option, a low of -$30.00.
4. Open DAILY BALANCE TABLE under the chart for every day's low as text, or untick CAN BE LATE on the paycheck to keep it on time in Ghost Mode.
5. Read [KIRO.md](KIRO.md) for how Kiro built and checked it.

![Payday Replay after a replay: the worst balance goes from -$130 to $65](media/screens/3-replay.png)

## The problem

You can have enough money for the month and still be short before payday. A student with $540, a $600 paycheck on day 8 and a normal week of bills ends the month with $470. That looks fine. But on day 7 the balance hits -$85, and if the paycheck lands two days late it hits -$130.

Most budgeting tools look at how much you spend. Payday Replay looks at when money arrives and when it leaves.

## What it does

1. **Check register.** Enter a starting balance and your entries: paychecks, fixed bills and flexible purchases. A flexible purchase gets one other day you would accept instead.
2. **Timeline.** A stepped pixel chart shows your balance every day. Bills post before deposits on the same day, so the chart never hides a morning shortfall.
3. **Ghost Mode.** Select a delay of 1 to 5 days to stress-test paychecks marked CAN BE LATE. Paychecks not marked as delayable remain on their scheduled dates. HAUNT ALL additionally evaluates combinations of independent paycheck delays.
4. **Replay.** Python checks every schedule you allowed (2 to the power of the number of flexible purchases, up to 1,024) against both timelines. It returns the fewest changes that keep every timeline at or above zero. Ties go to the higher worst balance, then the fewest days moved. If nothing works, it says so and shows the closest option: the highest low, then the fewest days below zero.
5. **Cushion and plan.** Pick a safety cushion of $0, $25, $50 or $100, or type any whole amount up to $1,000. After REPLAY, SAVE PLAN downloads the moves, the four lows and the verdict as a plain text file.
6. **Save files.** Download your month as a JSON save file and load it later, like a game save. You can also keep a save slot in your browser if you switch it on. A shared link never replaces your saved month unless you say so.
7. **The answer first.** A one-line headline over the chart says the lowest point and the day it lands, and a transport bar plays the month day by day, like rewinding a tape.
8. **EXTRA LIFE.** When no schedule you allowed works, EXTRA LIFE looks for the smallest extra change, one fixed bill paid up to 14 days later (in the sample at three days late, groceries from day 9 to day 12), and TRY IT runs the month again with it. Nothing changes until you press it.
9. **HAUNT ALL.** With more than one paycheck, HAUNT ALL tries every way they could each run 0 to 5 days late (36 combinations for two paychecks, 1,296 for four) and counts exactly how many of them stay safe, as entered and with Replay's moves.
10. **Files in and out.** EXPORT copies a link that carries your own month, saves it as a QIF file for old money programs, prints a paper register, or writes it onto a real 1.44 MB floppy disk image. IMPORT can build a whole month from a bank file with a few months of history, and 1986 DEMO does the whole trip from an old Quicken register to a replayed month in one press.

With the sample month, Replay checks 4 schedules and moves the headphones from day 3 to day 11 and the equipment from day 5 to day 12. The worst balance goes from -$130 to $65 in the ghost timeline, and the month still ends at $470. No extra income, no borrowing, nothing deleted.

## The register it brings back

The 1980s check register on a home computer is documented history. Tom Proulx, who wrote Quicken (first called Kwik Chek, started in 1983), says in his [Computer History Museum oral history](https://www.computerhistory.org/collections/catalog/102740528) that he was the first to build a data entry screen that looked like a paper check, and a database of past transactions that looked like a paper check register. Quicken's own [timeline](https://www.quicken.com/blog/this-is-quicken-at-40/) dates the DOS version to 1984.

A check register's job is to record entries and keep a running balance. Payday Replay keeps that and adds three things: a 30 day forecast, a late paycheck as a setback, and an exact search through the date changes you allow. This is a comparison of ideas. I am not copying any program's screens, and nothing here is a screenshot of one.

## Why it looks like this

The look is a made up home finance cartridge from the 8 and 16 bit era: hard pixel edges, a small fixed palette, chunky score cards, a boot screen, Rewind and Replay buttons and chiptune sound made with the Web Audio API (button blips, a falling ghost tone, a rising jingle on REPLAY CLEAR, a low buzz on NO SAFE REPLAY or a rejected file, and a quiet looping tune). Everything is synthesized in code with no audio files. Sound turns on at the first click, a SOUND ON/OFF button controls it and the choice is remembered. Every sprite is original and drawn from a character grid in `scripts/make_assets.py`. There are no console names, logos or characters anywhere.

## How it works

Everything runs in your browser. The financial engine is plain Python in `docs/py/`, loaded by [Pyodide](https://pyodide.org/) 0.27.7. There is no server, no account and no bank link. Nothing you type leaves your computer.

| File | Job |
| --- | --- |
| `docs/py/model.py` | Parses dollars into integer cents with `Decimal` and validates the register |
| `docs/py/engine.py` | Simulates each day, bills first, and builds the ghost timeline |
| `docs/py/optimizer.py` | Exact search over every allowed schedule |
| `docs/py/api.py` | JSON in, JSON out, readable errors |
| `docs/app.js` | Draws the interface; it never does money math |

All amounts are whole cents. Floats never touch money.

## Run it yourself

The live site needs nothing but a browser. To run it on your own machine:

```bash
git clone https://github.com/ALENZACODES/payday-replay.git
cd payday-replay
python3 -m http.server -d docs 8000
# open http://localhost:8000
```

## Import bills

IMPORT BILLS reads a bank or card export (CSV), a statement PDF, a picture (JPG, PNG, WEBP) or a QIF file from an old money program and finds the bills that come back every month. It runs in your browser and your file is not uploaded. CSV is parsed with a header guess (date, description or payee, amount, or debit and credit columns). A PDF is read with pdf.js and a picture with tesseract.js, both loaded only when you pick that kind of file. The lines of text then go through the same Python parser (`docs/py/bills.py`): a payee that charges about the same time each month, or a description with a bill word such as rent, hydro, phone, internet, insurance, loan or card, becomes a candidate. You get a review table with a name, an amount and a due day for each, tick boxes and editable fields. Rows that are only guesses are marked CHECK and start unticked. ADD TO SCENARIO sends the ticked rows through the same validation as a save file and merges them as fixed expenses. Duplicates are skipped and a day past the end of the month moves to the last day. Empty, wrong type and unreadable files give a message and change nothing, and a PDF over 30 pages is refused rather than read in part. The test files in `tests/fixtures` hold made up data only. On 120 labeled synthetic statements in six layouts the importer found all 487 bills with 3 extra guesses; the method and its limits are in [evidence/importer-benchmark.md](evidence/importer-benchmark.md). A browser log of every request made while a CSV, PDF and picture were imported is in [evidence/privacy-network-log.json](evidence/privacy-network-log.json): only GET requests for the reader code, none carrying data.

## Tests

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

There are 452 tests, and GitHub Actions runs them, the sample check, the Kiro share recount, the importer benchmark, the browser smoke test, the five add-on browser scripts and the controls row layout check on every push ([workflow](.github/workflows/ci.yml)). Six synthetic months with hand worked answers live in [tests/fixtures/scenarios](tests/fixtures/scenarios/): a student, an hourly worker paid weekly, a freelancer with a late invoice, two jobs and a benefit, bills bigger than the money, and a paycheck pushed past the last day. They cover cent parsing, every validation rule, same day posting order, Ghost Mode, the sample month numbers, the optimizer ranking and the running balance column and the bill importer (including statements with more credits than charges, ambiguous slash dates, decimal commas and malformed amounts, transfers, repeated bills on different days and two bills to one payee). The property tests generate 250 random months and check the optimizer against a separate brute force oracle: money is never created or lost, only flexible purchases move, they only move to the day you allowed, a plan marked safe really is safe, and no safer plan with fewer changes exists. A second, independent oracle ranks every schedule by the documented rules and must pick the same moves.

A real browser check lives in `scripts/smoke_test.py`. It boots the site in headless Chrome, runs the sample month, presses Replay and checks the numbers on screen. It also checks that HTML typed into a description stays text, that a bad save file leaves the register alone, that a missing sample.json shows a warning and a RETRY button, a keyboard only run from START to REPLAY, axe-core with 0 violations on the boot screen, the sample selector, the importer, an invalid register, a successful replay, a failed replay and the Kiro evidence dialog, and no sideways scroll at 320, 360, 375, 390, 768, 1024 and 1366 px, including 200% zoom at 1366 px. `scripts/import_checks.py` logs the network during imports and checks the long PDF refusal, and `scripts/make_screenshots.py` takes the pictures in `media/screens` from the running app. Running `pytest` does not pick it up (see `pytest.ini`). It needs `pip install playwright` and a Chrome or Chromium install.

## Built with Kiro

The `.kiro` folder holds six specs (the main feature spec with 132 tasks, a Bugfix Spec for untrusted save files, and one spec folder each for EXTRA LIFE, the transport bar, files in and out, and the Kiro surfaces), seven steering files, four hooks, two custom agents (`payday-reviewer` and the read-only `payday-auditor`), an MCP config with Playwright and the app's own engine server (`tools/payday_mcp.py`), and a Kiro power in `powers/payday-replay`. Kiro CLI sessions built most of tasks 13 to 32 and 57 to 132, the four add-on specs, and the Kiro Crew companion app; every transcript is in `evidence/kiro-sessions/`. Tasks 1 to 12 and 33 to 56, the merges of the parallel sessions, and the Build 14 to Build 19 write-ups, stamps and share recounts, were made outside Kiro. Recounted from git at commit 93f010c, the eighteen Kiro session commits added 6,786 of 12,037 lines of code (56 percent) and 3,825 of 5,397 lines of tests (71 percent); recount with `python scripts/kiro_share.py 93f010c`. The session 6 commit is mixed (Kiro hit its free plan limit and I finished it outside Kiro), so its lines are not credited to Kiro. Test fixtures are left out of that count for every commit, because they are data. The same evidence is in the app (footer, HOW KIRO WAS USED) and in [the judges page](https://alenza.dev/payday-replay/judges.html?v=19). See [KIRO.md](KIRO.md) for what Kiro did, what it got wrong and what was made outside Kiro.

## Reuse the engine

The engine is four plain Python files in `docs/py/` (`model.py`, `engine.py`, `optimizer.py`, `api.py`) with no dependencies outside the standard library. Copy them into any project and call `api.run(json_text)`. The [Crew app](https://github.com/ALENZACODES/payday-replay-crew) does exactly that.

## Limits

This is a simple daily model. It does not know about bank fees, interest, pending holds or how your bank orders same day items. Each flexible purchase gets one other day, which keeps the search exact and the advice easy to follow.

## License

MIT. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Made by John Khan in Toronto, Ontario.
