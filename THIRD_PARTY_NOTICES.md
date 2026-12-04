# Third party notices

Payday Replay's code, sprites, sound effects and music are original work by John Khan. These outside pieces are used:

| Component | Use | License |
| --- | --- | --- |
| [Pyodide 0.27.7](https://pyodide.org/) | Runs Python in the browser, loaded from jsDelivr | MPL 2.0 |
| [Press Start 2P](https://fonts.google.com/specimen/Press+Start+2P) | Heading font, bundled in `docs/fonts` | SIL Open Font License 1.1 |
| [VT323](https://fonts.google.com/specimen/VT323) | Body font, bundled in `docs/fonts` | SIL Open Font License 1.1 |
| [pdf.js](https://mozilla.github.io/pdf.js/) (`pdfjs-dist` 4.10.38) | Reads the text of a statement PDF in the browser for IMPORT BILLS. Loaded from jsDelivr only when a PDF is chosen. The file is not uploaded | Apache 2.0 |
| [tesseract.js](https://github.com/naptha/tesseract.js) 5.1.1, with Tesseract core and the English language data | Reads text from a picture of a statement in the browser for IMPORT BILLS. Loaded from jsDelivr and the tesseract.js language host only when a picture is chosen. The picture is not uploaded | Apache 2.0 |
| [pytest](https://pytest.org/) and [Hypothesis](https://hypothesis.readthedocs.io/) | Tests only | MIT and MPL 2.0 |
| [Playwright for Python](https://playwright.dev/python/) | Drives headless Chrome in `scripts/smoke_test.py`. Development only, not shipped to the site | Apache 2.0 |
| [NumPy](https://numpy.org/) | Synthesizes the chiptune score in `scripts/make_music.py`. Development only, not shipped to the site | BSD 3 Clause |
| [axe-core](https://github.com/dequelabs/axe-core) 4.9.1 | Accessibility scan injected into the page by `scripts/smoke_test.py`, fetched from cdnjs when the test runs. Not stored in this repo or shipped to the site | MPL 2.0 |

The font license texts are in `docs/fonts/OFL-PressStart2P.txt` and `docs/fonts/OFL-VT323.txt`.
