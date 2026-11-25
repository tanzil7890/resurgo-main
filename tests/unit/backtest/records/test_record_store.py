from datetime import datetime, timezone

import pytest

from resurgo.backtest.records.record_store import RecordStore, RecordStoreError
from resurgo.core.types import WorkRecord


def _record(index: int, decision: str = "approve", spec: str = "claims") -> WorkRecord:
    return WorkRecord(
        record_id=f"R{index}",
        work_spec_id=spec,
        occurred_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        inputs={"text": "x" * 50},
        decision=decision,
    )


def test_append_is_idempotent_by_id(workspace):
    store = RecordStore(workspace, "claims")
    first = store.append([_record(1), _record(2)])
    assert (first.written, first.already_present, first.changed) == (2, 0, [])
    second = store.append([_record(1), _record(2), _record(3)])
    assert (second.written, second.already_present) == (1, 2)
    assert [r.record_id for r in store.iter_records()] == ["R1", "R2", "R3"]


def test_changed_records_are_reported_not_overwritten(workspace):
    store = RecordStore(workspace, "claims")
    store.append([_record(1)])
    result = store.append([_record(1, decision="deny")])
    assert result.written == 0 and result.changed == ["R1"]
    assert next(store.iter_records()).decision == "approve"


def test_duplicate_ids_within_one_append_keep_the_first(workspace):
    store = RecordStore(workspace, "claims")
    result = store.append([_record(1), _record(1, decision="deny")])
    assert result.written == 1 and result.changed == ["R1"]


def test_rejects_records_of_another_work_spec(workspace):
    with pytest.raises(ValueError, match="belongs to work spec"):
        RecordStore(workspace, "claims").append([_record(1, spec="other")])


def test_rolls_over_to_new_part_files(workspace):
    store = RecordStore(workspace, "claims", max_part_bytes=400)
    store.append([_record(i) for i in range(6)])
    store.append([_record(i) for i in range(6, 9)])
    assert len(store.part_files()) > 2
    assert store.count() == 9
    assert [p.name for p in store.part_files()][0] == "part-0001.jsonl"


def test_incomplete_last_line_is_skipped(workspace, caplog):
    store = RecordStore(workspace, "claims")
    store.append([_record(1)])
    with store.part_files()[0].open("a") as handle:
        handle.write('{"record_id": "R2", "work_sp')
    assert [r.record_id for r in store.iter_records()] == ["R1"]
    assert "incomplete last line" in caplog.text


def test_corrupt_line_in_the_middle_raises(workspace):
    store = RecordStore(workspace, "claims")
    store.append([_record(1)])
    part = store.part_files()[0]
    part.write_text("garbage\n" + part.read_text())
    with pytest.raises(RecordStoreError, match=":1 is not a valid work record"):
        list(store.iter_records())


def test_empty_store(workspace):
    store = RecordStore(workspace, "claims")
    assert store.part_files() == [] and store.count() == 0
