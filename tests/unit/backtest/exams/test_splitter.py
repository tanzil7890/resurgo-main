from datetime import datetime, timedelta, timezone

from resurgo.backtest.exams.splitter import assign_splits
from resurgo.core.configs.params.backtest_params import SplitParams
from resurgo.core.types import WorkRecord
from resurgo.core.types.exam import ExamSplit

START = datetime(2025, 1, 1, tzinfo=timezone.utc)


def _records(n: int, case_of=None) -> list[WorkRecord]:
    return [
        WorkRecord(
            record_id=f"R{i:03d}",
            work_spec_id="claims",
            occurred_at=START + timedelta(days=i),
            decision="approve",
            case_id=case_of(i) if case_of else None,
        )
        for i in range(n)
    ]


def _order(records, assignment):
    return [assignment.splits[r.record_id] for r in records]


def test_splits_follow_time_order_and_shares():
    records = _records(20)
    assignment = assign_splits(list(reversed(records)), SplitParams())
    splits = _order(records, assignment)
    assert splits == (
        [ExamSplit.TRAIN] * 12
        + [ExamSplit.CALIBRATION] * 2
        + [ExamSplit.OPEN] * 3
        + [ExamSplit.SEALED] * 3
    )
    assert assignment.cutoffs == {
        "calibration": START + timedelta(days=12),
        "open": START + timedelta(days=14),
        "sealed": START + timedelta(days=17),
    }


def test_cases_never_straddle_splits():
    # Records 11 and 19 share a case; it starts in train, so both go there.
    records = _records(20, case_of=lambda i: "shared" if i in (11, 19) else None)
    assignment = assign_splits(records, SplitParams())
    assert assignment.splits["R011"] == assignment.splits["R019"] == ExamSplit.TRAIN


def test_split_by_dates():
    records = _records(10)
    params = SplitParams(
        train_until="2025-01-05",
        calibration_until="2025-01-06",
        open_until="2025-01-08",
    )
    splits = _order(records, assign_splits(records, params))
    assert splits == (
        [ExamSplit.TRAIN] * 4
        + [ExamSplit.CALIBRATION]
        + [ExamSplit.OPEN] * 2
        + [ExamSplit.SEALED] * 3
    )


def test_assignment_is_deterministic_with_ties():
    records = [
        WorkRecord(
            record_id=f"R{i}",
            work_spec_id="claims",
            occurred_at=START,
            decision="approve",
        )
        for i in range(10)
    ]
    first = assign_splits(records, SplitParams()).splits
    second = assign_splits(list(reversed(records)), SplitParams()).splits
    assert first == second


def test_empty_calibration():
    records = _records(10)
    params = SplitParams(calibration_share=0.0, open_share=0.25)
    assignment = assign_splits(records, params)
    assert ExamSplit.CALIBRATION not in assignment.splits.values()
    assert "calibration" not in assignment.cutoffs
