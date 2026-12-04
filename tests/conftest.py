import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "py"))

import pytest  # noqa: E402


@pytest.fixture
def sample():
    return json.loads((ROOT / "docs" / "sample.json").read_text())


@pytest.fixture
def engine_mods():
    import engine
    import model
    return model, engine
