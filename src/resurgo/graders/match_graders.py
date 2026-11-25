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

"""Graders that compare a parsed decision with the reference."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from resurgo.core.registry import register_grader
from resurgo.core.types.grade import GradeInput
from resurgo.graders.base_grader import GraderError, ItemGrader, Score
from resurgo.graders.comparison import values_equal


def _require_reference(item: GradeInput) -> Any:
    if item.reference is None:
        raise GraderError("The item has no reference to compare with.")
    return item.reference


@register_grader("exact_match")
class ExactMatchGrader(ItemGrader):
    """Scores 1 when the decision equals the reference, else 0.

    Strings compare trimmed, case-insensitively by default, with runs of
    whitespace collapsed. Other JSON values compare structurally.
    """

    def __init__(
        self,
        grader_id: str,
        *,
        version: str = "1",
        pass_threshold: float | None = None,
        case_sensitive: bool = False,
        collapse_whitespace: bool = True,
    ) -> None:
        """Creates the grader."""
        super().__init__(grader_id, version=version, pass_threshold=pass_threshold)
        self._case_sensitive = case_sensitive
        self._collapse_whitespace = collapse_whitespace

    def _grade_one(self, item: GradeInput) -> Score:
        reference = _require_reference(item)
        if item.parse_failed or item.decision is None:
            return Score(
                0.0, "The answer has no parsable decision.", {"parse_failed": True}
            )
        matched = values_equal(
            item.decision,
            reference,
            case_sensitive=self._case_sensitive,
            collapse_whitespace=self._collapse_whitespace,
        )
        return Score(1.0 if matched else 0.0, details={"matched": matched})


_MISSING = object()


@register_grader("field_match")
class FieldMatchGrader(ItemGrader):
    """Scores a JSON decision by the weighted share of fields equal to the reference.

    Fields are those listed in ``fields``, or every key of the reference. A field
    missing from the reference is skipped; one missing from the decision counts
    as a mismatch. Numbers match within the tolerances.
    """

    def __init__(
        self,
        grader_id: str,
        *,
        version: str = "1",
        pass_threshold: float | None = None,
        fields: Sequence[str] | None = None,
        weights: Mapping[str, float] | None = None,
        absolute_tolerance: float = 0.0,
        relative_tolerance: float = 0.0,
        case_sensitive: bool = False,
    ) -> None:
        """Creates the grader."""
        super().__init__(grader_id, version=version, pass_threshold=pass_threshold)
        self._fields = list(fields) if fields else None
        self._weights = dict(weights or {})
        if any(w < 0 for w in self._weights.values()):
            raise ValueError("field_match weights cannot be negative.")
        self._absolute_tolerance = absolute_tolerance
        self._relative_tolerance = relative_tolerance
        self._case_sensitive = case_sensitive

    def _grade_one(self, item: GradeInput) -> Score:
        reference = _require_reference(item)
        if not isinstance(reference, Mapping):
            raise GraderError("field_match needs a JSON object reference.")
        if item.parse_failed or not isinstance(item.decision, Mapping):
            return Score(
                0.0, "The answer has no parsable JSON object.", {"parse_failed": True}
            )
        decision = item.decision
        names = self._fields or sorted(reference)
        matches: dict[str, bool] = {}
        total = matched = 0.0
        for name in names:
            if name not in reference:
                continue
            weight = float(self._weights.get(name, 1.0))
            actual = decision.get(name, _MISSING)
            ok = actual is not _MISSING and values_equal(
                actual,
                reference[name],
                case_sensitive=self._case_sensitive,
                absolute_tolerance=self._absolute_tolerance,
                relative_tolerance=self._relative_tolerance,
            )
            matches[name] = ok
            total += weight
            matched += weight if ok else 0.0
        if total <= 0:
            raise GraderError("No reference field could be compared.")
        return Score(matched / total, details={"fields": matches})
