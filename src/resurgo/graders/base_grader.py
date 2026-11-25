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

"""The interface every grader implements.

A grader maps answers to scores in ``[0, 1]``. It takes a batch and returns one
result per input, in input order. Graders that work one item at a time implement
``_grade_one``; the base class turns any exception into a failed result for that
item, so one bad item never sinks a batch.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar

from resurgo.core.types.grade import GradeInput, GradeResult

if TYPE_CHECKING:
    from resurgo.core.configs.params.grader_params import GraderParams


@dataclass
class Score:
    """What ``_grade_one`` returns for one item."""

    value: float
    """Score in ``[0, 1]``."""

    explanation: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


class GraderError(Exception):
    """Raised when an item cannot be graded; the item gets a failed result.

    For example, an item with no reference.
    """


def clip_score(value: float) -> float:
    """Clips ``value`` to ``[0, 1]``."""
    return min(max(float(value), 0.0), 1.0)


class BaseGrader(ABC):
    """Scores answers in ``[0, 1]`` and decides whether each one passes."""

    default_pass_threshold: ClassVar[float] = 1.0
    """Pass threshold used when the config does not set one."""

    def __init__(
        self,
        grader_id: str,
        *,
        version: str = "1",
        pass_threshold: float | None = None,
    ) -> None:
        """Creates a grader.

        Args:
            grader_id: Id stored with every result.
            version: Version stored with every result.
            pass_threshold: Score at or above which an answer passes.
        """
        self.grader_id = grader_id
        self.version = str(version)
        self.pass_threshold = (
            self.default_pass_threshold if pass_threshold is None else pass_threshold
        )

    @classmethod
    def from_params(cls, params: GraderParams) -> BaseGrader:
        """Creates the grader from config; ``kwargs`` become keyword arguments."""
        return cls(
            params.id,
            version=params.version,
            pass_threshold=params.pass_threshold,
            **params.kwargs,
        )

    def grade(self, inputs: Sequence[GradeInput]) -> list[GradeResult]:
        """Grades a batch; returns one result per input, in input order."""
        return [self._grade_safely(item) for item in inputs]

    def _grade_safely(self, item: GradeInput) -> GradeResult:
        try:
            return self.result(item.item_id, self._grade_one(item))
        except Exception as e:  # noqa: BLE001 - every failure becomes a result.
            return self.failure(item.item_id, f"{type(e).__name__}: {e}")

    def _grade_one(self, item: GradeInput) -> Score:
        """Grades one item. Raise GraderError when the item cannot be graded."""
        raise NotImplementedError(
            f"{type(self).__name__} must implement _grade_one or grade."
        )

    def result(self, item_id: str, score: Score) -> GradeResult:
        """Builds a successful result, applying the pass threshold."""
        value = clip_score(score.value)
        return GradeResult(
            item_id=item_id,
            grader_id=self.grader_id,
            grader_version=self.version,
            score=value,
            passed=value >= self.pass_threshold,
            explanation=score.explanation,
            details=score.details,
        )

    def failure(self, item_id: str, error: str) -> GradeResult:
        """Builds a failed result."""
        return GradeResult(
            item_id=item_id,
            grader_id=self.grader_id,
            grader_version=self.version,
            score=0.0,
            passed=None,
            failed=True,
            error=error,
        )

    def close(self) -> None:
        """Releases resources held by the grader. Default: nothing."""


class ItemGrader(BaseGrader):
    """A grader that scores one item at a time."""

    @abstractmethod
    def _grade_one(self, item: GradeInput) -> Score:
        """Grades one item."""
