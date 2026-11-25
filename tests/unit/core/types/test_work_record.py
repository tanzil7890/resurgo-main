from datetime import datetime, timezone
from typing import Any

import pydantic
import pytest

from resurgo.core.types import RecordedToolCall, WorkRecord

UTC = timezone.utc


def _record(**overrides) -> WorkRecord:
    values: dict[str, Any] = dict(
        record_id="R1",
        work_spec_id="claims",
        occurred_at=datetime(2025, 3, 1, 9, 30, tzinfo=UTC),
        inputs={"text": "Hail damage", "amount": 1200},
        decision="approve",
        outcome={"appeal": "upheld"},
        outcome_at=datetime(2025, 3, 20, tzinfo=UTC),
        worker_id="w_abc",
        case_id="c_def",
        strata={"region": "north"},
        tool_calls=[RecordedToolCall(tool_name="policy_lookup", arguments={"id": 7})],
    )
    values.update(overrides)
    return WorkRecord(**values)


def test_round_trip_preserves_every_field():
    record = _record()
    restored = WorkRecord.from_json(record.to_json())
    assert restored == record
    assert restored.occurred_at.tzinfo is not None


def test_unknown_keys_survive_a_round_trip():
    data = _record().model_dump(mode="json")
    data["added_in_a_later_version"] = {"x": 1}
    restored = WorkRecord.model_validate(data)
    assert WorkRecord.from_json(restored.to_json()).model_extra == {
        "added_in_a_later_version": {"x": 1}
    }


def test_defaults():
    record = WorkRecord(
        record_id="R1",
        work_spec_id="claims",
        occurred_at=datetime(2025, 1, 1, tzinfo=UTC),
    )
    assert record.schema_version == 1
    assert record.inputs == {} and record.outcome is None and record.tool_calls == []


@pytest.mark.parametrize("field", ["occurred_at", "outcome_at"])
def test_naive_timestamps_are_rejected(field):
    with pytest.raises(pydantic.ValidationError, match="timezone-aware"):
        _record(**{field: datetime(2025, 1, 1)})


def test_naive_tool_call_time_is_rejected():
    with pytest.raises(pydantic.ValidationError, match="timezone-aware"):
        RecordedToolCall(tool_name="t", called_at=datetime(2025, 1, 1))


@pytest.mark.parametrize("field", ["record_id", "work_spec_id"])
def test_empty_identifiers_are_rejected(field):
    with pytest.raises(pydantic.ValidationError):
        _record(**{field: "  "})


def test_content_hash_ignores_key_order_but_not_values():
    first = _record(inputs={"a": 1, "b": 2})
    second = _record(inputs={"b": 2, "a": 1})
    assert first.content_hash() == second.content_hash()
    assert first.content_hash() != _record(inputs={"a": 1, "b": 3}).content_hash()


def test_non_json_values_are_rejected():
    with pytest.raises(pydantic.ValidationError):
        _record(inputs={"blob": object()})
