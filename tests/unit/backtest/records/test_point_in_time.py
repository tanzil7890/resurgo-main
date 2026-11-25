from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from resurgo.backtest.records.point_in_time import (
    DROP_LATE,
    DROP_UNKNOWN_AVAILABILITY,
    DROP_UNPARSABLE_AVAILABILITY,
    TimestampParseError,
    filter_inputs,
    parse_timestamp,
)

UTC = timezone.utc
NEW_YORK = ZoneInfo("America/New_York")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2025-03-01T10:00:00Z", datetime(2025, 3, 1, 10, tzinfo=UTC)),
        ("2025-03-01T10:00:00+02:00", datetime(2025, 3, 1, 8, tzinfo=UTC)),
        ("2025-03-01 10:00", datetime(2025, 3, 1, 10, tzinfo=UTC)),
        ("2025-03-01", datetime(2025, 3, 1, tzinfo=UTC)),
        ("March 1, 2025 10:00", datetime(2025, 3, 1, 10, tzinfo=UTC)),
        (1740823200, datetime(2025, 3, 1, 10, tzinfo=UTC)),
        (1740823200000, datetime(2025, 3, 1, 10, tzinfo=UTC)),
        (datetime(2025, 3, 1, 10), datetime(2025, 3, 1, 10, tzinfo=UTC)),
        (date(2025, 3, 1), datetime(2025, 3, 1, tzinfo=UTC)),
    ],
)
def test_parse_timestamp_returns_utc(value, expected):
    assert parse_timestamp(value, tz=UTC) == expected


def test_naive_times_use_the_configured_zone():
    parsed = parse_timestamp("2025-01-15 09:00", tz=NEW_YORK)
    assert parsed == datetime(2025, 1, 15, 14, tzinfo=UTC)


def test_time_format():
    parsed = parse_timestamp("15/01/2025 09:00", tz=UTC, time_format="%d/%m/%Y %H:%M")
    assert parsed == datetime(2025, 1, 15, 9, tzinfo=UTC)
    with pytest.raises(TimestampParseError, match="does not match"):
        parse_timestamp("2025-01-15", tz=UTC, time_format="%d/%m/%Y")


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_values_return_none(value):
    assert parse_timestamp(value, tz=UTC) is None


@pytest.mark.parametrize("value", ["not a date", True, [2025], "2025-13-45"])
def test_unparsable_values_raise(value):
    with pytest.raises(TimestampParseError):
        parse_timestamp(value, tz=UTC)


DECISION = datetime(2025, 3, 1, 12, tzinfo=UTC)


def _filter(row, available_at):
    return filter_inputs(
        row,
        input_fields=["text", "notes", "score"],
        available_at_fields=available_at,
        decision_time=DECISION,
        tz=UTC,
    )


def test_inputs_known_in_time_are_kept():
    row = {"text": "t", "notes": "n", "notes_at": "2025-03-01T11:59:00Z", "score": 3}
    result = _filter(row, {"notes": "notes_at"})
    assert result.inputs == {"text": "t", "notes": "n", "score": 3}
    assert result.dropped == {}


def test_input_known_exactly_at_decision_time_is_kept():
    row = {"text": "t", "notes": "n", "notes_at": DECISION.isoformat()}
    assert _filter(row, {"notes": "notes_at"}).dropped == {}


@pytest.mark.parametrize(
    ("availability", "reason"),
    [
        ((DECISION + timedelta(seconds=1)).isoformat(), DROP_LATE),
        (None, DROP_UNKNOWN_AVAILABILITY),
        ("garbage", DROP_UNPARSABLE_AVAILABILITY),
    ],
)
def test_inputs_not_provably_known_are_dropped(availability, reason):
    row = {"text": "t", "notes": "secret later info", "notes_at": availability}
    result = _filter(row, {"notes": "notes_at"})
    assert result.inputs["notes"] is None
    assert result.inputs["text"] == "t"
    assert result.dropped == {"notes": reason}


def test_missing_input_value_is_not_counted_as_dropped():
    row = {"text": "t", "notes": None, "notes_at": None}
    assert _filter(row, {"notes": "notes_at"}).dropped == {}


def test_only_input_fields_are_returned():
    row = {"text": "t", "decision": "approve", "outcome": "upheld"}
    assert set(_filter(row, {}).inputs) == {"text", "notes", "score"}
