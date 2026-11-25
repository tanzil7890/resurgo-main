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

"""How far a grader agrees with expert judgments.

Experts label a sample of items as acceptable or not; the grader's pass
decisions on the same items are compared with those labels. The result gives
plain accuracy and Cohen's kappa, which corrects for the agreement expected by
chance and is the usual measure of agreement between two raters.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import pydantic

from resurgo.core.types.grade import GradeResult


class CalibrationResult(pydantic.BaseModel):
    """Agreement between a grader's pass decisions and expert labels."""

    grader_id: str | None = None
    compared: int = 0
    """Items with both a usable grade and an expert label."""
    missing_labels: int = 0
    """Graded items without an expert label."""
    failed_grades: int = 0
    """Labelled items the grader failed on."""
    true_positive: int = 0
    """Grader passed, expert accepted."""
    false_positive: int = 0
    """Grader passed, expert rejected."""
    true_negative: int = 0
    """Grader failed the answer, expert rejected."""
    false_negative: int = 0
    """Grader failed the answer, expert accepted."""
    accuracy: float | None = None
    cohen_kappa: float | None = None
    """None when kappa is undefined, such as when both raters always agree on a
    single label."""


def cohen_kappa(tp: int, fp: int, tn: int, fn: int) -> float | None:
    """Returns Cohen's kappa for two binary raters, or None when undefined."""
    total = tp + fp + tn + fn
    if total == 0:
        return None
    observed = (tp + tn) / total
    grader_yes = (tp + fp) / total
    expert_yes = (tp + fn) / total
    expected = grader_yes * expert_yes + (1 - grader_yes) * (1 - expert_yes)
    if expected >= 1.0:
        return None
    return (observed - expected) / (1 - expected)


def calibrate(
    results: Sequence[GradeResult], expert_labels: Mapping[str, bool]
) -> CalibrationResult:
    """Compares grades with expert labels keyed by item id.

    Args:
        results: Grades from one grader.
        expert_labels: Item id -> whether the expert accepted the answer.

    Returns:
        The agreement statistics.
    """
    outcome = CalibrationResult(grader_id=results[0].grader_id if results else None)
    for result in results:
        if result.item_id not in expert_labels:
            outcome.missing_labels += 1
            continue
        if result.failed or result.passed is None:
            outcome.failed_grades += 1
            continue
        expert = bool(expert_labels[result.item_id])
        if result.passed and expert:
            outcome.true_positive += 1
        elif result.passed:
            outcome.false_positive += 1
        elif expert:
            outcome.false_negative += 1
        else:
            outcome.true_negative += 1
    tp, fp = outcome.true_positive, outcome.false_positive
    tn, fn = outcome.true_negative, outcome.false_negative
    outcome.compared = tp + fp + tn + fn
    if outcome.compared:
        outcome.accuracy = (tp + tn) / outcome.compared
    outcome.cohen_kappa = cohen_kappa(tp, fp, tn, fn)
    return outcome
