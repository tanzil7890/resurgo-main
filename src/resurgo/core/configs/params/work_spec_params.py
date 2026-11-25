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

"""Parameter groups of a work spec: how source records map to a backtest."""

import re
import string
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from resurgo.core.configs.params.base_params import BaseParams
from resurgo.core.configs.params.redaction_params import RedactionParams
from resurgo.exceptions import ResurgoConfigError


class FieldRole(str, Enum):
    """What a source column means for the backtest."""

    ID = "id"
    """Identifier of the record. Exactly one field."""

    TIME = "time"
    """When the worker decided. Exactly one field."""

    INPUT = "input"
    """Something the worker could see when deciding. At least one field."""

    DECISION = "decision"
    """What the worker decided. Exactly one field."""

    OUTCOME = "outcome"
    """What happened later that shows whether the decision was right."""

    OUTCOME_TIME = "outcome_time"
    """When the outcome became known. At most one field."""

    WORKER = "worker"
    """Who decided. Pseudonymized on import. At most one field."""

    CASE = "case"
    """Groups repeat handling of one case. Pseudonymized. At most one field."""

    STRATUM = "stratum"
    """A segment to break results down by, such as product or region."""

    IGNORE = "ignore"
    """Not used. Also the role of columns that are not listed."""


class DecisionType(str, Enum):
    """The shape of a decision."""

    CHOICE = "choice"
    """One label from a fixed list."""

    JSON = "json"
    """A JSON object, optionally checked against a JSON schema."""

    TEXT = "text"
    """Free text, graded by a judge."""

    SQL = "sql"
    """A SQL query, graded by running it."""


# Record file formats the importer reads.
SOURCE_FORMATS = ("csv", "tsv", "jsonl", "json", "parquet", "xlsx", "hf")

# Placeholder in ``system_template`` that receives the instructions file.
INSTRUCTIONS_PLACEHOLDER = "instructions"

_SINGLE_ROLES = (FieldRole.ID, FieldRole.TIME, FieldRole.DECISION)
_AT_MOST_ONE_ROLES = (FieldRole.OUTCOME_TIME, FieldRole.WORKER, FieldRole.CASE)


def template_placeholders(template: str) -> set[str]:
    """Returns the placeholder names used in a ``str.format`` style template.

    Only plain names are allowed: ``{claim_text}`` is valid; ``{0}``, ``{}``,
    ``{a.b}``, ``{a[0]}``, ``{x!r}`` and ``{x:>10}`` are not. Write a literal
    brace as ``{{`` or ``}}``.

    Raises:
        ValueError: If the template is malformed or uses a disallowed form.
    """
    names: set[str] = set()
    for _, field_name, format_spec, conversion in string.Formatter().parse(template):
        if field_name is None:
            continue
        if not field_name.strip() or field_name.isdigit():
            raise ValueError(
                "Templates must use named placeholders such as {claim_text}, "
                "not {} or {0}."
            )
        if format_spec or conversion:
            raise ValueError(
                f"Placeholder {{{field_name}}} uses a format spec or conversion; "
                "only plain names are allowed."
            )
        if re.search(r"[.\[\]]", field_name):
            raise ValueError(
                f"Placeholder {{{field_name}}} uses attribute or index access; "
                "only plain names are allowed."
            )
        names.add(field_name)
    return names


def _normalize_choice(value: str, case_sensitive: bool) -> str:
    stripped = value.strip()
    return stripped if case_sensitive else stripped.casefold()


@dataclass
class FieldMappingParams(BaseParams):
    """The role of one source column."""

    role: str = FieldRole.IGNORE.value
    """One of the ``FieldRole`` values, such as ``input`` or ``decision``."""

    available_at_field: str | None = None
    """For an ``input`` field: a column holding when this value became known.
    A value known only after the decision time is dropped on import."""

    description: str | None = None
    """Optional note on what the field holds."""

    def __post_init__(self) -> None:
        """Normalizes the role name."""
        if isinstance(self.role, FieldRole):
            self.role = self.role.value
        self.role = str(self.role).strip().lower()

    @property
    def field_role(self) -> FieldRole:
        """The role as an enum."""
        return FieldRole(self.role)

    def __finalize_and_validate__(self) -> None:
        """Validates the role name."""
        valid = [r.value for r in FieldRole]
        if self.role not in valid:
            raise ResurgoConfigError(
                f"Unknown field role {self.role!r}. Valid roles: {valid}."
            )
        if self.available_at_field is not None and self.role != FieldRole.INPUT:
            raise ResurgoConfigError(
                "available_at_field is only allowed on fields with role 'input'."
            )


