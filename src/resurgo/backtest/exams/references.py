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

"""Decides what a task's answer is compared with, and how far to trust it.

The outcome rules of the work spec decide the reference:

- an overturning outcome with a recorded corrected decision gives a
  ``corrected`` reference;
- an overturning outcome without one gives an ``overturned`` task, which has no
  reference and counts only toward agreement with the human team;
- a confirming outcome gives a ``validated`` reference, the human decision;
- otherwise the reference is the human decision, ``unvalidated``.

Overturning rules are checked first. Rule values match outcome values as
trimmed, case-insensitive strings, and a ``null`` rule value matches a missing
outcome value.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from resurgo.core.configs.params.work_spec_params import DecisionType
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.core.types.exam import ReferenceQuality
from resurgo.core.types.work_record import WorkRecord

EXCLUDE_DECISION_NOT_IN_CHOICES = "decision_not_in_choices"
EXCLUDE_INVALID_JSON_DECISION = "decision_not_valid_json"
EXCLUDE_EMPTY_DECISION = "decision_empty"


@dataclass
class ResolvedReference:
    """The reference of one task, or why the record cannot become a task."""

    human_decision: Any = None
    reference: Any = None
    quality: ReferenceQuality | None = None
    excluded: str | None = None
    """Reason the record cannot become a task, if it cannot."""
    note: str | None = None
    """Extra information, such as a corrected decision that was not valid."""


def _matches(outcome: Mapping[str, Any] | None, rules: Mapping[str, Sequence[Any]]):
    for field_name, values in rules.items():
        actual = (outcome or {}).get(field_name)
        for expected in values:
            if expected is None and actual is None:
                return True
            if expected is not None and actual is not None:
                if str(expected).strip().casefold() == str(actual).strip().casefold():
                    return True
    return False


class ReferenceResolver:
    """Validates decisions and resolves references for one work spec."""

    def __init__(self, config: WorkSpecConfig) -> None:
        """Creates a resolver for ``config``."""
        self._config = config
        self._decision = config.decision
        self._validator = None
        if (
            self._decision.decision_type == DecisionType.JSON
            and self._decision.json_schema is not None
        ):
            from jsonschema.validators import validator_for

            schema = self._decision.json_schema
            self._validator = validator_for(schema)(schema)

    def normalize_decision(self, value: Any) -> tuple[Any, str | None]:
        """Returns the decision in canonical form, or an exclusion reason."""
        decision_type = self._decision.decision_type
        if decision_type == DecisionType.CHOICE:
            canonical = self._decision.canonical_choice(value)
            if canonical is None:
                return None, EXCLUDE_DECISION_NOT_IN_CHOICES
            return canonical, None
        if decision_type == DecisionType.JSON:
            if not isinstance(value, dict | list):
                return None, EXCLUDE_INVALID_JSON_DECISION
            if self._validator is not None and not self._validator.is_valid(value):
                return None, EXCLUDE_INVALID_JSON_DECISION
            return value, None
        text = value if isinstance(value, str) else str(value)
        if not text.strip():
            return None, EXCLUDE_EMPTY_DECISION
        return text.strip(), None

    def resolve(self, record: WorkRecord) -> ResolvedReference:
        """Returns the reference for ``record``."""
        human, excluded = self.normalize_decision(record.decision)
        if excluded is not None:
            return ResolvedReference(excluded=excluded)
        outcome_rules = self._config.outcome
        if _matches(record.outcome, outcome_rules.overturns_when):
            corrected_field = outcome_rules.corrected_decision_field
            raw = (
                (record.outcome or {}).get(corrected_field) if corrected_field else None
            )
            if raw is not None:
                corrected, problem = self.normalize_decision(raw)
                if problem is None:
                    return ResolvedReference(
                        human_decision=human,
                        reference=corrected,
                        quality=ReferenceQuality.CORRECTED,
                    )
                return ResolvedReference(
                    human_decision=human,
                    quality=ReferenceQuality.OVERTURNED,
                    note=f"corrected_{problem}",
                )
            return ResolvedReference(
                human_decision=human, quality=ReferenceQuality.OVERTURNED
            )
        if _matches(record.outcome, outcome_rules.confirms_when):
            return ResolvedReference(
                human_decision=human,
                reference=human,
                quality=ReferenceQuality.VALIDATED,
            )
        return ResolvedReference(
            human_decision=human,
            reference=human,
            quality=ReferenceQuality.UNVALIDATED,
        )
