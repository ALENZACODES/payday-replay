import pytest

from model import ValidationError, fmt, parse_scenario, to_cents

MAX_CENTS = 1_000_000_000  # $10,000,000.00


@pytest.mark.parametrize("raw,cents", [
    ("540", 54000), ("540.00", 54000), ("-95.5", -9550), ("$1,234.56", 123456),
    (12, 1200), ("0.01", 1), ("1234567", 123456700),
    ("$1,234,567.00", 123456700), ("-$1,234,567.00", -123456700),
    ("$10000000.00", 1_000_000_000), ("-$10000000.00", -1_000_000_000),
    ("10,000,000", 1_000_000_000),
])
def test_to_cents_exact(raw, cents):
    assert to_cents(raw) == cents


@pytest.mark.parametrize("raw", ["1.005", "abc", "", "NaN", "inf", True])
def test_to_cents_rejects(raw):
    with pytest.raises(ValueError):
        to_cents(raw)


# --- Defect 2: strict parsing ---
@pytest.mark.parametrize("raw", [
    "1,2",          # misplaced comma
    "1$2",          # embedded dollar sign
    "1e100",        # scientific notation
    "1e2",          # scientific notation short form
    "1,23",         # comma but wrong grouping (not 3-digit group)
    "1,23.00",      # misplaced comma with decimals
    "1,2345",       # bad grouping
    "$1,2",         # dollar + misplaced comma
    "12,34,567",    # multiple bad groups
    "--5",          # double minus
    "1.2.3",        # two dots
    " ",            # whitespace only
    "$",            # dollar sign only
    "1234,567",     # first group not ≤3 digits
])
def test_to_cents_rejects_malformed(raw):
    with pytest.raises(ValueError, match="not a dollar amount"):
        to_cents(raw)


def test_to_cents_rejects_above_cap():
    """Single amount cap is $10,000,000.00."""
    with pytest.raises(ValueError, match="exceeds maximum"):
        to_cents("10000000.01")
    with pytest.raises(ValueError, match="exceeds maximum"):
        to_cents("-10000000.01")
    # Exactly at cap is fine.
    assert to_cents("$10,000,000.00") == 1_000_000_000


def test_parse_scenario_rejects_too_many_transactions():
    """Transaction cap is 200."""
    rows = [{"id": f"t{i}", "label": "X", "amount": "-1", "day": 1, "kind": "fixed"}
            for i in range(201)]
    with pytest.raises(ValidationError) as exc:
        parse_scenario({"start_balance": "100", "transactions": rows})
    assert any("200" in m for m in exc.value.errors)


def test_delayable_accepts_booleans():
    """delayable must be true/false (or the strings 'true'/'false')."""
    base = {"start_balance": "100", "horizon_days": 30, "ghost_delay_days": 0,
            "transactions": [{"id": "p", "label": "Pay", "amount": "100",
                              "day": 1, "kind": "income", "delayable": True}]}
    sc = parse_scenario(base)
    assert sc.transactions[0].delayable is True

    base2 = dict(base)
    base2["transactions"] = [dict(base["transactions"][0], delayable="true")]
    sc2 = parse_scenario(base2)
    assert sc2.transactions[0].delayable is True

    base3 = dict(base)
    base3["transactions"] = [dict(base["transactions"][0], delayable="false")]
    sc3 = parse_scenario(base3)
    assert sc3.transactions[0].delayable is False


def test_delayable_rejects_non_boolean():
    """delayable must reject values that are not bool or 'true'/'false'."""
    base = {"start_balance": "100", "transactions": [
        {"id": "p", "label": "Pay", "amount": "100", "day": 1, "kind": "income",
         "delayable": "yes"}]}
    with pytest.raises(ValidationError) as exc:
        parse_scenario(base)
    assert any("delayable" in m for m in exc.value.errors)


def test_start_balance_cap():
    """Starting balance cap is also $10,000,000."""
    with pytest.raises(ValidationError) as exc:
        parse_scenario({"start_balance": "10000000.01", "transactions": []})
    assert any("Starting balance" in m for m in exc.value.errors)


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
    assert "Days must be between" in errors_for(horizon_days=90)
    assert "Ghost delay must be between" in errors_for(ghost_delay_days=6)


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


def test_row_errors_name_the_entry_not_its_array_position():
    rows = [{"id": "a", "label": "Rent", "amount": "-700", "day": 9, "kind": "fixed"},
            {"id": "b", "label": "Entry 2", "amount": "0", "day": 1, "kind": "fixed"}]
    with pytest.raises(ValidationError) as e:
        parse_scenario({"start_balance": "1", "transactions": rows})
    assert any("Entry 2 (day 1)" in m for m in e.value.errors)
    assert any("amount cannot be zero" in m for m in e.value.errors)


def test_horizon_and_delay_field_names_in_errors():
    assert "Days must be between" in errors_for(horizon_days=90)
    assert "Ghost delay must be between" in errors_for(ghost_delay_days=6)
