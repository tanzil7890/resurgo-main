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

"""A grader backed by a registered reward function.

Reward functions are the scorers used for reinforcement learning, such as
``sql_execution_match``, which runs a predicted and a gold query and compares
their results. Wrapping one as a grader lets the same check score a backtest.
The function receives the answer's raw text as ``solution_str`` and the
reference as ``ground_truth``, with the verl signature
``(data_source, solution_str, ground_truth, extra_info, **kwargs)``.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping
from typing import Any

from resurgo.core.registry import REGISTRY, register_grader
from resurgo.core.types.grade import GradeInput
from resurgo.exceptions import ResurgoConfigError
from resurgo.graders.base_grader import GraderError, ItemGrader, Score


def _deep_merge(base: Mapping[str, Any], override: Mapping[str, Any]) -> dict:
    merged = copy.deepcopy(dict(base))
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), Mapping):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def resolve_reward_function(name: str):
    """Returns the registered reward function ``name``.

    Raises:
        ResurgoConfigError: If no reward function has that name.
    """
    # Importing the package registers the built-in reward functions.
    import resurgo.datasets.grpo.rewards  # noqa: F401
    from resurgo.core.registry import RegistryType

    function = REGISTRY.get_reward_function(name)
    if function is None:
        known = sorted(REGISTRY.get_all(RegistryType.REWARD_FUNCTION))
        raise ResurgoConfigError(
            f"Reward function {name!r} is not registered. Known: {known}."
        )
    return function


@register_grader("reward_function")
class RewardFunctionGrader(ItemGrader):
    """Scores answers with a registered reward function."""

    def __init__(
        self,
        grader_id: str,
        *,
        version: str = "1",
        pass_threshold: float | None = None,
        function: str = "",
        function_kwargs: Mapping[str, Any] | None = None,
        extra_info: Mapping[str, Any] | None = None,
        data_source: str = "backtest",
        score_min: float = 0.0,
        score_max: float = 1.0,
    ) -> None:
        """Creates the grader.

        Args:
            grader_id: Id of the grader.
            version: Version of the grader settings.
            pass_threshold: Score at or above which an answer passes.
            function: Registry name of the reward function.
            function_kwargs: Extra keyword arguments for the function.
            extra_info: ``extra_info`` passed to every call, merged with the
                item's ``metadata["extra_info"]`` (the item wins).
            data_source: ``data_source`` passed to every call.
            score_min: Function output that maps to score 0.
            score_max: Function output that maps to score 1.
        """
        super().__init__(grader_id, version=version, pass_threshold=pass_threshold)
        if not function:
            raise ResurgoConfigError(
                f"Grader {grader_id!r}: kwargs.function must name a reward function."
            )
        if not score_max > score_min:
            raise ResurgoConfigError(
                f"Grader {grader_id!r}: score_max must be greater than score_min."
            )
        self.function_name = function
        self._function = resolve_reward_function(function)
        self._function_kwargs = dict(function_kwargs or {})
        self._extra_info = dict(extra_info or {})
        self._data_source = data_source
        self._score_min = score_min
        self._score_max = score_max

    def _grade_one(self, item: GradeInput) -> Score:
        if item.reference is None:
            raise GraderError("The item has no reference to compare with.")
        item_extra = item.metadata.get("extra_info")
        extra_info = (
            _deep_merge(self._extra_info, item_extra)
            if isinstance(item_extra, Mapping)
            else copy.deepcopy(self._extra_info)
        )
        output = self._function(
            data_source=self._data_source,
            solution_str=item.response_text(),
            ground_truth=item.reference,
            extra_info=extra_info,
            **self._function_kwargs,
        )
        details: dict[str, Any] = {}
        if isinstance(output, Mapping):
            if "score" not in output:
                raise GraderError(
                    f"Reward function {self.function_name!r} returned a mapping "
                    "without 'score'."
                )
            details = {k: v for k, v in output.items() if k != "score"}
            output = output["score"]
        if isinstance(output, bool) or not isinstance(output, int | float):
            raise GraderError(
                f"Reward function {self.function_name!r} returned "
                f"{type(output).__name__}, not a number."
            )
        if math.isnan(output):
            raise GraderError(f"Reward function {self.function_name!r} returned NaN.")
        details["raw_score"] = float(output)
        scaled = (float(output) - self._score_min) / (self._score_max - self._score_min)
        return Score(scaled, details=details)
