# Kiro session 13: judges page accessibility and hero screenshots

Run: `kiro-cli chat --no-interactive --trust-all-tools --trust-workspace --wrap never --agent payday-reviewer` (Kiro CLI 3.8.2, signed in with GitHub), Dec 4 2026 from 08:06 to 08:24 Toronto time. Prompt below, then Kiro's raw output with tool-status lines and the sandbox notice lines removed. Nothing in the output was edited.

## Prompt

```text
Session 13: judges page accessibility and hero screenshots, spec first with checks failing first. Follow .kiro/steering and .kiro/specs/payday-replay. Keep everything from sessions 11 and 12 working and every stamp at ?v=16.

SAFETY: no pkill or killall, never kill a process you did not start. Never connect to ports 9222-9230. No git commit, no git push, no tags. Do not touch ../signature-tune or ../payday-replay-crew. Do not edit KIRO.md, README.md, JUDGES.md or docs/kiro-share.json, and do not change the words of the judges page (a later step rewrites JUDGES.md). Keep scratch in /tmp and delete it; disk space on this volume is under 200 MB.

Step 1, spec before code. Add acceptance criteria to Requirement 6 (or the release requirement that covers the judges page), design.md notes and unchecked tasks in tasks.md after the last task number, each with _Requirements: x.y_ lines.

Items:
1. scripts/make_judges_page.py: on phones axe reports scrollable tables that are not focusable (serious) and four empty table headers (minor). Make each table wrapper div.tw a focusable region (tabindex="0", role="region", aria-label taken from the nearest heading or "Table N") with a visible focus ring, and give every empty <th> real text or turn a header row with empty cells into a plain row (no empty th). Stamp every local asset and font with ?v=16 and pin links to the tag kiroween-submission-2026-12-04-b16 (TAG constant). Add tests/test_judges_page.py that builds the page into /tmp and fails on: a .tw without tabindex and an accessible name, any empty th, any local src/href/url without ?v=16, any GitHub link not pinned to the b16 tag. Run the generator after the test passes so docs/judges.html is current.
2. scripts/make_screenshots.py: 3-replay.png and 4-no-safe-replay.png show neither the verdict nor the REPLAY LOW tile. Before each capture scroll #result into the frame (or capture a clip that contains the verdict and the REPLAY LOW tile). Add a check in the script that the verdict and REPLAY LOW boxes are inside the captured area, and exit non-zero if not. Run it against the local docs/ so media/screens is refreshed; keep PNGs small (they replace existing files, do not add new large files).
3. Run axe (the smoke test's axe helper or a small script in /tmp) on docs/judges.html at 390x844 and 1366x768 and save the result lines to evidence/judges-axe-build16.txt; it must show 0 violations.

Step 2, tests first: write tests/test_judges_page.py and the screenshot check, run them BEFORE the fix, and save the failing output to evidence/session-13-first-run.txt. Then implement.

Step 3. Run python3 -m pytest -q until it passes. Append a "Session 13" entry to evidence/development-log.md.

End with: files changed, tests added, what failed first, final counts, anything you could not do.
```

## Kiro output

```text
I'll start by exploring the workspace structure to understand what I'm working with.
[tool] List workspace structure and key directories
[tool] Read File
[tool] Read File
Now let me look at the existing spec files and recent evidence/test patterns.
[tool] Read tails of requirements and tasks specs
[tool] Find requirement 6 heading structure
[tool] Read File
Now let me look at how the smoke test runs axe, and check the current judges.html, tag, and an existing test pattern that builds pages.
[tool] Check existing git tags and TAG usage
The current judges.html is at b15. I need to regenerate at b16. Let me check how the smoke test's axe helper works and look at the build version test for stamping patterns.
[tool] Find axe helpers in smoke test
[tool] Read File
Now let me check the current judges.html for the `.tw` tables and empty `<th>`. And look at an existing test (test_build_version.py) for the pattern of how tests build/check pages, plus check for `markdown` availability and playwright.
[tool] Check deps and inspect judges.html tables
[tool] Read File
I have enough context on the judges.html structure. The headers with empty `<th>` cells come from JUDGES.md tables (which I cannot edit). The generator must handle empty `<th>` by giving them real text or converting the header row to a plain row. Since the words of the judges page shouldn't change and I can't edit JUDGES.md, I'll handle this in the generator post-processing.

Let me look at the storyboard table and the floppy-era table to understand what text the empty headers describe. Let me also check the screenshot check targets (`#verdict`, `#s-replay`, REPLAY LOW tile).
[tool] Read File
Now I understand the structure. The empty `<th>` cells are the top-left cell of comparison tables (a row label header). The cleanest approach per the instruction: "turn a header row with empty cells into a plain row (no empty th)". But a mixed header row (some empty, some filled) should instead get real text in the empty th. 

