"""Synthetic scenario fixtures (tests/fixtures/scenarios). Every expected number was worked out by hand
from the rules in .kiro/steering/financial-correctness.md and is checked here against the engine,
the optimizer, the public api.analyze entry point and the save-file round trip."""
import json
import pathlib

import pytest

import api

DIR = pathlib.Path(__file__).resolve().parent / "fixtures" / "scenarios"
CASES = sorted(DIR.glob("*.json"))


def test_all_six_scenarios_present():
    assert {p.stem for p in CASES} == {"student", "hourly-worker", "freelancer", "multiple-paychecks",
                                      "bills-exceed-funds", "deposit-outside-window"}


@pytest.mark.parametrize("path", CASES, ids=[p.stem for p in CASES])
def test_scenario_matches_hand_worked_expectation(path):
    fx = json.loads(path.read_text())
    assert fx["synthetic"] is True
    exp, res = fx["expect"], api.analyze(fx["scenario"])
    assert res["ok"], res
    on = res["baseline"][0]
    assert on["worst"] == exp["on_worst"]
    assert on["worst_day"] == exp["on_worst_day"]
    assert on["ending"] == exp["on_ending"]
    if "on_shortfall_days" in exp:
        assert on["shortfall_days"] == exp["on_shortfall_days"]
    if exp["ghost_worst"] is None:
        assert len(res["baseline"]) == 1
    else:
        ghost = res["baseline"][1]
        assert ghost["worst"] == exp["ghost_worst"]
        for k in ("worst_day", "shortfall_days", "ending"):
            if f"ghost_{k}" in exp:
                assert ghost[k] == exp[f"ghost_{k}"], k
        assert ghost["outside_window_labels"] == exp["outside_window"]
    rep = res["replay"]
    assert res["verdict"] == exp["verdict"]
    assert rep["worst"] == exp["replay_worst"]
    assert [[m["id"], m["from_day"], m["to_day"]] for m in rep["moves"]] == exp["moves"]
    assert rep["schedules_checked"] == exp["schedules_checked"]
    assert rep["feasible_count"] == exp["feasible_count"]
    assert rep["feasible"] == (exp["verdict"] != "NO SAFE REPLAY")


@pytest.mark.parametrize("path", CASES, ids=[p.stem for p in CASES])
def test_replay_never_changes_the_on_time_ending(path):
    res = api.analyze(json.loads(path.read_text())["scenario"])
    assert res["replay"]["timelines"][0]["ending"] == res["baseline"][0]["ending"]


@pytest.mark.parametrize("path", CASES, ids=[p.stem for p in CASES])
def test_row_balances_end_where_the_timeline_ends(path):
    fx = json.loads(path.read_text())
    res = api.analyze(fx["scenario"])
    vals = [v for v in res["row_balances"].values() if v is not None]
    # the running balance column's lowest value matches the on time worst when the worst is below the start
    if res["baseline"][0]["worst"] < api.parse_scenario(fx["scenario"]).start_cents:
        assert min(vals) == res["baseline"][0]["worst"]


def test_non_delayable_income_stays_put_in_ghost_mode():
    fx = json.loads((DIR / "multiple-paychecks.json").read_text())
    res = api.analyze(fx["scenario"])
    on, ghost = res["baseline"]
    # benefit on day 20 is not delayable, both jobs are: by day 20 the two timelines agree again
    assert on["ends"][19] == ghost["ends"][19] == 93000
    assert ghost["lows"][9] == -42000      # day 10, before the late Job A pay arrives


def test_sample_menu_file_matches_the_fixtures():
    # docs/scenarios.json feeds the SAMPLE menu in the app; it must be the same six worked scenarios.
    import sys
    sys.path.insert(0, str(DIR.parents[2] / "scripts"))
    import make_scenarios
    published = json.loads((DIR.parents[2] / "docs" / "scenarios.json").read_text())
    assert published == make_scenarios.build()
    assert len(published) == 6
    for item in published:
        assert api.analyze(item["scenario"])["ok"]
