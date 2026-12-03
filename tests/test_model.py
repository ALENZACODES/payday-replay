import pytest

from model import ValidationError, fmt, parse_scenario, to_cents


@pytest.mark.parametrize("raw,cents", [
    ("540", 54000), ("540.00", 54000), ("-95.5", -9550), ("$1,234.56", 123456),
    (12, 1200), ("0.01", 1), (0.1, 10),
])
def test_to_cents_exact(raw, cents):
    assert to_cents(raw) == cents


@pytest.mark.parametrize("raw", ["1.005", "abc", "", "NaN", "inf", True])
def test_to_cents_rejects(raw):
    with pytest.raises(ValueError):
        to_cents(raw)


def test_fmt():
    assert fmt(-13000) == "-$130.00"
    assert fmt(6500) == "$65.00"
    assert fmt(123456789) == "$1,234,567.89"


def test_sample_parses(sample):
    sc = parse_scenario(sample)
    assert sc.start_cents == 54000 and sc.horizon == 30 and sc.ghost_delay == 2
    assert [t.id for t in sc.flexible] == ["phones", "gear"]
    assert all(isinstance(t.cents, int) for t in sc.transactions)


def errors_for(**over):
    base = {"start_balance": "100", "horizon_days": 30, "ghost_delay_days": 0,
            "transactions": [{"id": "a", "label": "Thing", "amount": "-10", "day": 3, "kind": "fixed"}]}
    tx = over.pop("tx", None)
    if tx is not None:
        base["transactions"] = [dict(base["transactions"][0], **tx)]
    base.update(over)
    with pytest.raises(ValidationError) as e:
        parse_scenario(base)
    return " | ".join(e.value.errors)


def test_rejects_bad_days_and_horizon():
    assert "day must be between" in errors_for(tx={"day": 31})
    assert "day must be between" in errors_for(tx={"day": 0})
    assert "horizon_days" in errors_for(horizon_days=90)
    assert "ghost_delay_days" in errors_for(ghost_delay_days=6)


def test_rejects_bad_rows():
    assert "label is empty" in errors_for(tx={"label": "  "})
    assert "cannot be zero" in errors_for(tx={"amount": "0"})
    assert "kind must be" in errors_for(tx={"kind": "maybe"})
    assert "income must be a positive" in errors_for(tx={"kind": "income", "amount": "-5"})
    assert "expenses must be negative" in errors_for(tx={"amount": "5"})


def test_flexible_rules():
    assert "needs an alternative day" in errors_for(tx={"kind": "flexible"})
    assert "must differ" in errors_for(tx={"kind": "flexible", "alt_day": 3})
    assert "alternative day must be between" in errors_for(tx={"kind": "flexible", "alt_day": 40})
    # Req 4.3: flexible deposits (positive amounts) are rejected
    assert "only expenses can be flexible" in errors_for(
        tx={"kind": "flexible", "amount": "10", "alt_day": 5}
    )


def test_duplicate_ids_and_flex_cap():
    rows = [{"id": "x", "label": "A", "amount": "-1", "day": 1, "kind": "fixed"}] * 2
    with pytest.raises(ValidationError) as e:
        parse_scenario({"start_balance": "1", "transactions": rows})
    assert any("duplicate id" in m for m in e.value.errors)
    rows = [{"id": f"f{i}", "label": "F", "amount": "-1", "day": 1, "kind": "flexible", "alt_day": 2}
            for i in range(11)]
    with pytest.raises(ValidationError) as e:
        parse_scenario({"start_balance": "1", "transactions": rows})
    assert any("at most 10" in m for m in e.value.errors)


def test_all_errors_reported_at_once():
    msg = errors_for(start_balance="x", tx={"label": "", "day": 99})
    assert "Starting balance" in msg and "label is empty" in msg and "day must be" in msg