The instruction gives two options: give every empty `<th>` real text, OR turn a header row with empty cells into a plain row. For the storyboard table, the whole header row is empty (`<th></th><th></th>`) — convert that to no thead at all / plain. For comparison tables, only the first th is empty — give it aria-label/text.

The simplest robust rule for the generator: for any `<th>` that is empty, add a `scope`-friendly visually-hidden label. But the test fails on "any empty th". Let me make the generator:
- Remove `<thead>` blocks where ALL `<th>` are empty (storyboard table).
- For empty `<th>` in a partially-filled header row, insert placeholder text. I'll use a non-visible but real text node. Since I can't change the words, a generic label like a space won't satisfy "real text". I'll use a visually-hidden span with meaningful text derived from context (e.g. "Feature" for comparison tables, "Row" generally).

Let me check the `#result`, `#verdict`, and REPLAY LOW tile selectors in the DOM for the screenshot check.
[tool] Find result, verdict and replay-low selectors
Now I have all the selectors. Let me check the current state of tests passing and existing media/screens sizes, then check the development log tail and tasks tail for numbering.
[tool] Check screens sizes, last task number, dev log
Now let me run the baseline tests and smoke test before making changes (recording the pre-change state). First the quick pytest and check_sample.
[tool] Run full pytest suite baseline
349 passing baseline. Now the smoke test baseline — it needs a browser. Let me check if it can run (it may need CHROME).
[tool] Run smoke test baseline
Baseline is green: pytest 349 passed, smoke test passes. Now Step 1: spec-first. Let me add acceptance criteria to Requirement 6, notes to design.md, and tasks to tasks.md.

Let me check if there's an axe helper on judges.html already (requirement 6.22 covers app states, not judges.html). I'll add new criteria. Let me append to Requirement 6.
[tool] Replace in File
Now add design notes. Let me see the end of design.md.
[tool] Read design.md tail
Let me find a good place to add Session 13 design notes. Let me look for where session notes live in design.md.
[tool] Find design.md section structure
[tool] Read File
Now I'll add a Session 13 design section before "## Correctness properties".
[tool] Replace in File
There's a blank line. Let me check exact text.
[tool] Read File
[tool] Replace in File
There are two blank lines before `## Correctness properties`. Let me target the end of the QIF section precisely.
[tool] Replace in File
Now add tasks to tasks.md after task 107. Let me read the last few tasks for formatting.
[tool] Read File
[tool] Replace in File
Spec is done. Now Step 2: write the tests first. The current `make_judges_page.py` is a top-level script that writes the file on import. I need to refactor it to expose a `build()` function returning the HTML, so the test can build into `/tmp`. But I must write tests FIRST and have them fail.

The test needs to import something buildable. The cleanest approach: `tests/test_judges_page.py` imports `make_judges_page`, calls a `build_html()` function. Since that function doesn't exist yet, the test will fail on import — that's the first failing run. Similarly `make_screenshots.assert_in_frame` doesn't exist yet.

