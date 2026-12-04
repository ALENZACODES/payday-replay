"""Scenario types and validation for Payday Replay.

All money is stored as integer cents. Dollar input is parsed with Decimal.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

KINDS = ("income", "fixed", "flexible")
MAX_FLEXIBLE = 10
MAX_TRANSACTIONS = 200
MIN_HORIZON, MAX_HORIZON = 7, 60
MAX_GHOST_DELAY = 5
# $10,000,000.00 expressed in cents
MAX_AMOUNT_CENTS = 1_000_000_000
# The minimum cash buffer ("safety cushion") is capped at $1,000.00.
MAX_BUFFER_CENTS = 100_000

# Accepts:
#   optional leading minus, optional leading $,
#   digits with optional correct thousands grouping (1,234,567),
#   optional decimal point with 1 or 2 digits.
# Explicitly forbids scientific notation (e/E) and embedded $ or extra commas.
_AMOUNT_RE = re.compile(
    r"""
    ^
    -?           # optional sign
    \$?          # optional leading dollar sign
    (?:
        0            # bare zero …
        | [1-9]\d{0,2}(?:,\d{3})*   # correctly grouped: 1 to 3 leading digits, then groups of 3
        | \d+        # plain integer digits (no commas)
    )
    (?:\.\d{1,2})?  # optional decimal with 1 or 2 places
    $
    """,
    re.VERBOSE,
)


class ValidationError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


def to_cents(value) -> int:
    """Convert a dollar amount (str, int or Decimal) to integer cents exactly.

    Accepts: optional leading minus, optional single leading $, plain integers,
    correctly grouped thousands (1,234,567), and up to 2 decimal places.
    Rejects: scientific notation, misplaced commas, embedded $, >2 dp, >$10,000,000.
    """
    if isinstance(value, bool):
        raise ValueError("amount must be a number")
    if isinstance(value, (int, Decimal)):
        # Numeric types: convert directly, no regex check needed.
        raw = str(value)
    elif isinstance(value, float):
        raw = repr(value)
    else:
        raw = str(value).strip()
        if not _AMOUNT_RE.match(raw):
            raise ValueError(f"'{value}' is not a dollar amount")
    # Strip formatting for Decimal conversion.
    clean = raw.replace(",", "").replace("$", "")
    try:
        d = Decimal(clean)
    except InvalidOperation:
        raise ValueError(f"'{value}' is not a dollar amount") from None
    if not d.is_finite():
        raise ValueError(f"'{value}' is not a dollar amount")
    cents = d * 100
    if cents != cents.to_integral_value():
        raise ValueError(f"'{value}' has more than two decimal places")
    result = int(cents)
    if abs(result) > MAX_AMOUNT_CENTS:
        raise ValueError(
            f"'{value}' exceeds maximum allowed amount of $10,000,000.00"
        )
    return result


def fmt(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    c = abs(cents)
    return f"{sign}${c // 100:,}.{c % 100:02d}"


@dataclass(frozen=True)
class Transaction:
    id: str
    label: str
    cents: int
    day: int
    kind: str
    alt_day: int | None = None
    delayable: bool = False

    @property
    def is_outflow(self) -> bool:
        return self.cents < 0


@dataclass(frozen=True)
class Scenario:
    name: str
    start_cents: int
    horizon: int
    ghost_delay: int
    transactions: tuple = field(default_factory=tuple)
    buffer_cents: int = 0

    @property
    def flexible(self):
        return tuple(t for t in self.transactions if t.kind == "flexible")


def _parse_delayable(value, name: str, errors: list) -> bool:
    """Accept Python bool, or strings 'true'/'false'. Reject anything else."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    errors.append(f"{name}: delayable must be true or false")
    return False


def _int(value, name, errors):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        errors.append(f"{name} must be a whole number")
        return None
    try:
        return int(value)
    except ValueError:
        errors.append(f"{name} must be a whole number")
        return None


