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

"""Work records: finished units of human work that backtest exams are built from.

A work record captures one decision a person made: what they could see when they
decided (``inputs``), what they decided (``decision``), and, when it is known,
what happened afterwards (``outcome``). Records are written once by the importer
and never edited. Every stored type carries ``schema_version`` and keeps unknown
keys (``extra="allow"``) so later versions can add fields without breaking old
files.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

import pydantic
from pydantic import ConfigDict, Field, JsonValue

# Version written into new records. Readers must accept every earlier version.
WORK_RECORD_SCHEMA_VERSION = 1


def _require_timezone(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        raise ValueError(
            "Timestamps must be timezone-aware; the importer converts every "
            "timestamp to UTC before writing a record."
        )
    return value


class RecordedToolCall(pydantic.BaseModel):
    """A lookup the worker made while deciding, with the result they saw."""

    model_config = ConfigDict(extra="allow")

    tool_name: str
    """Name of the tool or system the worker queried."""

    arguments: dict[str, JsonValue] = Field(default_factory=dict)
    """Arguments of the lookup."""

    result: JsonValue = None
    """What the lookup returned to the worker."""

    called_at: datetime | None = None
    """When the lookup happened, if recorded. Timezone-aware."""

    @pydantic.field_validator("called_at")
    @classmethod
    def _check_called_at(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value)


class WorkRecord(pydantic.BaseModel):
    """One finished unit of human work."""

    model_config = ConfigDict(extra="allow")

    schema_version: int = WORK_RECORD_SCHEMA_VERSION
    """Schema version of this record."""

    record_id: str
    """Identifier of the record, unique within its work spec."""

    work_spec_id: str
    """The work spec this record belongs to."""

    occurred_at: datetime
    """When the worker made the decision. Timezone-aware."""

    inputs: dict[str, JsonValue] = Field(default_factory=dict)
    """What the worker could see when deciding.

    Only fields whose role is ``input`` appear here, and a value that became
    known after ``occurred_at`` is replaced by ``None``; its name is listed in
    ``metadata["dropped_inputs"]``.
    """

    decision: JsonValue = None
    """What the worker decided."""

    outcome: dict[str, JsonValue] | None = None
    """Values of the outcome fields that are present, or ``None`` if none is."""

    outcome_at: datetime | None = None
    """When the outcome became known, if recorded. Timezone-aware."""

    worker_id: str | None = None
    """Pseudonym of the worker who decided."""

    case_id: str | None = None
    """Pseudonym of the case; records of one case were handled more than once."""

    strata: dict[str, str] = Field(default_factory=dict)
    """Segment labels used to break results down, such as product or region."""

    tool_calls: list[RecordedToolCall] = Field(default_factory=list)
    """Lookups the worker made, in order."""

    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    """Import details, such as ``dropped_inputs``."""

    @pydantic.field_validator("occurred_at", "outcome_at")
    @classmethod
    def _check_timestamps(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value)

    @pydantic.field_validator("record_id", "work_spec_id")
    @classmethod
    def _check_identifiers(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Identifiers cannot be empty.")
        return value

    def to_json(self) -> str:
        """Returns the record as one line of JSON."""
        return self.model_dump_json()

    @classmethod
    def from_json(cls, data: str) -> WorkRecord:
        """Parses a record from a line of JSON."""
        return cls.model_validate_json(data)

    def content_hash(self) -> str:
        """Returns a SHA-256 hash of the record's content, independent of key order."""
        payload: Any = self.model_dump(mode="json")
        canonical = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
