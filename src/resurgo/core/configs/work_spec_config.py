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

"""Configuration describing one kind of work for backtesting."""

import hashlib
import io
import re
from dataclasses import dataclass, field

from resurgo.core.configs.base_config import BaseConfig
from resurgo.core.configs.params.backtest_params import ExamBuildParams
from resurgo.core.configs.params.work_spec_params import (
    INSTRUCTIONS_PLACEHOLDER,
    DecisionParams,
    FieldRole,
    HumanCostParams,
    OutcomeParams,
    PrivacyParams,
    PromptParams,
    RecordSourceParams,
    template_placeholders,
)
from resurgo.core.configs.params.workspace_params import WorkspaceParams
from resurgo.exceptions import ResurgoConfigError

_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


@dataclass
class WorkSpecConfig(BaseConfig):
    """One kind of work: its records, its decision, and how prompts are built.

    Example:
        .. code-block:: yaml

            work_spec_id: claims_triage
            instructions_path: policies/claims_procedure.md
            records:
              path: data/claims.csv
              fields:
                claim_id: {role: id}
                decided_at: {role: time}
                claim_text: {role: input}
                decision: {role: decision}
                appeal_result: {role: outcome}
            decision:
              type: choice
              choices: [approve, deny, escalate]
            outcome:
              confirms_when: {appeal_result: [upheld]}
              overturns_when: {appeal_result: [overturned]}
            prompt:
              system_template: |
                Follow this procedure:
                {instructions}
              user_template: "Claim: {claim_text}"
    """

    work_spec_id: str = ""
    """Identifier of the work spec. Used in paths, so letters, digits, '_', '.'
    and '-' only."""

    description: str | None = None
    """Human-readable description."""

    instructions_path: str | None = None
    """Written procedure the workers follow. Text, Markdown, HTML, PDF or DOCX.
    Its text fills ``{instructions}`` in ``prompt.system_template``."""

    records: RecordSourceParams = field(default_factory=RecordSourceParams)
    """Where the records are and what each column means."""

    decision: DecisionParams = field(default_factory=DecisionParams)
    """The shape of a decision."""

    outcome: OutcomeParams = field(default_factory=OutcomeParams)
    """How outcomes confirm or overturn decisions."""

    prompt: PromptParams = field(default_factory=PromptParams)
    """How a record becomes a prompt."""

    human_cost: HumanCostParams = field(default_factory=HumanCostParams)
    """Cost of the human version of the work."""

    privacy: PrivacyParams = field(default_factory=PrivacyParams)
    """Pseudonymization and redaction."""

    exam: ExamBuildParams = field(default_factory=ExamBuildParams)
    """How exams are built from the records."""

    workspace: WorkspaceParams = field(default_factory=WorkspaceParams)
    """Where imported records and exams are stored. The project defaults to the
    work spec id."""

    def __finalize_and_validate__(self) -> None:
        """Validates the relations between the parameter groups."""
        if not _ID_PATTERN.match(self.work_spec_id) or ".." in self.work_spec_id:
            raise ResurgoConfigError(
                f"work_spec_id {self.work_spec_id!r} is not valid: use 1-128 "
                "letters, digits, '_', '.' or '-', starting with a letter or digit."
            )
        input_fields = set(self.records.fields_with_role(FieldRole.INPUT))
        outcome_fields = set(self.records.fields_with_role(FieldRole.OUTCOME))
        if INSTRUCTIONS_PLACEHOLDER in input_fields:
            raise ResurgoConfigError(
                f"An input field cannot be named {INSTRUCTIONS_PLACEHOLDER!r}; that "
                "placeholder is reserved for the instructions file."
            )
        self._validate_template_fields(
            "system_template",
            self.prompt.system_template,
            input_fields | {INSTRUCTIONS_PLACEHOLDER},
        )
        self._validate_template_fields(
            "user_template", self.prompt.user_template, input_fields
        )
        uses_instructions = INSTRUCTIONS_PLACEHOLDER in template_placeholders(
            self.prompt.system_template
        )
        if uses_instructions and not self.instructions_path:
            raise ResurgoConfigError(
                "prompt.system_template uses {instructions} but instructions_path "
                "is not set."
            )
        for rule_name, rules in (
            ("confirms_when", self.outcome.confirms_when),
            ("overturns_when", self.outcome.overturns_when),
        ):
            unknown = sorted(set(rules) - outcome_fields)
            if unknown:
                raise ResurgoConfigError(
                    f"outcome.{rule_name} names {unknown}, which are not fields with "
                    f"role 'outcome'. Outcome fields: {sorted(outcome_fields)}."
                )
        corrected = self.outcome.corrected_decision_field
        if corrected is not None and corrected not in outcome_fields:
            raise ResurgoConfigError(
                f"outcome.corrected_decision_field {corrected!r} must be a field with "
                "role 'outcome'."
            )

    def _validate_template_fields(
        self, name: str, template: str, allowed: set[str]
    ) -> None:
        try:
            used = template_placeholders(template)
        except ValueError as e:
            raise ResurgoConfigError(f"prompt.{name}: {e}") from e
        unknown = sorted(used - allowed)
        if unknown:
            roles = {
                n: self.records.fields[n].role
                for n in unknown
                if n in self.records.fields
            }
            raise ResurgoConfigError(
                f"prompt.{name} uses {unknown}, which are not input fields "
                f"(roles found: {roles or 'none'}). Only fields with role 'input' "
                "may appear in a prompt, so the candidate never sees the decision, "
                "the outcome, or anything recorded after the decision."
            )

    def content_hash(self) -> str:
        """Returns a SHA-256 hash of the resolved config, excluding the workspace.

        Two work specs with the same hash build the same exam from the same
        records. The workspace location does not affect the exam, so it is left
        out.
        """
        buffer = io.StringIO()
        workspace = self.workspace
        try:
            self.workspace = WorkspaceParams()
            self.to_yaml(buffer)
        finally:
            self.workspace = workspace
        return hashlib.sha256(buffer.getvalue().encode("utf-8")).hexdigest()
