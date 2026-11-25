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

"""A grader that combines other graders by weighted mean.

The score is ``sum(weight_i * score_i) / sum(weight_i)``, so it stays in
``[0, 1]``. When a component fails on an item, the default
(``on_component_failure: fail``) fails the composite for that item, so a broken
component never silently raises or lowers scores. With ``ignore``, the failed
component is left out and the remaining weights are renormalized; the item
fails only if every component failed.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from resurgo.core.registry import register_grader
from resurgo.core.types.grade import GradeInput, GradeResult
from resurgo.exceptions import ResurgoConfigError
from resurgo.graders.base_grader import BaseGrader, Score

if TYPE_CHECKING:
    from resurgo.core.configs.params.grader_params import GraderParams

_POLICIES = ("fail", "ignore")


@register_grader("composite")
class CompositeGrader(BaseGrader):
    """Weighted mean of component graders."""

    default_pass_threshold = 0.5

    def __init__(
        self,
        grader_id: str,
        *,
        components: Sequence[tuple[BaseGrader, float]],
        version: str = "1",
        pass_threshold: float | None = None,
        on_component_failure: str = "fail",
    ) -> None:
        """Creates the grader from ``(grader, weight)`` pairs."""
        super().__init__(grader_id, version=version, pass_threshold=pass_threshold)
        if not components:
            raise ResurgoConfigError(
                f"Composite grader {grader_id!r} has no components."
            )
        if on_component_failure not in _POLICIES:
            raise ResurgoConfigError(
                f"Composite grader {grader_id!r}: on_component_failure must be one "
                f"of {list(_POLICIES)}."
            )
        self._components = list(components)
        self._policy = on_component_failure

    @classmethod
    def from_params(cls, params: GraderParams) -> BaseGrader:
        """Builds the components, then the composite."""
        from resurgo.builders.graders import build_grader

        components = [
            (build_grader(child), child.weight) for child in params.components
        ]
        return cls(
            params.id,
            components=components,
            version=params.version,
            pass_threshold=params.pass_threshold,
            **params.kwargs,
        )

    def grade(self, inputs: Sequence[GradeInput]) -> list[GradeResult]:
        """Grades with every component and combines the results per item."""
        per_component = [
            (grader, weight, grader.grade(inputs))
            for grader, weight in self._components
        ]
        combined = []
        for index, item in enumerate(inputs):
            scores: dict[str, float] = {}
            failures: dict[str, str] = {}
            total = weighted = 0.0
            for grader, weight, results in per_component:
                result = results[index]
                if result.failed:
                    failures[grader.grader_id] = result.error or "failed"
                    continue
                scores[grader.grader_id] = result.score
                total += weight
                weighted += weight * result.score
            if failures and (self._policy == "fail" or total <= 0):
                summary = "; ".join(f"{k}: {v}" for k, v in failures.items())
                combined.append(
                    self.failure(item.item_id, f"Component failed: {summary}")
                )
                continue
            details: dict[str, Any] = {"components": scores}
            if failures:
                details["failed_components"] = sorted(failures)
            combined.append(
                self.result(item.item_id, Score(weighted / total, details=details))
            )
        return combined

    def close(self) -> None:
        """Closes every component."""
        for grader, _ in self._components:
            grader.close()