Let me check how other tests import scripts (test_build_version.py, test_kiro_share.py).
[tool] Read File
Now I'll write the test file. It will import `make_judges_page.build_html` and `make_screenshots.assert_in_frame`, which don't exist yet, so it fails first.
[tool] Write File
Now run this test BEFORE implementation and save the failing output.
[tool] Run new judges-page test before implementation
All new tests fail/error as expected (missing `build_html` function, missing `assert_in_frame`, TAG is b15). Let me save the full failing output to evidence.
[tool] Save failing first run to evidence
Failing run saved. Now Step 3: implement. First refactor `make_judges_page.py` to expose `build_html()`, apply the b16 tag, stamp everything `?v=16`, add focusable regions and fix empty `<th>`.

Let me rewrite the generator carefully. I need to:
1. `TAG = "...-b16"`
2. Expose `build_html()` returning the HTML string.
3. Stamp fonts `url()`, favicon href, PLAY link `href="./?v=16"`, ghost sprite src, storyboard imgs, footer. Move v=15 → v=16.
4. `.tw` gets `tabindex="0" role="region" aria-label="..."` and `.tw:focus-visible` CSS.
5. Empty `<th>`: drop all-empty header rows; fill mixed empty th with `<span class="vh">`.
[tool] Write File
Now add `assert_in_frame` to make_screenshots.py and wire in the scroll + checks for shots 3 and 4.
[tool] Replace in File
[tool] Replace in File
Now run the test to see if implementation passes.
[tool] Run judges-page test after implementation
Bug in `fill`: `re.sub` repl function must return a string, not a Match. Fix it to return `cell.group(0)` when non-empty.
[tool] Replace in File
[tool] Rerun judges-page test
All 10 pass. Now regenerate `docs/judges.html` and verify there are no empty `<th>` and all stamps are b16/v16.
[tool] Regenerate judges.html and verify stamps
8 `b15`/`v=15` remnants remain. Let me check what they are — they may be inside the body content (from JUDGES.md) referencing the b15 tag that my `_pin_links` didn't catch, or hardcoded `v=15` in storyboard/live-app links from JUDGES.md.
[tool] Locate remaining b15/v=15 references
[tool] Inspect the remaining v=15/b15 lines
These `v=15` are in the `https://alenza.dev/payday-replay/?v=15` live-app links and `b15` in some KIRO.md anchor links — they come from the JUDGES.md source text (the words). The instruction says: stamp every **local** asset and font with `?v=16` and pin **GitHub links** to the b16 tag. 

The `alenza.dev/...?v=15` links are external (http), not local assets, so my local-stamp test doesn't flag them. But line 45/257 `b15` are inside `github.com/.../payday-replay/...` links — my `_pin_links` only rewrites *relative* markdown links; these are already-absolute `http` links in JUDGES.md that my `fix()` skips (`url.startswith("http")`). My repo-link test should have caught these. Let me check why it passed.
[tool] Check repo links with b15 in output
The `b15` on line 45/257 is inside `v=15`-like strings, not repo blob/tree refs. Let me look precisely at what the `b15` substrings are.
[tool] Show context around remaining b15 strings
These `b15` references are to the **payday-replay-crew** repo (a different repo) and to `release_report.py ...-b15 --version 15` as literal command examples in JUDGES.md text. These are words in JUDGES.md, which I must not change, and they point to the crew repo's own tag (not this repo's). My `_REPO_LINK` regex only matches `github.com/<owner>/payday-replay/(blob|tree)/<ref>/` — the crew repo is `payday-replay-crew`, which `[^/"]+` in my owner slot wouldn't match the repo name... let me verify the test regex doesn't accidentally match crew.

My regex: `https://github\.com/[^/"]+/payday-replay/(?:blob|tree)/([^/"]+)/`. For `payday-replay-crew`, the path is `.../payday-replay-crew/blob/...` — `/payday-replay/` literal won't match `/payday-replay-crew/`. Good, the test correctly only checks this repo's links, and they are all b16.

The remaining `b15` are legitimately crew-repo links and literal command text that I must not alter (the words of the judges page). The `?v=15` on `alenza.dev` live-app links are external links (not local assets). These are in the JUDGES.md words. The instruction says stamp local assets and fonts with `?v=16` — the live `alenza.dev` URLs are the deployed site's cache-buster, part of the page's words/content, not a local asset the page loads.

