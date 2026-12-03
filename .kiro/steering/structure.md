---
inclusion: always
---
# Structure

- `docs/py/model.py` scenario types and validation
- `docs/py/engine.py` simulation
- `docs/py/optimizer.py` replay search
- `docs/py/api.py` JSON boundary used by the browser
- `docs/app.js` interface only, never money math
- `tests/` one test file per module plus `test_properties.py`
- `scripts/` hook script, smoke test, asset and video tools
- `evidence/` Kiro session transcripts and notes, plus `hook-runs.log`, which only scripts append to
