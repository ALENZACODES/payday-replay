# Requirements Document: Headline and transport

## Introduction
The answer to "will I make it to payday" sits below the chart, and the chart is a still picture. This spec puts the answer first in one sentence, and makes REWIND and REPLAY literal with a transport bar that plays the month one day at a time. Neither changes a number: both show text the page already holds.

## Requirement 1: Answer-first headline
### Acceptance Criteria
1. WHEN a month has been analysed THE Interface SHALL show a headline card at the top of the Timeline panel holding the current verdict word for word (the text of `#verdict`) and one plain sentence under it.
2. WHILE no REPLAY result is on screen THE sentence SHALL be "Lowest point: <amount> on day <d>." using the lower of the on-time and late lows, with ", if payday is N day(s) late" appended when that low belongs to the late timeline.
3. WHILE a REPLAY result is on screen THE sentence SHALL show the change as "<lowest before> → <replay low>", followed by "with N change(s) you allowed" when the verdict is REPLAY CLEAR and by "closest option, still short" when it is NO SAFE REPLAY.
4. THE amounts in the card SHALL be copied from the score tiles (`#s-on`, `#s-ghost`, `#s-replay`), never computed or formatted in JavaScript, and SHALL carry the same colour class the tile gives them. WHEN "Month starts on" is set THE day SHALL carry its calendar date through `dayLabel`.
5. WHEN the person activates the card (click, Enter or Space) THE Interface SHALL bring the result box into view. THE card SHALL be a real button, reachable by keyboard after the Ghost Mode controls it precedes or follows in the DOM, with a visible focus ring.
6. WHEN the register is invalid or the month is not analysed THE card SHALL be hidden.
7. THE card SHALL cause no horizontal scroll at 320, 360, 375, 390, 768, 1024, 1366 and 1440 px, SHALL keep REPLAY and the stress row in the first screen wherever they are there today, and SHALL add no axe-core violation.

## Requirement 2: Transport bar
### Acceptance Criteria
1. THE Interface SHALL show a transport bar directly under the chart with five controls in this order: TO START, BACK ONE DAY, PLAY (which reads PAUSE while playing), FORWARD ONE DAY, and a day slider from 0 to the last day, followed by a readout line.
2. THE readout SHALL name the day and give that day's balance for every timeline on screen, as "Day 9: On time $470.00 · Paycheck 2 days late -$130.00 · ...", using the column names and cell text of the daily balance table for that day; for day 0 it SHALL read "Start: " and the starting balance text.
3. WHILE the playhead is before the last day THE chart SHALL show a vertical playhead line at that day and SHALL dim everything to its right; WHEN the playhead is at the last day (the resting state) THE chart SHALL look exactly as it does without the transport, with no line and no dimming.
4. WHEN PLAY is pressed THE playhead SHALL start from day 0 if it is at the last day and advance one day at a time so the whole month takes about three seconds, then stop at the last day and return PLAY to its resting label. PAUSE SHALL stop it where it is.
5. WHERE the person prefers reduced motion PLAY SHALL move the playhead to the last day at once with no animation, and nothing SHALL ever play by itself.
6. WHEN the month changes in any way (an edit, Ghost Mode, the cushion, REPLAY, REWIND, a sample) THE transport SHALL stop, return to the resting state, and take its range from the new month.
7. THE slider SHALL be a native range input labelled "Day" whose `aria-valuetext` is the readout; the buttons SHALL have text labels or `aria-label`s; the readout SHALL be announced politely when the person steps or drags and SHALL NOT be announced on every frame while playing. Every control SHALL be at least 44 px tall on phones.
8. THE transport SHALL cause no horizontal scroll at the widths in 1.7 and SHALL add no axe-core violation.

## Design notes (lane 3, session 16)
These notes record decisions made while building the two modules; they refine, never change, the criteria above.

- Both modules are additions. They read `window.__payday` (state, refresh, load, audio, isDirty) and listen for the `payday:refresh` events `docs/app.js` dispatches. Neither writes to `state`.
- No money arithmetic lives in JavaScript. Every amount a module shows is text already rendered by `docs/app.js`: the score tiles for the headline, the daily balance table rows for the transport readout. The static tests forbid `toFixed`, `toLocaleString`, `Intl.NumberFormat`, `/ 100` and `* 100` in both modules.
- "Which low is lower" is a comparison of the integer `worst` fields in `state.result.baseline`, not arithmetic, and only decides which tile's text to copy.
- The build stamp is read from each module's own URL (`new URL(import.meta.url).searchParams.get("v")`), and each module injects its own stylesheet stamped `?v=${BUILD}`.
