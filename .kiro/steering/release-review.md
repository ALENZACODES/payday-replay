---
inclusion: manual
---
# Release review

Before tagging a release:
1. `python -m pytest -q` passes.
2. `python scripts/smoke_test.py` passes against the local site.
3. The sample scenario shows on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00.
4. Every link in README.md and KIRO.md returns 200.
5. The live Pages URL loads and finishes the boot screen.
