---
inclusion: always
---
# Tech

- Python 3.12 standard library only for financial logic, in `docs/py/`.
- Pyodide pinned to 0.27.7 from the jsDelivr CDN. Do not upgrade without rerunning `scripts/smoke_test.py`.
- Plain HTML, CSS and one ES module `docs/app.js`. No frameworks, no build step.
- Tests: pytest and Hypothesis. Run `python -m pytest -q` before every commit.
- Hosting: GitHub Pages from the `docs/` folder on `main`.
