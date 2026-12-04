# For the judges: why Payday Replay should win

[Payday Replay](https://alenza.dev/payday-replay/) is small on purpose: one real problem, an exact answer you can check in a minute, and a Kiro trail that shows its work, including where Kiro was wrong. It is entered for **Resurrection**, **Best Demo** and **Best Kiro Crew App**. Every claim below has a link. The demo video is not public yet, so there is no link here.

## In 30 seconds

* **The problem:** you can have enough money for the month and still be short before payday.
* **The proof:** in the sample month a paycheck two days late takes the balance to **-$130.00**. Press REPLAY and two date changes you already allowed (headphones day 3 to 11, equipment day 5 to 12) lift the low to **$65.00**, with the same $470.00 ending balance. With the paycheck three days late it says NO SAFE REPLAY instead of pretending.
* **Check it yourself:** [live app](https://alenza.dev/payday-replay/), [screenshots from this build](media/screens/), [CI results for every commit](https://github.com/ALENZACODES/payday-replay/actions/workflows/ci.yml), [six worked scenarios](tests/fixtures/scenarios/), [importer benchmark](evidence/importer-benchmark.md), [network log during imports](evidence/privacy-network-log.json), [what Kiro did](KIRO.md).
* **Not done yet, said plainly:** no public demo video, no user testing, and the Crew chat has not been run.

## At a glance

* **Live app:** [alenza.dev/payday-replay](https://alenza.dev/payday-replay/). No account, nothing uploaded.
* **The sample month:** low of **-$85.00** on time, **-$130.00** if the paycheck is two days late, ending **$470.00**. Press REPLAY: two authorized date changes lift the worst balance from **-$130.00** to **$65.00** (4 permitted schedules checked, 1 feasible).
* **The honest dead end:** with the paycheck 3 days late there is no safe schedule. It says NO SAFE REPLAY and shows the closest option, **-$30.00**, marked still short.
* **Checked by:** 250 tests including thirteen correctness properties and six hand worked scenarios, a browser test with an axe scan, and an exact search that agrees with two independent oracles. GitHub Actions runs them on every push.
* **Demo video:** not yet public, so there is no link here.

## Test it in 60 seconds

1. Open the [live app](https://alenza.dev/payday-replay/). A 1986 ledger boots and warns that it only knows the past ([boot text](https://github.com/ALENZACODES/payday-replay/blob/kiroween-submission-2026-12-04-b11/docs/app.js)). Press PRESS START. A three step hint (look at the low, press REPLAY, press REWIND) sits above the register until you press GOT IT, and on a phone REPLAY is on the first screen.
2. The sample month loads with the paycheck two days late. The register keeps a running balance beside every entry, headed Original balance (the dates as you typed them, paychecks on time), read only and red below zero, so you can see the money fall day by day (and a 1986 VIEW button shows the same register as green text on black): on time low **-$85.00**, ghost low **-$130.00**, ending **$470.00**, SHORTFALL AHEAD, with 6 days below zero. Each paycheck has a CAN BE LATE tick box: untick it and Ghost Mode leaves that paycheck alone. DAILY BALANCE TABLE under the chart lists every day's low as text.
3. Press **REPLAY**: REPLAY CLEAR, the low becomes **$65.00**, headphones move from day 3 to day 11, equipment from day 5 to day 12, the balance column becomes Replay balance (the moved purchases sit on their new days and the column ends at $470.00), and the proof line reads "4 permitted schedules checked. 1 feasible. 2 authorized changes. Same ending balance."
4. Press REWIND, then **+3**, then REPLAY. It says NO SAFE REPLAY and shows the closest option, a low of **-$30.00**, and the balance note says that option is still short. The proof line gives the days below zero for each timeline separately.
5. SAVE downloads the month and LOAD SAVE brings it back. Try loading any other JSON file: the register stays as it was and you get a readable error.
6. Sound is on after your first click (chiptune made in the browser with Web Audio, no audio files). The SOUND ON/OFF button in the header turns it off and the choice is remembered.
7. Press **IMPORT BILLS**, then **TRY A SAMPLE STATEMENT**. A made up statement is read in your browser (your own files stay in your browser too, nothing is uploaded) and four monthly bills are found and ticked, plus one guess (an annual card fee) marked CHECK and left unticked. Because you have already played with the sample month (pressing REPLAY or changing Ghost Mode counts, not only typing), the dialog asks before replacing it, and NEW, SAMPLE and LOAD SAVE ask the same way: KEEP MY MONTH or REPLACE IT. Press ADD TO SCENARIO and the month it belongs to loads with a low of **-$564.02**. Press REPLAY and 7 moves lift the low to **$40.98** after 256 permitted schedules were checked, 2 feasible. Try **+3** for the dead end.
8. IMPORT BILLS also reads your own CSV, statement PDF or a picture of one, and it asks instead of guessing. A statement with slash dates that could be day first or month first stops and asks you to pick (the Dates menu). A statement where credits outnumber charges still shows its real bills, and the Amounts menu lets you say which sign means money out. A transfer between your own accounts is never ticked as a bill, and two different bills to the same payee in one month stay two bills. A PDF longer than 30 pages is refused with a clear message instead of being read in part. On 120 labeled synthetic statements in six layouts it found all 487 bills with 3 extra guesses ([benchmark and its limits](evidence/importer-benchmark.md)).

The browser [smoke test](scripts/smoke_test.py) checks these numbers on screen, plus a phone width run (a 150 px header, the REPLAY verdict in view after the tap, chart labels at least 20 px), a keyboard only run, the import cases (including a decimal comma statement), the running balance and an axe-core scan. A [sample check](scripts/check_sample.py) pins the same numbers in the save hook. IMPORT BILLS, sound and the small spec for them (requirement 7) were built outside Kiro and are labelled that way.

## Resurrection

The dead technology is not "budgeting software". It is one specific thing: the electronic check register that came on a floppy disk for the 1980s home computer. You typed in a check or a deposit, it kept a running balance, and it printed the past. That was all it could do, and for that era it was enough.

| | The floppy era register | Payday Replay |
| --- | --- | --- |
| What it does with your entries | Keeps a running balance of what already happened | Plays the next 30 days forward before they happen |
| When it helps | After the money is gone | Before the day you run short |
| A late paycheck | You find out when a payment bounces | Ghost Mode replays the month with every paycheck 1 to 5 days late |
| A fix | You work it out yourself | Replay checks every schedule you allowed, up to 1,024, and returns the fewest changes that keep every timeline at or above zero |
| Honest limits | None stated | Says NO SAFE REPLAY and shows the closest option when nothing works |

Forecasting a balance is not new, and this does not claim it is. Here is how it compares with two named tools, using only what their own public pages say (checked Dec 4 2026, quotes and sources in [the full comparison](evidence/competitor-comparison.md)):

| | PocketSmith | Cash Flow Calendar | Payday Replay |
| --- | --- | --- | --- |
| Projected daily balance | Yes, up to 60 years | Yes | Yes, 7 to 60 days |
| What if testing | Yes, what-if scenarios | Yes, what moving one bill would do | Late paycheck plus every move you allowed |
| Bank connection | Yes | Optional | None, files are read in the browser |
| Late paycheck stress test as a named feature | Not described | Not described | Yes, Ghost Mode |
| Exact search of every date change you allowed | Not described | Not described | Yes, up to 1,024 schedules |
| Account needed | Yes | Not described | No |

Both are full money apps with budgets and reports, and they are ahead of Payday Replay on all of that. "Not described" means their page does not mention it, not that they lack it.

Payday Replay resurrects the electronic check register as a playable cash flow simulation. It tests late paycheck scenarios and finds the minimum number of purchase date changes you actually authorized.

The idea that was resurrected is the register's whole interaction: columns, a running balance, save to disk, a cartridge screen. What is new is the job it does. The pixel art is only the costume. The innovation is turning a tool that only recorded the past into one you can rewind and replay to decide what to do next ([README](README.md)).

## Potential impact

You can have enough for the month and still be short before payday ([the problem](README.md#the-problem)). It is aimed at students and young workers ([product steering](.kiro/steering/product.md)). It needs no account, bank link or server, and nothing you type leaves the browser ([how it works](README.md#how-it-works)). It only moves purchases you marked flexible, and only to the one day you allowed ([requirement 3.1](.kiro/specs/payday-replay/requirements.md#requirement-3-replay-optimizer)). The engine is four standard library Python files anyone can reuse ([reuse](README.md#reuse-the-engine)).

## Technological implementation: how Kiro was used

Kiro wrote part of this app, not all of it. Here is what it did, where it lives and the test that checks it. The same table is inside the app (footer, HOW KIRO WAS USED).

| Kiro feature | What it did | Where it lives | Test that checks it |
| --- | --- | --- | --- |
| Specs | Spec review found five places where the spec and the code disagreed, for example deposits pushed past the last day were never shown | [requirements 2.5, 3.2 and 3.5](.kiro/specs/payday-replay/requirements.md) | `test_outside_window_labels_present_when_deposit_pushed_past_horizon`, `test_ghost_requires_both_timelines_safe`, `test_infeasible_closest_tie_break_by_fewest_changes` |
| Bugfix Spec | Fixed HTML typed into a description and a bad save file that wiped the register | [untrusted-save-files](.kiro/specs/untrusted-save-files/) | `test_load_save_never_trusts_stored_replay`, `test_failed_import_returns_no_scenario`, the [browser test](scripts/smoke_test.py) |
| Steering | Whole cents everywhere, and Replay only uses the day you allowed | [financial-correctness.md](.kiro/steering/financial-correctness.md) | `test_to_cents_exact`, `test_replay_properties` |
| Hooks | The financial check ran by itself 18 times, and its own script bug was found and fixed | [hooks](.kiro/hooks/), [hook-check.sh](scripts/hook-check.sh) | [hook-runs.log](evidence/hook-runs.log) |
| Property tests | An independent oracle that ranks every schedule | [test_properties.py](tests/test_properties.py) | `test_optimizer_exact_winning_move_set` |
| MCP | Kiro looked at the phone and desktop layouts through Playwright | [style.css](docs/style.css), [session 6](evidence/kiro-sessions/session-6-interface.md) | [smoke test](scripts/smoke_test.py) at 390 and 1440 px |
| Crew | A companion app that runs the same engine | [payday-replay-crew](https://github.com/ALENZACODES/payday-replay-crew) | its 57 tests and verification bundle |

* **Honest start and Kiro's share.** The first 12 tasks were not made with Kiro. They were made before Kiro CLI was set up, 1,119 lines of code and 329 lines of tests in commits three minutes apart (15:01 and 15:04 on Dec 3), and I do not claim they were typed by hand. Seven saved Kiro sessions followed, all on Dec 3. Recounted from git at commit 4baca6f, the last commit that changed code or tests, the five Kiro session commits added 828 of 4,965 lines of code (17 percent) and 401 of 2,407 lines of tests (17 percent). These are lines added, not lines that survive; recount with `python scripts/kiro_share.py 4baca6f` (a [test](tests/test_kiro_share.py) fails if these numbers drift from git). Everything made after Kiro's free plan hit its monthly limit in session 6 (sound, IMPORT BILLS, layout, importer, first use and review fixes) was made outside Kiro, and each piece is dated by commit in [tasks.md](.kiro/specs/payday-replay/tasks.md) and [KIRO.md](KIRO.md).
* **Kiro surprised me.** It said two hook trigger names were wrong. I probed it instead of trusting it: its suggested names never fire, and one of my own was wrong too ([probe](evidence/kiro-sessions/hook-trigger-check.md), [fix](https://github.com/ALENZACODES/payday-replay/commit/bc4e4a4b66bd5da552be3f30a363db7ad8105ba9)). After the fix the save hook fired on its own 18 times: 3 in session 2, 11 in session 4 and 4 in session 6, none in session 5 ([hook log](evidence/hook-runs.log)). The task completion hook never fired in our runs.
* **Spec review.** Session 1 found five places where the spec and the code disagreed and opened tasks to close them ([transcript](evidence/kiro-sessions/session-1-spec-review.md), [commit](https://github.com/ALENZACODES/payday-replay/commit/cefc00e643e182e4911b5080b07566e46dc03879)).
* **Bugfix Spec.** Session 5 ran in spec mode and wrote [untrusted-save-files](.kiro/specs/untrusted-save-files/) (bugfix, design, tasks) before fixing HTML injection and save files that could wipe the register ([transcript](evidence/kiro-sessions/session-5-bugfix-spec.md), [commit](https://github.com/ALENZACODES/payday-replay/commit/e4dc4d453fcbe55802aa02842d0295df563a65f4)).
* **Feature spec tasks 13 to 32.** Sessions 4 and 6 edited requirements first, then Kiro built most of strict cent parsing, a save file loader, a phone layout, keyboard access and more; the last smoke test and copy fixes were made outside Kiro ([tasks](.kiro/specs/payday-replay/tasks.md), [session 4](https://github.com/ALENZACODES/payday-replay/commit/5fb2e38793904c0b1c2fbb927be2a9405d2caa2f), [session 6](https://github.com/ALENZACODES/payday-replay/commit/2d714d82956f51da039bb091c3b76df1bc4dd3b6)).
* **MCP.** In session 6 Kiro drove the app through the Playwright MCP server at phone and desktop sizes ([mcp.json](.kiro/settings/mcp.json), [transcript](evidence/kiro-sessions/session-6-interface.md)).
* **Underneath.** Whole cents everywhere, an exact search over every allowed schedule, and 218 tests, including thirteen correctness properties ([properties](.kiro/specs/payday-replay/design.md#correctness-properties)). The first seven (250 generated months and an independent ranking oracle) came with Kiro's spec ([tests](tests/test_properties.py)). Properties 8 to 12 were made outside Kiro: four for IMPORT BILLS (a planted monthly bill must come back, slash dates are never silently misread, credits never hide a real bill, two bills to one landlord stay two, in [these tests](tests/test_bills_properties.py)) and one for the running balance column (its lowest value equals the reported low). The spec now has 55 tasks. Kiro built most of tasks 13 to 32; tasks 1 to 12 and 33 to 55 were made outside Kiro.
* **Importer accuracy, fixed outside Kiro.** An outside review found four defects in IMPORT BILLS: a statement with more credits than charges hid real bills, an incoming transfer could look like a high confidence bill, an ambiguous international date was read one way without asking, and two different bills to one payee in a month could merge. A later review found a fifth, decimal commas (-950,00 was read as $95,000). Each now has tests, and the new tests failed against the old importer first ([first run](evidence/bill-importer-defects-first-run.txt), [decimal commas](evidence/decimal-comma-first-run.txt)).

## Design

One made up home finance cartridge from the 8 and 16 bit era, from the boot screen to Rewind and Replay ([why it looks like this](README.md#why-it-looks-like-this)). Every sprite is original and drawn from a character grid ([make_assets.py](scripts/make_assets.py)). Every colour in the code is named in the [visual steering](.kiro/steering/visual-design.md). It works at 390 pixels wide and from the keyboard alone ([smoke test](scripts/smoke_test.py)).

## Innovation

Ghost Mode replays the month with every paycheck 1 to 5 days late ([requirement 2](.kiro/specs/payday-replay/requirements.md#requirement-2-ghost-mode)). Replay checks every schedule you allowed, up to 1,024, and returns the fewest changes that keep every timeline at or above zero. If nothing works it says so and shows the closest option ([tests](tests/test_optimizer.py)). The Python runs in your browser on Pyodide 0.27.7.

## Presentation and Best Demo

The demo follows one example, the sample month, from -$130.00 to $65.00 ([boot](media/screens/1-boot.png), [original balance](media/screens/2-original-balance.png), [replay](media/screens/3-replay.png), [no safe replay](media/screens/4-no-safe-replay.png), [import](media/screens/5-import-bills.png), [phone](media/screens/6-mobile.png), [1986 view](media/screens/7-1986-view.png), [daily table](media/screens/8-daily-balance-table.png), all taken by [a script](scripts/make_screenshots.py) from this build). Those numbers are pinned by a unit test, the hook script and the browser test, so the story cannot drift from the app. The soundtrack is original and generated by a script in the repo ([make_music.py](scripts/make_music.py)).

## Best Kiro Crew App

[Payday Replay Crew](https://github.com/ALENZACODES/payday-replay-crew) brings the same check into a Crew chat. Kiro wrote it spec first in its own repo ([transcript](https://github.com/ALENZACODES/payday-replay-crew/blob/main/evidence/kiro-session-3.md)): a payday coach agent, a replay skill and a Check a month command ([app.json](https://github.com/ALENZACODES/payday-replay-crew/blob/main/app.json)), running this repo's engine with a bundled sample. The tool prints the verdict, including NO SAFE REPLAY, and labels a dead end's move as the closest option that is still short. Its 57 tests pass when it is cloned on its own ([tests](https://github.com/ALENZACODES/payday-replay-crew/tree/main/tests)), and a [verification bundle](https://github.com/ALENZACODES/payday-replay-crew/tree/main/verification) reruns five fixtures (including NO SAFE REPLAY and a bad input) from a file and from standard input, checks the exact output and the engine hashes, and runs in CI. The coach now pipes the month to the tool on standard input, so no file sits in a shared temp folder. I also installed the standalone Crew command line in an isolated home folder with no sign in and no credits: `kirocrew doctor` ran, the app installed and enabled with Agents registered: 1 and Skills registered: 1, the installed skill printed the sample numbers, and its engine files have the same SHA-256 as this repo's `docs/py` ([output](https://github.com/ALENZACODES/payday-replay-crew/blob/main/evidence/crew-install-check-2026-12-04.txt)). I did not open a chat (that needs a signed in account and credits), so chat is not verified ([details](https://github.com/ALENZACODES/payday-replay-crew#installing-in-kiro-crew)).