@dataclass
class RecordSourceParams(BaseParams):
    """Where the records come from and what each column means."""

    path: str = ""
    """Path to a file or glob, or ``hf:org/dataset`` for a Hugging Face dataset."""

    format: str | None = None
    """One of ``SOURCE_FORMATS``. Inferred from the path when unset."""

    hf_split: str | None = None
    """Split of a Hugging Face dataset."""

    fields: dict[str, FieldMappingParams] = field(default_factory=dict)
    """Role of each source column, keyed by column name. Unlisted columns are
    ignored."""

    time_format: str | None = None
    """``strptime`` format of the time columns. When unset, ISO 8601 and other
    common formats are parsed automatically."""

    timezone: str = "UTC"
    """Time zone of timestamps that carry no offset."""

    def resolved_format(self) -> str:
        """Returns the explicit format, or the one implied by the path."""
        if self.format:
            return self.format.strip().lower()
        if self.path.startswith("hf:"):
            return "hf"
        return Path(self.path).suffix.lstrip(".").lower()

    def fields_with_role(self, role: FieldRole) -> list[str]:
        """Returns the names of the fields that have ``role``, in config order."""
        return [name for name, f in self.fields.items() if f.role == role.value]

    def __finalize_and_validate__(self) -> None:
        """Validates the path, format, time zone and field roles."""
        if not self.path or not self.path.strip():
            raise ResurgoConfigError("records.path cannot be empty.")
        source_format = self.resolved_format()
        if source_format not in SOURCE_FORMATS:
            raise ResurgoConfigError(
                f"Unsupported record format {source_format!r} for {self.path!r}. "
                f"Supported: {list(SOURCE_FORMATS)}. Set records.format to override."
            )
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError) as e:
            raise ResurgoConfigError(
                f"records.timezone {self.timezone!r} is not a known time zone."
            ) from e
        if not self.fields:
            raise ResurgoConfigError("records.fields cannot be empty.")
        for role in _SINGLE_ROLES:
            names = self.fields_with_role(role)
            if len(names) != 1:
                raise ResurgoConfigError(
                    f"records.fields must have exactly one field with role "
                    f"{role.value!r}; found {len(names)}: {names}."
                )
        for role in _AT_MOST_ONE_ROLES:
            names = self.fields_with_role(role)
            if len(names) > 1:
                raise ResurgoConfigError(
                    f"records.fields may have at most one field with role "
                    f"{role.value!r}; found {names}."
                )
        if not self.fields_with_role(FieldRole.INPUT):
            raise ResurgoConfigError(
                "records.fields must have at least one field with role 'input'."
            )
        for name, mapping in self.fields.items():
            target = mapping.available_at_field
            if target is None:
                continue
            if target == name:
                raise ResurgoConfigError(
                    f"Field {name!r} cannot be its own available_at_field."
                )
            if target in self.fields and self.fields[target].role != "ignore":
                raise ResurgoConfigError(
                    f"available_at_field {target!r} of field {name!r} must be an "
                    "unlisted column or have role 'ignore'."
                )


@dataclass
class DecisionParams(BaseParams):
    """The shape of a decision and how answers are checked."""

    type: str = DecisionType.CHOICE.value
    """One of the ``DecisionType`` values."""

    choices: list[str] | None = None
    """Allowed labels for a ``choice`` decision."""

    json_schema: dict[str, Any] | None = None
    """JSON schema a ``json`` decision must satisfy."""

    case_sensitive: bool = False
    """Whether ``choice`` labels compare case-sensitively."""

    def __post_init__(self) -> None:
        """Normalizes the decision type name."""
        if isinstance(self.type, DecisionType):
            self.type = self.type.value
        self.type = str(self.type).strip().lower()

    @property
    def decision_type(self) -> DecisionType:
        """The decision type as an enum."""
        return DecisionType(self.type)

    def canonical_choice(self, value: Any) -> str | None:
        """Returns the configured label equal to ``value``, or None if none is."""
        if value is None or not self.choices:
            return None
        normalized = _normalize_choice(str(value), self.case_sensitive)
        for choice in self.choices:
            if _normalize_choice(choice, self.case_sensitive) == normalized:
                return choice
        return None

    def __finalize_and_validate__(self) -> None:
        """Validates the settings that apply to each decision type."""
        valid = [t.value for t in DecisionType]
        if self.type not in valid:
            raise ResurgoConfigError(
                f"Unknown decision type {self.type!r}. Valid types: {valid}."
            )
        decision_type = self.decision_type
        if decision_type == DecisionType.CHOICE:
            if not self.choices or len(self.choices) < 2:
                raise ResurgoConfigError(
                    "A 'choice' decision needs at least two choices."
                )
            if any(not str(c).strip() for c in self.choices):
                raise ResurgoConfigError("Decision choices cannot be empty.")
            normalized = [
                _normalize_choice(str(c), self.case_sensitive) for c in self.choices
            ]
            if len(set(normalized)) != len(normalized):
                raise ResurgoConfigError(
                    f"Decision choices must be unique: {self.choices}."
                )
        elif self.choices:
            raise ResurgoConfigError(
                "decision.choices is only allowed for 'choice' decisions."
            )
        if self.json_schema is not None:
            if decision_type != DecisionType.JSON:
                raise ResurgoConfigError(
                    "decision.json_schema is only allowed for 'json' decisions."
                )
            from jsonschema.exceptions import SchemaError
            from jsonschema.validators import validator_for

            try:
                validator_for(self.json_schema).check_schema(self.json_schema)
            except SchemaError as e:
                raise ResurgoConfigError(
                    f"decision.json_schema is not a valid JSON schema: {e.message}"
                ) from e