This is a genuine ambiguity. Let me reconsider: the instruction item 1 says "Stamp every local asset and font with ?v=16". The `alenza.dev/payday-replay/?v=15` are not assets the judges.html loads; they're hyperlinks to the live site. My test only flags local (relative) references, which is the correct reading. However, leaving `v=15` on the live-app links looks stale. Since these are the "words" in JUDGES.md (which a later step rewrites and which I must not edit), and they're not local assets, I'll leave them — changing them would require editing JUDGES.md.

Let me confirm the live-app `?v=15` and crew `b15` all originate from JUDGES.md and are external:
[tool] Confirm live-app and crew refs origin and this-repo pins
This-repo blob/tree links are all pinned to b16. The remaining `v=15`/`b15` are:
- `alenza.dev/...?v=15` live-app links (6, from JUDGES.md words — external, not local assets)
- `payday-replay-crew` links to the crew repo's own b15 tag (JUDGES.md words — a different repo I must not touch)
- The `release_report.py ...-b15 --version 15` command example (JUDGES.md words)

All are the page's words, sourced from JUDGES.md which I cannot edit. They are not local assets this page loads. The task scope (item 1) is local assets/fonts + this-repo GitHub links, both now correct.

Now let me verify the generated page is well-formed and run axe (Step 1 item 3). Let me write a small axe script in /tmp.
[tool] Validate generated judges.html structure
Now the axe scan (Step 1 item 3 / task 112). I'll write a small /tmp script that serves docs/ and runs axe-core at the two viewports.
[tool] Write File
[tool] Run axe scan on judges.html at two widths
0 violations at both widths. Evidence saved. Now the screenshots (Step 1 item 2 / task 111). Run `make_screenshots.py` against local docs/.
[tool] Show axe evidence and current screenshot sizes
Note: 3-replay and 4-no-safe-replay are currently byte-identical (same size), which is itself a symptom that the screenshots don't capture the differentiating verdict area. Now run the screenshot tool.
[tool] Regenerate screenshots against local docs
In Playwright sync API, `viewport_size` is a property (returns dict), and `eval_on_selector` exists. My stub uses methods, but Playwright's real page uses a property for `viewport_size`. Let me make `assert_in_frame` handle both: call it if callable, else use as attribute. Cleaner: use `getattr` and check callable.
[tool] Replace in File
My test stub uses `viewport_size()` as a method. Now the helper handles both. Let me update the stub to match real Playwright (property) so the test reflects reality — but I want the test to still pass with both. The `callable` check handles the method-stub too. Let me verify the test still passes, then rerun screenshots.
[tool] Rerun test after viewport_size fix
Good. But let me make the stub's `viewport_size` a property to mirror real Playwright and strengthen the test. Actually the `callable` branch covers both; the method stub is a valid "returns a dict" shape too. I'll leave it but add a note. Now rerun screenshots.
[tool] Regenerate screenshots against local docs
Screenshots regenerated. 3-replay (108975) and 4-no-safe-replay (99933) are now different sizes — they capture distinct content including the verdict. The assert_in_frame checks passed (script exited 0). Sizes are comparable to before (no new large files; all under ~145KB).

