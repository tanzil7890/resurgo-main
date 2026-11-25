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

"""Turns a work record into the prompt a candidate answers.

Templates are filled only from the record's inputs, plus ``{instructions}`` in
the system template. Nothing else in the record is reachable from a template:
the mapping passed to ``str.format_map`` holds the inputs and the instructions
text and nothing more.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from resurgo.core.configs.params.work_spec_params import (
    INSTRUCTIONS_PLACEHOLDER,
    FieldRole,
)
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.core.types.conversation import Conversation, Message, Role
from resurgo.core.types.work_record import WorkRecord
from resurgo.exceptions import ResurgoConfigError


def load_instructions(path: str) -> str:
    """Returns the text of an instructions file (text, Markdown, HTML, PDF, DOCX).

    Raises:
        ResurgoConfigError: If the file is missing or its format is unsupported.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise ResurgoConfigError(f"Instructions file not found: {path}")
    from resurgo.core.synthesis.document_ingestion import DocumentReader

    try:
        documents = DocumentReader().read(str(file_path))
    except NotImplementedError as e:
        raise ResurgoConfigError(
            f"Unsupported instructions file {path}: use .txt, .md, .html, .pdf or "
            ".docx."
        ) from e
    return "\n\n".join(documents).strip()


class _InputsOnly(Mapping[str, str]):
    """The only names a template can read: the inputs and the instructions."""

    def __init__(self, values: dict[str, str]) -> None:
        self._values = values

    def __getitem__(self, key: str) -> str:
        try:
            return self._values[key]
        except KeyError:
            raise ResurgoConfigError(
                f"Prompt template placeholder {{{key}}} is not an input field."
            ) from None

    def __iter__(self):
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


class PromptRenderer:
    """Renders prompts for one work spec."""

    def __init__(self, config: WorkSpecConfig, instructions: str | None = None):
        """Creates a renderer.

        Args:
            config: The work spec.
            instructions: Text for ``{instructions}``. Read from
                ``config.instructions_path`` when not given.
        """
        self._config = config
        self._input_fields = config.records.fields_with_role(FieldRole.INPUT)
        if instructions is None and config.instructions_path:
            instructions = load_instructions(config.instructions_path)
        self.instructions = instructions or ""

    @property
    def instructions_hash(self) -> str | None:
        """SHA-256 of the instructions text, or None without instructions."""
        if not self.instructions:
            return None
        return hashlib.sha256(self.instructions.encode("utf-8")).hexdigest()

    def _format_value(self, value: Any) -> str:
        if value is None:
            return self._config.prompt.missing_value_text
        if isinstance(value, str):
            return value
        if isinstance(value, bool | int | float):
            return str(value)
        return json.dumps(value, ensure_ascii=False, sort_keys=True)

    def _values(self, inputs: Mapping[str, Any], instructions: str) -> _InputsOnly:
        values = {
            name: self._format_value(inputs.get(name)) for name in self._input_fields
        }
        values[INSTRUCTIONS_PLACEHOLDER] = instructions
        return _InputsOnly(values)

    def render_text(
        self, record: WorkRecord, *, include_instructions: bool = True
    ) -> tuple[str, str]:
        """Returns the system and user text for ``record``.

        Args:
            record: The record.
            include_instructions: When false, ``{instructions}`` renders empty;
                used to scan only the record-specific part of a prompt.
        """
        values = self._values(
            record.inputs, self.instructions if include_instructions else ""
        )
        prompt = self._config.prompt
        system = prompt.system_template.format_map(values).strip()
        user = prompt.user_template.format_map(values).strip()
        return system, user

    def render(self, record: WorkRecord) -> Conversation:
        """Returns the prompt for ``record``.

        The prompt is an optional system message and a user message.
        """
        system, user = self.render_text(record)
        messages = []
        if system:
            messages.append(Message(role=Role.SYSTEM, content=system))
        messages.append(Message(role=Role.USER, content=user))
        return Conversation(messages=messages)
