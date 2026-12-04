# Design: Headline and transport

Two small modules, `docs/headline.js` and `docs/transport.js`, each with its own stylesheet, each listening for `payday:refresh` on `document` and reading `window.__payday.state`. Neither writes to `state`.

Headline. A `<button id="headline" class="headline">` created once and inserted as the first element after `.panel-head` inside `section.play`. Which timeline is lower is decided by comparing the integer `worst` values in `state.result.baseline` (a comparison, not arithmetic); the amount text is then copied from the matching tile's `<b>`. The day comes from that timeline's `worst_day`. The number of changes is `state.result.replay.moves.length`. A REPLAY result is on screen when `state.mode === "replay"`.

Transport. A `<div id="transport">` inserted directly after `#chart`. The overlay is a second `<svg>` with the same `viewBox` as the chart's, absolutely positioned over it (`#chart` gets `position: relative` from the transport stylesheet) with `pointer-events: none`. The day-to-x mapping is the chart's own, read from the new data attributes: `x(d) = l + (d / n) * (w - l - r)`. The overlay holds one line at `x(day)` from `t` to `h - b` and one rectangle from `x(day)` to `w - r` filled with the chart background at 0.8 opacity; both are removed in the resting state. `renderChart()` replaces everything inside `#chart` on every refresh and on window resize, so the overlay is appended after the chart's own `<svg>` (which must stay the first `svg` in `#chart`, because existing checks select it) and is re-attached whenever `#chart`'s children change, with a MutationObserver that ignores its own insertion. The overlay contains no `<text>`. Readout text is read from `#daily-table`: row `day` of the body, with the header cells as names. Playing uses one timer with a period of 3000 / n milliseconds and a `data-state` attribute on `#transport` (`rest`, `playing`, `paused`) so tests can wait on it.

## Correctness properties
- T-1 (rest is invisible): in the resting state the chart's own `<svg>` markup is byte for byte what `renderChart()` produced, and the overlay has no visible child.
- T-2 (readout is the table): for every day d from 1 to n, the readout's amounts equal the text of the cells in row d of `#daily-table`, in order.
- T-3 (no arithmetic): neither module contains a division, multiplication or subtraction on a balance, and neither calls `toFixed`, `toLocaleString` or `Intl.NumberFormat`.

## Implementation notes (lane 3, session 16)

### Headline
- The card holds a `<strong class="headline-verdict">` and a `<span class="headline-sentence">`. On each `payday:refresh` with `detail.ok === true` it reads `#verdict` text for the verdict line and builds the sentence; on `detail.ok === false` it hides itself (criterion 1.6).
- The day number is rendered through `dayLabel(day, monthStartIso)` imported from `./rules.js?v=16`, so a set "Month starts on" date yields `day 9 (Dec 12)` (criterion 1.4). The month-start ISO is read from `#month-start`.
- The amount text and its colour class are copied from the chosen tile's `<b>`: `textContent` for the amount, and whichever of `pos`/`neg` the `<b>` carries is mirrored onto the sentence's amount `<span>` so the card never recolours a number itself.
- Resting (no replay): compare `baseline[0].worst` (on time) and `baseline[1].worst` (late). The lower one's tile (`#s-on` or `#s-ghost`) supplies the amount, its `worst_day` the day. The ", if payday is N day(s) late" suffix is added only when the late timeline is the lower and `ghost_delay > 0`.
- Replay on screen: left amount is the lower baseline tile's text (the "lowest before"), right amount is `#s-replay`'s text. The tail is "with N change(s) you allowed" for REPLAY CLEAR (N = `replay.moves.length`) and "closest option, still short" for NO SAFE REPLAY.
- Activating the card calls `window.__payday` via a direct `#result` `scrollIntoView`, matching the app's own reduced-motion handling, so Enter/Space/click all bring the verdict into view (criterion 1.5).
- The card sits first inside `section.play`, before `.panel-head`'s following siblings. If the smoke test finds it pushing the stress row or chart below the first screen, the card is moved to sit after the stress row instead (the lane rule's fallback). The build is arranged so this is not needed; see the session log.

### Transport
- `#transport` is inserted directly after `#chart`. It builds its own controls: five `<button>`s/`<input type=range>` plus a `role="status"` readout. The slider's `max` is `state.result.horizon` (the last day `n`); `aria-valuetext` mirrors the readout.
- The overlay `<svg>` copies the chart svg's `viewBox` and reads `data-w/h/l/r/t/b/n` to map day→x. It is re-appended by a `MutationObserver` on `#chart` whenever the chart's own svg is replaced (refresh or resize), and skips mutations it caused itself.
- Resting state = playhead at the last day: the overlay removes its line and rectangle, so the chart is byte-identical to what `renderChart()` drew (T-1).
- The readout for day d ≥ 1 reads row d of `#daily-table`'s body: the header `th` cells of the table give the timeline names and the `td` cells give the already-formatted amounts, joined as "<name> <amount>" with " · " between timelines (criterion 2.2). No value is computed; the cell `textContent` is copied verbatim.
- Day 0 has no table row, so it reads "Start: " followed by the starting balance text. The only start-balance string the page already holds is `#start-bal`'s value (the dollars the user typed, e.g. "540.00"); the readout shows "Start: $" + that value. Prefixing a currency sign is string display, not money math.
- Playing advances the slider with one `setInterval` at `3000 / n` ms. Reduced motion jumps straight to the last day. Nothing autoplays. A `payday:refresh` resets to rest and re-reads the range.
