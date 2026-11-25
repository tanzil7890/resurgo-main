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

"""A grader backed by a Resurgo judge (simple, rubric or rule-based).

The judge's prompt placeholders are filled from each item. By default a
placeholder is filled by name: ``request``, ``question`` or ``prompt`` get the
first user message; ``response`` or ``answer`` get the final answer;
``reference`` or ``expected`` get the reference; ``conversation`` or
``trajectory`` get the whole transcript, tool calls included. ``input_fields``
maps placeholders to other sources explicitly.

The score is the rubric judge's aggregate score when there is one, else the
judgment field: a boolean scores 1 or 0, and a number is divided by
``score_scale``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from resurgo.core.registry import register_grader
from resurgo.core.types.grade import GradeInput, GradeResult
from resurgo.exceptions import ResurgoConfigError
from resurgo.graders.base_grader import BaseGrader, GraderError, Score
from resurgo.graders.trajectory_rendering import (
    DEFAULT_MAX_CHARS,
    final_response,
    first_user_message,
    render_trajectory,
    system_prompt,
)

# Sources a placeholder can be filled from, besides ``metadata.<key>``.
SOURCES = (
    "first_user_message",
    "final_response",
    "system_prompt",
    "reference",
    "decision",
    "trajectory",
    "item_id",
)

_DEFAULT_SOURCES = {
    "request": "first_user_message",
    "question": "first_user_message",
    "prompt": "first_user_message",
    "input": "first_user_message",
    "response": "final_response",
    "answer": "final_response",
    "output": "final_response",
    "completion": "final_response",
    "reference": "reference",
    "reference_answer": "reference",
    "expected": "reference",
    "expected_answer": "reference",
    "ground_truth": "reference",
    "conversation": "trajectory",
    "trajectory": "trajectory",
    "transcript": "trajectory",
    "system": "system_prompt",
    "instructions": "system_prompt",
}


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _create_judge(judge_config: str | Any) -> Any:
    from resurgo.core.configs.judge_config import JudgeConfig
    from resurgo.judges.rubric_judge import RubricJudge
    from resurgo.judges.rule_based_judge import RuleBasedJudge
    from resurgo.judges.simple_judge import SimpleJudge

    config = (
        JudgeConfig.from_path(judge_config)
        if isinstance(judge_config, str)
        else judge_config
    )
    if config.rule_judge_params is not None and config.rubric_judge_params is not None:
        raise ResurgoConfigError(
            "A judge config cannot set both rule_judge_params and rubric_judge_params."
        )
    if config.rule_judge_params is not None:
        return RuleBasedJudge(config)
    if config.rubric_judge_params is not None:
        return RubricJudge(config)
    return SimpleJudge(config)


@register_grader("judge")
class JudgeGrader(BaseGrader):
    """Scores answers with a judge model or judge rules."""

    default_pass_threshold = 0.5

    def __init__(
        self,
        grader_id: str,
        *,
        version: str = "1",
        pass_threshold: float | None = None,
        judge_config: str | Any | None = None,
        judge: Any | None = None,
        input_fields: Mapping[str, str] | None = None,
        score_field: str = "judgment",
        score_scale: float | None = None,
        max_chars: int = DEFAULT_MAX_CHARS,
    ) -> None:
        """Creates the grader.

        Args:
            grader_id: Id of the grader.
            version: Version of the grader settings.
            pass_threshold: Score at or above which an answer passes.
            judge_config: Path or name of a judge config, or a JudgeConfig.
            judge: A ready judge object; used instead of ``judge_config``.
            input_fields: Placeholder -> source. Sources are listed in SOURCES,
                or ``metadata.<key>``.
            score_field: Judge output field holding the judgment.
            score_scale: Divisor for numeric judgments, such as 10 for a 0-10
                scale. Needed unless judgments are already in [0, 1].
            max_chars: Length limit of rendered transcripts.
        """
        super().__init__(grader_id, version=version, pass_threshold=pass_threshold)
        if judge is None:
            if judge_config is None:
                raise ResurgoConfigError(
                    f"Grader {grader_id!r}: set kwargs.judge_config to a judge config."
                )
            judge = _create_judge(judge_config)
        self._judge: Any = judge
        self._score_field = score_field
        if score_scale is not None and score_scale <= 0:
            raise ResurgoConfigError(f"Grader {grader_id!r}: score_scale must be > 0.")
        self._score_scale = score_scale
        self._max_chars = max_chars
        placeholders = getattr(judge, "prompt_template_placeholders", None)
        template = getattr(judge, "prompt_template", None)
        if not placeholders and isinstance(template, str):
            import string

            placeholders = {
                name for _, name, _, _ in string.Formatter().parse(template) if name
            }
        self._sources = self._resolve_sources(
            set(placeholders) if placeholders else set(), dict(input_fields or {})
        )

    def _resolve_sources(
        self, placeholders: set[str], explicit: dict[str, str]
    ) -> dict[str, str]:
        for name, source in explicit.items():
            if source not in SOURCES and not source.startswith("metadata."):
                raise ResurgoConfigError(
                    f"Grader {self.grader_id!r}: unknown source {source!r} for "
                    f"placeholder {name!r}. Sources: {list(SOURCES)} or metadata.<key>."
                )
        sources = dict(explicit)
        for name in placeholders - set(explicit):
            default = _DEFAULT_SOURCES.get(name)
            if default is None:
                raise ResurgoConfigError(
                    f"Grader {self.grader_id!r}: the judge prompt uses "
                    f"{{{name}}}, which has no default source. Map it in "
                    "kwargs.input_fields."
                )
            sources[name] = default
        return sources

    def _value(self, item: GradeInput, source: str) -> str:
        conversation = item.conversation
        if source == "first_user_message":
            return first_user_message(conversation)
        if source == "final_response":
            return (
                item.response
                if item.response is not None
                else final_response(conversation)
            )
        if source == "system_prompt":
            return system_prompt(conversation)
        if source == "reference":
            return _as_text(item.reference)
        if source == "decision":
            return _as_text(item.decision)
        if source == "trajectory":
            return render_trajectory(conversation, max_chars=self._max_chars)
        if source == "item_id":
            return item.item_id
        key = source.removeprefix("metadata.")
        if key not in item.metadata:
            raise GraderError(f"The item has no metadata key {key!r}.")
        return _as_text(item.metadata[key])

    def _judge_input(self, item: GradeInput) -> dict[str, str]:
        if (
            any(s == "reference" for s in self._sources.values())
            and item.reference is None
        ):
            raise GraderError("The judge needs a reference and the item has none.")
        return {
            name: self._value(item, source) for name, source in self._sources.items()
        }

    def _score(self, output: Any) -> Score:
        explanation = None
        field_values = getattr(output, "field_values", {}) or {}
        if isinstance(field_values.get("explanation"), str):
            explanation = field_values["explanation"]
        aggregate = getattr(output, "aggregate_score", None)
        if aggregate is not None:
            value = float(aggregate)
            details: dict[str, Any] = {"aggregate_score": value}
        else:
            judgment = field_values.get(self._score_field)
            if judgment is None:
                raise GraderError(
                    f"The judge returned no parsable {self._score_field!r} value."
                )
            if isinstance(judgment, bool):
                value = 1.0 if judgment else 0.0
            elif isinstance(judgment, int | float):
                value = float(judgment)
                if self._score_scale is not None:
                    value /= self._score_scale
                elif not 0.0 <= value <= 1.0:
                    raise GraderError(
                        f"Judgment {judgment} is outside [0, 1]; set "
                        "kwargs.score_scale."
                    )
            else:
                raise GraderError(
                    f"Judgment {judgment!r} is not a boolean or a number."
                )
            details = {"judgment": judgment}
        if not 0.0 <= value <= 1.0:
            raise GraderError(f"Judge score {value} is outside [0, 1].")
        return Score(value, explanation, details)

    def grade(self, inputs: Sequence[GradeInput]) -> list[GradeResult]:
        """Grades a batch with one judge call; failed rows get failed results."""
        results: list[GradeResult | None] = [None] * len(inputs)
        judge_inputs: list[dict[str, str]] = []
        positions: list[int] = []
        for index, item in enumerate(inputs):
            try:
                judge_inputs.append(self._judge_input(item))
                positions.append(index)
            except Exception as e:  # noqa: BLE001
                results[index] = self.failure(item.item_id, f"{type(e).__name__}: {e}")
        if judge_inputs:
            outputs, errors = self._run_judge(judge_inputs)
            for local, index in enumerate(positions):
                item = inputs[index]
                if local in outputs:
                    try:
                        results[index] = self.result(
                            item.item_id, self._score(outputs[local])
                        )
                    except Exception as e:  # noqa: BLE001
                        results[index] = self.failure(
                            item.item_id, f"{type(e).__name__}: {e}"
                        )
                else:
                    results[index] = self.failure(
                        item.item_id, errors.get(local, "The judge returned no output.")
                    )
        return [r for r in results if r is not None]

    def _run_judge(
        self, judge_inputs: list[dict[str, str]]
    ) -> tuple[dict[int, Any], dict[int, str]]:
        judge = self._judge
        try:
            if getattr(judge, "inference_engine", None) is not None and hasattr(
                judge, "judge_partial"
            ):
                partial = judge.judge_partial(judge_inputs)
                outputs = dict(partial.successful)
                errors = {
                    index: getattr(detail, "error_message", str(detail))
                    for index, detail in partial.failures.items()
                }
                return outputs, errors
            outputs_list = judge.judge(judge_inputs)
        except Exception as e:  # noqa: BLE001 - a judge outage fails every row.
            message = f"{type(e).__name__}: {e}"
            return {}, dict.fromkeys(range(len(judge_inputs)), message)
        if len(outputs_list) != len(judge_inputs):
            message = (
                f"The judge returned {len(outputs_list)} outputs for "
                f"{len(judge_inputs)} inputs."
            )
            return {}, dict.fromkeys(range(len(judge_inputs)), message)
        return dict(enumerate(outputs_list)), {}