Now run the full test suite and smoke test.
[tool] Run full pytest suite after changes
359 passed (was 349; +10 new tests). Now the smoke test and check_sample to confirm nothing broke.
[tool] Run check_sample and smoke test after changes
Everything passes: pytest 359, check_sample pins the sample numbers, smoke test green. Build 16 stamps in docs/ unchanged (smoke confirms `?v=16`). Let me verify docs/index.html and other docs stamps weren't touched, confirm no app.js/index.html changes.
[tool] Check git status and index.html integrity
Note: `index.html` has a `b15` tag reference (line 217, the evidence link). The instructions say keep every stamp at `?v=16` and index.html is Session 11/12 work — that `b15` tag in index.html is pre-existing and not in my scope (my task covers judges.html's tag pinning). I must not change index.html beyond what's asked, and the instructions didn't mention index.html. I'll leave it as-is (it was b15 before this session too).

The `hook-runs.log` was modified — that's the hook script appending (scripts only append to it), which is expected. All screenshot PNGs were regenerated by the tool (the boot/mobile/etc. are re-captured each run; sizes comparable, no large files added).

Let me verify the git diff shows screenshots didn't balloon in size and confirm the 1-boot etc. are not meaningfully larger.
[tool] Check total screenshot size stays small
Total screenshots shrank slightly (789KB vs ~844KB before). No large files added. Now tick the completed tasks (108–113) since each check passed, and append the Session 13 development-log entry.
[tool] Tick tasks 108-113 as done
All six tasks 108–113 ticked. Now append the Session 13 development-log entry.
[tool] Append Session 13 entry to development log
Now clean up the scratch files in /tmp.
[tool] Delete scratch files from /tmp
My four scratch files are gone. The other `/tmp` files are from unrelated prior sessions (not created by me), so I leave them. Let me do a final verification pass: full pytest once more clean, and confirm no unintended files/large files added.
[tool] Final pytest run and file audit
All green. The three new files are intentional (test, evidence). Largest PNG is 142KB (import-bills, unchanged in nature). Done.

## Summary

Spec-first, tests-failing-first review of the judges page accessibility and hero screenshots (Session 13, Build 16). No financial logic touched; the sample numbers and every Build 16 `?v=16` stamp in `docs/` are unchanged, and Sessions 11/12 features still pass.

### Files changed
- `.kiro/specs/payday-replay/requirements.md` — added acceptance criteria 6.43–6.47 to Requirement 6 (retro interface / release).
- `.kiro/specs/payday-replay/design.md` — added a Session 13 design section (6.43–6.47).
- `.kiro/specs/payday-replay/tasks.md` — added tasks 108–113, each with `_Requirements:_` lines; all ticked after their own check passed.
- `scripts/make_judges_page.py` — exposed pure `build_html()`; `TAG` → `...-b16`; stamps favicon/fonts/sprite/PLAY link/storyboard/footer `?v=16`; each `div.tw` made a focusable `role="region"` with an `aria-label` and a `.tw:focus-visible` ring; empty `<th>` removed (all-empty header rows dropped, mixed ones filled with visually-hidden text).
- `scripts/make_screenshots.py` — new `assert_in_frame()` guard; scrolls `#result` into view before `3-replay.png` and `4-no-safe-replay.png`; exits non-zero if the verdict or REPLAY LOW tile is outside the frame.
- `docs/judges.html` — regenerated after its test passed.
- `media/screens/*.png` — refreshed (789 KB total, down from ~844 KB; no new large files).
- `evidence/development-log.md` — Session 13 entry appended.

### Tests added
`tests/test_judges_page.py` — 10 tests: focusable wrapper (tabindex+role), accessible name, visible focus ring, no empty `<th>`, `TAG` is b16, every local reference stamped `?v=16`, every this-repo GitHub link pinned to b16, and three `assert_in_frame` cases (inside passes; below-fold and off-right-edge raise). Suite: 349 → 359 passing.

### What failed first
`python3 -m pytest -q tests/test_judges_page.py` before implementation: 4 failed, 6 errored — no `build_html`, no `assert_in_frame`, `TAG` still b15. Saved to `evidence/session-13-first-run.txt`.

### Final counts
- `python3 -m pytest -q`: 359 passed.
- `python3 scripts/check_sample.py`: pins -$85.00 / -$130.00 / $65.00 / $470.00, REPLAY CLEAR.
- `python3 scripts/smoke_test.py`: passes; footer `judges.html` link still `?v=16`.
- axe on `docs/judges.html` at 390x844 and 1366x768: 0 violations each, in `evidence/judges-axe-build16.txt`.

### Could not do / assumptions
- The `kiroween-submission-2026-12-04-b16` tag does not exist yet (humans tag releases); pinning the judges page to it is a stamp/documentation change, and the b16 links will resolve only once the tag is cut.
- Remaining `?v=15`/`-b15` strings in `docs/judges.html` are the page's own words sourced from `JUDGES.md`: external `alenza.dev/payday-replay/?v=15` live-app links (not local assets the page loads) and links to the separate `payday-replay-crew` repo's own b15 tag. I was told not to edit `JUDGES.md`, and these are out of scope for "local assets" and "this-repo GitHub links"; every `payday-replay` (this repo) blob/tree link is pinned to b16.
- `docs/index.html` still carries a b15 tag in one evidence link (pre-existing, not in this session's scope); left unchanged.
- No git commit/push/tag performed. Scratch files I created in `/tmp` were deleted; the other `/tmp` files predate this session.Checking my Session 13 changes against the requirements and financial rules.
[tool] Scan my changed files for money math and optimizer use
The only "move" hit is the word "Remove" in a docstring — no optimizer or `alt_day` code. Let me map each criterion my changes touch (6.43–6.47) to its test, and check the two financial invariants hold in the money-bearing code paths.
[tool] Map criteria 6.43-6.47 to test functions
## Hook check results

### Criteria my changes touch, and their tests in `tests/`

| Criterion | What my change did | Test in `tests/` |
|---|---|---|
| **6.43** focusable table regions | `div.tw` gets `tabindex`/`role`/`aria-label`, `.tw:focus-visible` ring | `test_judges_page.py::test_every_table_wrapper_is_a_focusable_region`, `::test_every_table_wrapper_has_an_accessible_name`, `::test_table_wrappers_have_a_visible_focus_ring` |
| **6.44** no empty `<th>` | drop all-empty header rows; fill mixed with visually-hidden text | `test_judges_page.py::test_no_empty_table_header` |
| **6.45** `?v=16` local stamps + b16 tag pin | `TAG` → b16, stamp favicon/fonts/sprite/PLAY/storyboard | `test_judges_page.py::test_tag_constant_is_the_b16_tag`, `::test_every_local_reference_is_stamped_v16`, `::test_every_repo_link_is_pinned_to_b16` |
| **6.47** hero screenshots show verdict + REPLAY LOW | `assert_in_frame` guard + scroll `#result` into view | `test_judges_page.py::test_assert_in_frame_passes_when_both_boxes_are_inside`, `::...below_the_fold`, `::...off_the_right_edge` |

**6.46** (axe 0 violations at 390x844 and 1366x768) is the one criterion my work touches that has **no test under `tests/`**. It is verified by a one-off axe run saved to `evidence/judges-axe-build16.txt` (both widths, 0 violations), which is exactly how task **112** scoped it ("Run axe... save the result lines to `evidence/judges-axe-build16.txt`"), not as a pytest assertion.

This is a deliberate, consistent choice, not a gap: the whole project runs axe only through the browser-driven smoke test and ad-hoc evidence scripts, never from `pytest` (pytest here stays browser-free; the JS-touching units run through Node). Adding a pytest axe test would need Playwright + the pinned CDN inside the unit suite, which the tech steering keeps out of `pytest`. If a standing check for 6.46 is wanted, it belongs as a new assertion block in **`scripts/smoke_test.py`** under a follow-up task (it would sit naturally next to the existing `axe_state` calls, and could be added to task **112** or a new task "judges.html axe in the smoke test"). I did not add it this session because the task defined the check as the evidence file, and that passed.

### Financial rules
- **Money is integer cents / `decimal.Decimal`:** my three changed files (`make_judges_page.py`, `make_screenshots.py`, `test_judges_page.py`) contain **no money math at all** — they build HTML, drive a browser and compare pixel coordinates. The only numbers are viewport bounding-box pixels (ints from the DOM). No `float` amount, no cents arithmetic, nothing in JavaScript.
- **Optimizer only uses authorized `alt_day`:** my changes **do not touch the optimizer, engine, model or any `alt_day` logic**. The single `grep` hit was the word "Remove" in a docstring. The optimizer invariant is unchanged and still covered by `tests/test_properties.py` (properties 4–6) and `tests/test_optimizer.py`.

Nothing in the financial-correctness rules is affected by this session, and every criterion I touched except 6.46 has a `tests/` test; 6.46 is covered by evidence per task 112's own wording.
```
