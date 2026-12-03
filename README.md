# Payday Replay

**Life has no reset button. Your budget can.**

Payday Replay brings back the electronic check register from the 1980s and gives it a new job. The old register told you where your money went. This one lets you play through the next 30 days before they happen, see the exact day you run short, test what happens if your paycheck is late, and get the smallest change that fixes it.

**Play it:** https://alenzacodes.github.io/payday-replay/

Kiroween 2026 entry, Resurrection category.

![Payday Replay after a replay: the worst balance goes from -$130 to $65](media/still-2-replay.png)

## The problem

You can have enough money for the month and still be short before payday. A student with $540, a $600 paycheck on day 8 and a normal week of bills ends the month with $470. That looks fine. But on day 7 the balance hits -$85, and if the paycheck lands two days late it hits -$130.

Most budgeting tools look at how much you spend. Payday Replay looks at when money arrives and when it leaves.

## What it does

1. **Check register.** Enter a starting balance and your entries: paychecks, fixed bills and flexible purchases. A flexible purchase gets one other day you would accept instead.
2. **Timeline.** A stepped pixel chart shows your balance every day. Bills post before deposits on the same day, so the chart never hides a morning shortfall.
3. **Ghost Mode.** Pick a delay of 1 to 5 days. A ghost timeline replays the month with every paycheck that late.
4. **Replay.** Python checks every schedule you allowed (2 to the power of the number of flexible purchases, up to 1,024) against both timelines. It returns the fewest changes that keep every timeline at or above zero. Ties go to the higher worst balance, then the fewest days moved. If nothing works, it says so and shows the closest option.
5. **Save files.** Download your month as a JSON save file and load it later, like a game save. You can also keep a save slot in your browser if you switch it on.

With the sample month, Replay checks 4 schedules and moves the headphones from day 3 to day 11 and the equipment from day 5 to day 12. The worst balance goes from -$130 to $65 in the ghost timeline, and the month still ends at $470. No extra income, no borrowing, nothing deleted.

## Why it looks like this

The look is a made up home finance cartridge from the 8 and 16 bit era: hard pixel edges, a small fixed palette, chunky score cards, a boot screen, Rewind and Replay buttons and optional chiptune sound effects. Every sprite is original and drawn from a character grid in `scripts/make_assets.py`. There are no console names, logos or characters anywhere.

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

## Tests

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

There are 40 tests. They cover cent parsing, every validation rule, same day posting order, Ghost Mode, the sample month numbers and the optimizer ranking. The property tests generate 250 random months and check the optimizer against a separate brute force oracle: money is never created or lost, only flexible purchases move, they only move to the day you allowed, a plan marked safe really is safe, and no safer plan with fewer changes exists.

A real browser check lives in `scripts/smoke_test.py`. It boots the site in headless Chrome, runs the sample month, presses Replay and checks the numbers on screen. It needs `pip install playwright` and a Chrome or Chromium install.

## Built with Kiro

The `.kiro` folder holds the spec, steering and hooks this project was built from. See [KIRO.md](KIRO.md) for how they shaped the work.

## Limits

This is a simple daily model. It does not know about bank fees, interest, pending holds or how your bank orders same day items. Each flexible purchase gets one other day, which keeps the search exact and the advice easy to follow.

## License

MIT. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Made by John Khan in Toronto, Ontario.
