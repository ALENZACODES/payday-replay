import json

from api import analyze, run


def test_run_sample(sample):
    out = json.loads(run(json.dumps(sample)))
    assert out["ok"] and out["verdict"] == "REPLAY CLEAR"
    assert out["worst_before"] == -13000
    assert out["message"] == "2 authorized changes lift the worst balance from -$130.00 to $65.00."


def test_run_bad_json_and_bad_data():
    assert json.loads(run("{nope"))["errors"] == ["Save file is not valid JSON"]
    out = json.loads(run(json.dumps({"start_balance": "x"})))
    assert out["ok"] is False and out["errors"]


def test_clear_and_no_safe_verdicts():
    clear = analyze({"start_balance": "100", "transactions": [
        {"id": "a", "label": "A", "amount": "-5", "day": 3, "kind": "fixed"}]})
    assert clear["verdict"] == "CLEAR"
    bad = analyze({"start_balance": "0", "transactions": [
        {"id": "a", "label": "A", "amount": "-5", "day": 3, "kind": "fixed"}]})
    assert bad["verdict"] == "NO SAFE REPLAY" and "-$5.00" in bad["message"]
