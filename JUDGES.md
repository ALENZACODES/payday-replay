# For the judges: why Payday Replay should win

[Payday Replay](https://alenza.dev/payday-replay/) is small on purpose: one real problem, an exact answer you can check in a minute, and a Kiro trail that shows its work, including where Kiro was wrong. It is entered for **Resurrection**, **Best Demo** and **Best Kiro Crew App**. Every claim below has a link. The demo video is not public yet, so there is no link here.

## Test it in 60 seconds

1. Open the [live app](https://alenza.dev/payday-replay/). A 1986 ledger boots and warns that it only knows the past ([boot text](https://github.com/ALENZACODES/payday-replay/blob/main/docs/app.js)). Press PRESS START.
2. The sample month loads with the paycheck two days late: on time low **-$85.00**, ghost low **-$130.00**, ending **$470.00**, SHORTFALL AHEAD, with 6 days below zero.
3. Press **REPLAY**: REPLAY CLEAR, the low becomes **$65.00**, headphones move from day 3 to day 11, equipment from day 5 to day 12, and the proof line reads "4 permitted schedules checked. 1 feasible. 2 authorized changes. Same ending balance."
4. Press REWIND, then **+3**, then REPLAY. It says NO SAFE REPLAY and shows the closest option, a low of **-$30.00**.
5. SAVE downloads the month and LOAD SAVE brings it back. Try loading any other JSON file: the register stays as it was and you get a readable error.
6. Sound is on after your first click (chiptune made in the browser with Web Audio, no audio files). The SOUND ON/OFF button in the header turns it off and the choice is remembered.
7. Press **IMPORT BILLS**, then **TRY A SAMPLE STATEMENT**. A made up statement is read in your browser (your own files stay in your browser too, nothing is uploaded) and four monthly bills are found and ticked, plus one guess (an annual card fee) marked CHECK and left unticked. Press ADD TO SCENARIO: the sample month it belongs to loads with a low of **-$564.02**. Press REPLAY and 7 moves lift the low to **$40.98** after 256 permitted schedules were checked, 2 feasible. Try **+3** for the dead end. IMPORT BILLS also reads your own CSV, statement PDF or a picture of one.

The browser [smoke test](scripts/smoke_test.py) checks these numbers on screen, plus a phone width run, a keyboard only run and an axe-core scan. A [sample check](scripts/check_sample.py) pins the same numbers in the save hook. IMPORT BILLS, sound and the small spec for them (requirement 7) were built outside Kiro and are labelled that way.

## Resurrection

The dead technology is the electronic check register of the 1980s home computer. The old one told you where your money went. This one plays the next 30 days before they happen ([README](README.md)). It keeps the register's columns and adds what the old one never had: a late paycheck simulation and an exact search for the smallest fix.

## Potential impact

You can have enough for the month and still be short before payday ([the problem](README.md#the-problem)). It is aimed at students and young workers ([product steering](.kiro/steering/product.md)). It needs no account, bank link or server, and nothing you type leaves the browser ([how it works](README.md#how-it-works)). It only moves purchases you marked flexible, and only to the one day you allowed ([requirement 3.1](.kiro/specs/payday-replay/requirements.md#requirement-3-replay-optimizer)). The engine is four standard library Python files anyone can reuse ([reuse](README.md#reuse-the-engine)).

## Technological implementation: how Kiro was used

* **Honest start and Kiro's share.** The first 12 tasks were not made with Kiro. They were made before Kiro CLI was set up, 1,119 lines of code and 329 lines of tests in commits three minutes apart (15:01 and 15:04 on Dec 3), and I do not claim they were typed by hand. Seven saved Kiro sessions followed, all on Dec 3. Counted from git up to commit d9b8126, the five Kiro session commits added 828 of 3,246 lines of code (26 percent) and 401 of 1,095 lines of tests (37 percent); anyone can recount with `python scripts/kiro_share.py d9b8126`. When the Kiro free plan hit its monthly limit during session 6, everything after it (sound, IMPORT BILLS, layout and importer fixes) was made outside Kiro, and each piece is dated by commit in [tasks.md](.kiro/specs/payday-replay/tasks.md) and [KIRO.md](KIRO.md).
* **Kiro surprised me.** It said two hook trigger names were wrong. I probed it instead of trusting it: its suggested names never fire, and one of my own was wrong too ([probe](evidence/kiro-sessions/hook-trigger-check.md), [fix](https://github.com/ALENZACODES/payday-replay/commit/bc4e4a4b66bd5da552be3f30a363db7ad8105ba9)). After the fix the save hook fired on its own 18 times: 3 in session 2, 11 in session 4 and 4 in session 6, none in session 5 ([hook log](evidence/hook-runs.log)). The task completion hook never fired in our runs.
* **Spec review.** Session 1 found five places where the spec and the code disagreed and opened tasks to close them ([transcript](evidence/kiro-sessions/session-1-spec-review.md), [commit](https://github.com/ALENZACODES/payday-replay/commit/cefc00e643e182e4911b5080b07566e46dc03879)).
* **Bugfix Spec.** Session 5 ran in spec mode and wrote [untrusted-save-files](.kiro/specs/untrusted-save-files/) (bugfix, design, tasks) before fixing HTML injection and save files that could wipe the register ([transcript](evidence/kiro-sessions/session-5-bugfix-spec.md), [commit](https://github.com/ALENZACODES/payday-replay/commit/e4dc4d453fcbe55802aa02842d0295df563a65f4)).
* **Feature spec tasks 16 to 32.** Sessions 4 and 6 edited requirements first, then Kiro built most of strict cent parsing, a save file loader, a phone layout, keyboard access and more; the last smoke test and copy fixes were made outside Kiro ([tasks](.kiro/specs/payday-replay/tasks.md), [session 4](https://github.com/ALENZACODES/payday-replay/commit/5fb2e38793904c0b1c2fbb927be2a9405d2caa2f), [session 6](https://github.com/ALENZACODES/payday-replay/commit/2d714d82956f51da039bb091c3b76df1bc4dd3b6)).
* **MCP.** In session 6 Kiro drove the app through the Playwright MCP server at phone and desktop sizes ([mcp.json](.kiro/settings/mcp.json), [transcript](evidence/kiro-sessions/session-6-interface.md)).
* **Underneath.** Whole cents everywhere, an exact search over every allowed schedule, and 155 tests, including seven correctness properties on 250 generated months and an independent ranking oracle ([properties](.kiro/specs/payday-replay/design.md#correctness-properties), [tests](tests/test_properties.py)).

## Design

One made up home finance cartridge from the 8 and 16 bit era, from the boot screen to Rewind and Replay ([why it looks like this](README.md#why-it-looks-like-this)). Every sprite is original and drawn from a character grid ([make_assets.py](scripts/make_assets.py)). Every colour in the code is named in the [visual steering](.kiro/steering/visual-design.md). It works at 390 pixels wide and from the keyboard alone ([smoke test](scripts/smoke_test.py)).

## Innovation

Ghost Mode replays the month with every paycheck 1 to 5 days late ([requirement 2](.kiro/specs/payday-replay/requirements.md#requirement-2-ghost-mode)). Replay checks every schedule you allowed, up to 1,024, and returns the fewest changes that keep every timeline at or above zero. If nothing works it says so and shows the closest option ([tests](tests/test_optimizer.py)). The Python runs in your browser on Pyodide 0.27.7.

## Presentation and Best Demo

The demo follows one example, the sample month, from -$130.00 to $65.00 ([still 1](media/still-1-ghost.png), [still 2](media/still-2-replay.png)). Those numbers are pinned by a unit test, the hook script and the browser test, so the story cannot drift from the app. The soundtrack is original and generated by a script in the repo ([make_music.py](scripts/make_music.py)).

## Best Kiro Crew App

[Payday Replay Crew](https://github.com/ALENZACODES/payday-replay-crew) brings the same check into a Crew chat. Kiro wrote it spec first in its own repo ([transcript](https://github.com/ALENZACODES/payday-replay-crew/blob/main/evidence/kiro-session-3.md)): a payday coach agent, a replay skill and a Check a month command ([app.json](https://github.com/ALENZACODES/payday-replay-crew/blob/main/app.json)), running this repo's engine with a bundled sample. Its 46 tests pass when it is cloned on its own ([tests](https://github.com/ALENZACODES/payday-replay-crew/tree/main/tests)). It has not been installed in a running Crew gateway; the manifest is checked by its tests only.