@dataclass
class OutcomeParams(BaseParams):
    """How outcomes confirm or overturn the human decision.

    Rule values are compared with outcome values as trimmed, case-insensitive
    strings. A YAML ``null`` in a rule's list matches a missing outcome value;
    use it only when the outcome window has fully passed for every record,
    otherwise recent decisions that simply have not been challenged yet count
    as confirmed.
    """

    confirms_when: dict[str, list[Any]] = field(default_factory=dict)
    """Outcome field -> values that confirm the human decision."""

    overturns_when: dict[str, list[Any]] = field(default_factory=dict)
    """Outcome field -> values that overturn the human decision. Checked first."""

    corrected_decision_field: str | None = None
    """An outcome field holding the correct decision when one was overturned."""

    def __finalize_and_validate__(self) -> None:
        """Validates that rule lists are not empty."""
        for name, rules in (
            ("confirms_when", self.confirms_when),
            ("overturns_when", self.overturns_when),
        ):
            for field_name, values in rules.items():
                if not values:
                    raise ResurgoConfigError(
                        f"outcome.{name}.{field_name} must list at least one value."
                    )


@dataclass
class PromptParams(BaseParams):
    """How a record becomes the prompt a candidate answers.

    Templates use ``str.format`` placeholders naming input fields, such as
    ``{claim_text}``. ``system_template`` may also use ``{instructions}``, which
    receives the text of the work spec's instructions file.
    """

    system_template: str = ""
    """System message. Omitted when empty."""

    user_template: str = ""
    """User message. Required."""

    missing_value_text: str = ""
    """Text that replaces an input with no value."""

    def __finalize_and_validate__(self) -> None:
        """Validates that both templates parse."""
        if not self.user_template.strip():
            raise ResurgoConfigError("prompt.user_template cannot be empty.")
        for name, template in (
            ("system_template", self.system_template),
            ("user_template", self.user_template),
        ):
            try:
                template_placeholders(template)
            except ValueError as e:
                raise ResurgoConfigError(f"prompt.{name}: {e}") from e


@dataclass
class HumanCostParams(BaseParams):
    """What the human version of the work costs, for the report's economics."""

    minutes_per_task: float | None = None
    """Average minutes a person spends per task."""

    hourly_cost: float | None = None
    """Fully loaded cost of one hour of that person's time."""

    currency: str = "USD"
    """Currency of ``hourly_cost``."""

    def __finalize_and_validate__(self) -> None:
        """Validates that costs are not negative."""
        for name in ("minutes_per_task", "hourly_cost"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ResurgoConfigError(f"human_cost.{name} cannot be negative.")


@dataclass
class PrivacyParams(BaseParams):
    """How identities and sensitive text are protected on import."""

    pseudonym_key_env: str = "RESURGO_PSEUDONYM_KEY"
    """Environment variable holding the secret key for pseudonyms. Keep the key
    the same across imports so pseudonyms stay linkable; it is never written to
    the workspace."""

    pseudonymize_record_ids: bool = False
    """Also replace record ids with pseudonyms. Off by default so reviewers can
    find the original case."""

    redaction: RedactionParams = field(default_factory=RedactionParams)
    """Redaction applied to every stored value."""

    def __finalize_and_validate__(self) -> None:
        """Validates the key variable name."""
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.pseudonym_key_env or ""):
            raise ResurgoConfigError(
                f"privacy.pseudonym_key_env {self.pseudonym_key_env!r} is not a "
                "valid environment variable name."
            )