def parse_scenario(data: dict) -> Scenario:
    """Build a validated Scenario from plain JSON data. Raises ValidationError."""
    errors: list[str] = []
    if not isinstance(data, dict):
        raise ValidationError(["scenario must be an object"])

    name = str(data.get("name") or "Untitled month")[:60]
    try:
        start = to_cents(data.get("start_balance", "0"))
    except ValueError as e:
        errors.append(f"Starting balance: {e}")
        start = 0

    horizon = _int(data.get("horizon_days", 30), "Days", errors)
    if horizon is not None and not MIN_HORIZON <= horizon <= MAX_HORIZON:
        errors.append(f"Days must be between {MIN_HORIZON} and {MAX_HORIZON}")
    horizon = horizon or 30

    delay = _int(data.get("ghost_delay_days", 0), "Ghost delay", errors)
    if delay is not None and not 0 <= delay <= MAX_GHOST_DELAY:
        errors.append(f"Ghost delay must be between 0 and {MAX_GHOST_DELAY} days")
    delay = delay or 0

    # Minimum cash buffer ("safety cushion"), dollars, same grammar as start_balance.
    buffer_cents = 0
    try:
        buffer_cents = to_cents(data.get("min_buffer", "0"))
    except ValueError as e:
        errors.append(f"Safety cushion (buffer): {e}")
        buffer_cents = 0
    else:
        if not 0 <= buffer_cents <= MAX_BUFFER_CENTS:
            errors.append("Safety cushion (buffer) must be between $0.00 and $1,000.00")
            buffer_cents = 0

    raw = data.get("transactions", [])
    if not isinstance(raw, list):
        raise ValidationError(errors + ["transactions must be a list"])

    if len(raw) > MAX_TRANSACTIONS:
        errors.append(
            f"at most {MAX_TRANSACTIONS} transactions are allowed; got {len(raw)}"
        )
        raise ValidationError(errors)

    seen = set()
    txs = []
    for i, r in enumerate(raw, 1):
        # Build a human-readable prefix using the row's own label and day before
        # any validation, so error messages name the entry the user recognises.
        if isinstance(r, dict):
            _lbl = str(r.get("label") or "").strip()
            _day = r.get("day")
            if _lbl:
                where = f"{_lbl[:40]} (day {_day})" if _day not in (None, "") else _lbl[:40]
            else:
                where = f"Row {i}"
        else:
            where = f"Row {i}"
        if not isinstance(r, dict):
            errors.append(f"{where}: must be an object")
            continue
        tid = str(r.get("id") or f"t{i}")
        if tid in seen:
            errors.append(f"{where}: duplicate id '{tid}'")
        seen.add(tid)
        label = str(r.get("label") or "").strip()
        if not label:
            errors.append(f"{where}: label is empty")
        try:
            cents = to_cents(r.get("amount", ""))
        except ValueError as e:
            errors.append(f"{where}: {e}")
            cents = 0
        else:
            if cents == 0:
                errors.append(f"{where}: amount cannot be zero")
        kind = r.get("kind", "fixed")
        if kind not in KINDS:
            errors.append(f"{where}: kind must be income, fixed or flexible")
            kind = "fixed"
        if kind == "income" and cents < 0:
            errors.append(f"{where}: income must be a positive amount")
        if kind != "income" and cents > 0:
            errors.append(f"{where}: expenses must be negative amounts")
        day = _int(r.get("day"), f"{where} day", errors)
        if day is not None and not 1 <= day <= horizon:
            errors.append(f"{where}: day must be between 1 and {horizon}")
        alt = r.get("alt_day")
        if kind == "flexible":
            if cents > 0:
                errors.append(f"{where}: only expenses can be flexible")
            if alt in (None, ""):
                errors.append(f"{where}: flexible expense needs an alternative day")
                alt = None
            else:
                alt = _int(alt, f"{where} alternative day", errors)
                if alt is not None:
                    if not 1 <= alt <= horizon:
                        errors.append(f"{where}: alternative day must be between 1 and {horizon}")
                    if alt == day:
                        errors.append(f"{where}: alternative day must differ from the original day")
        else:
            alt = None
        # Parse delayable: accept bool or strings "true"/"false"; only income can be delayable.
        raw_delayable = r.get("delayable", kind == "income")
        delayable = _parse_delayable(raw_delayable, where, errors) and kind == "income"
        txs.append(Transaction(tid, label[:40], cents, day or 1, kind, alt, delayable))

    if sum(1 for t in txs if t.kind == "flexible") > MAX_FLEXIBLE:
        errors.append(f"at most {MAX_FLEXIBLE} flexible expenses are allowed")

    if errors:
        raise ValidationError(errors)
    return Scenario(name, start, horizon, delay, tuple(txs), buffer_cents)
