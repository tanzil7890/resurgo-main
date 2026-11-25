# Copyright 2026 - Resurgo
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Divides records by time into the four exam splits.

Records are grouped by case, and each case is placed by the decision time of
its earliest record, so one case never straddles two splits. Cases are ordered
by that time (ties broken by case key, so the order is the same on every run)
and cut into ``train``, ``calibration``, ``open`` and ``sealed`` either by share
of records or at fixed dates.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from resurgo.core.configs.params.backtest_params import SplitParams
from resurgo.core.types.exam import ExamSplit
from resurgo.core.types.work_record import WorkRecord

SPLIT_ORDER = (
    ExamSplit.TRAIN,
    ExamSplit.CALIBRATION,
    ExamSplit.OPEN,
    ExamSplit.SEALED,
)


@dataclass
class SplitAssignment:
    """Which split each record belongs to."""

    splits: dict[str, ExamSplit] = field(default_factory=dict)
    """Record id -> split."""

    cutoffs: dict[str, datetime] = field(default_factory=dict)
    """Split name -> start time of its first case, for splits after ``train``."""


def case_key(record: WorkRecord) -> str:
    """Returns the key that groups a record with others of the same case."""
    return f"case:{record.case_id}" if record.case_id else f"record:{record.record_id}"


def assign_splits(
    records: Sequence[WorkRecord], params: SplitParams
) -> SplitAssignment:
    """Assigns every record to a split."""
    case_starts: dict[str, datetime] = {}
    case_records: dict[str, list[WorkRecord]] = {}
    for record in records:
        key = case_key(record)
        case_records.setdefault(key, []).append(record)
        start = case_starts.get(key)
        if start is None or record.occurred_at < start:
            case_starts[key] = record.occurred_at
    ordered = sorted(case_starts, key=lambda k: (case_starts[k], k))

    case_split: dict[str, ExamSplit] = {}
    if params.uses_dates:
        train_until, calibration_until, open_until = params.cutoff_dates()
        for key in ordered:
            start = case_starts[key]
            if start < train_until:
                case_split[key] = ExamSplit.TRAIN
            elif start < calibration_until:
                case_split[key] = ExamSplit.CALIBRATION
            elif start < open_until:
                case_split[key] = ExamSplit.OPEN
            else:
                case_split[key] = ExamSplit.SEALED
    else:
        total = len(records)
        shares = (
            params.train_share,
            params.calibration_share,
            params.open_share,
        )
        boundaries = []
        running = 0.0
        for share in shares:
            running += share
            boundaries.append(running * total)
        placed = 0
        for key in ordered:
            index = 0
            while index < len(boundaries) and placed >= boundaries[index] - 1e-9:
                index += 1
            case_split[key] = SPLIT_ORDER[index]
            placed += len(case_records[key])

    assignment = SplitAssignment()
    for key in ordered:
        split = case_split[key]
        for record in case_records[key]:
            assignment.splits[record.record_id] = split
        if split != ExamSplit.TRAIN and split.value not in assignment.cutoffs:
            assignment.cutoffs[split.value] = case_starts[key]
    return assignment
