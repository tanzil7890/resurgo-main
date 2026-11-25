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

"""Turns a candidate's answer text into a decision.

Reasoning blocks such as ``<think>...</think>`` are removed first. Then, by
decision type:

- ``choice``: the whole answer, a JSON object's ``decision``/``answer``/
  ``label``/``choice`` field, a ``Decision:`` or ``Answer:`` line, or the last
  line must name one configured label; failing that, the label is accepted only
  if exactly one label appears in the answer as a whole word.
- ``json``: the last fenced ``json`` block, the whole answer, or the first
  balanced ``{...}`` or ``[...]`` that parses, checked against the work spec's
  JSON schema when there is one.
- ``sql``: the last fenced ``sql`` block, else the last fenced block, else the
  text from the last line starting with SELECT or WITH.
- ``text``: the answer itself, trimmed.

An answer that yields no decision is a parse failure. A parse failure is the
candidate's fault and scores zero; it is reported separately from wrong answers.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from resurgo.core.configs.params.guided_decoding_params import GuidedDecodingParams
from resurgo.core.configs.params.work_spec_params import DecisionParams, DecisionType
from resurgo.core.types.conversation import Conversation, Role

_REASONING_BLOCK = re.compile(
    r"<(think|thinking|reasoning)>.*?</\1>", re.DOTALL | re.IGNORECASE
)
_UNCLOSED_REASONING = re.compile(
    r"<(think|thinking|reasoning)>.*\Z", re.DOTALL | re.IGNORECASE
)
_LABELLED_LINE = re.compile(
    r"^\s*(?:\**\s*)?(?:final\s+)?(?:decision|answer|label|choice|classification)"
    r"\s*\**\s*[:=\-]\s*(.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_FENCE = re.compile(r"```([A-Za-z0-9_+-]*)[ \t]*\n?(.*?)```", re.DOTALL)
_SQL_START = re.compile(r"(?im)^\s*(?:select|with)\b")
_DECORATION = " \t\r\n\"'`*_.,;:!?()[]{}<>"
_JSON_KEYS = ("decision", "answer", "label", "choice", "classification")


@dataclass(frozen=True)
class ParsedDecision:
    """A decision parsed from an answer, or why none could be."""

    value: Any = None
    ok: bool = False
    error: str | None = None


def strip_reasoning(text: str) -> str:
    """Removes reasoning blocks; an unclosed block is removed to the end."""
    text = _REASONING_BLOCK.sub("", text)
    return _UNCLOSED_REASONING.sub("", text).strip()


def final_assistant_text(conversation: Conversation | None) -> str | None:
    """Returns the text of the last assistant message, or None if there is none."""
    if conversation is None:
        return None
    message = conversation.last_message(Role.ASSISTANT)
    if message is None or message.content is None:
        return None
    if isinstance(message.content, str):
        return message.content
    return message.compute_flattened_text_content()


def _match_choice(candidate: str, decision: DecisionParams) -> str | None:
    return decision.canonical_choice(candidate.strip(_DECORATION))


def _json_values(text: str) -> list[Any]:
    """Returns JSON values found in ``text``, most explicit first."""
    found: list[Any] = []
    fences = [body for tag, body in _FENCE.findall(text) if tag.lower() in ("json", "")]
    for body in reversed(fences):
        try:
            found.append(json.loads(body))
        except json.JSONDecodeError:
            pass
    try:
        found.append(json.loads(text))
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char in "{[":
            try:
                value, _ = decoder.raw_decode(text, index)
            except json.JSONDecodeError:
                continue
            found.append(value)
            break
    return found


def _parse_choice(text: str, decision: DecisionParams) -> ParsedDecision:
    candidates = [text]
    for value in _json_values(text):
        if isinstance(value, dict):
            for key in _JSON_KEYS:
                if isinstance(value.get(key), str):
                    candidates.append(value[key])
        elif isinstance(value, str):
            candidates.append(value)
    candidates.extend(reversed(_LABELLED_LINE.findall(text)))
    lines = [line for line in text.splitlines() if line.strip()]
    if lines:
        candidates.append(lines[-1])
    for candidate in candidates:
        choice = _match_choice(candidate, decision)
        if choice is not None:
            return ParsedDecision(choice, True)
    flags = 0 if decision.case_sensitive else re.IGNORECASE
    present = [
        choice
        for choice in decision.choices or []
        if re.search(rf"(?<![\w-]){re.escape(choice.strip())}(?![\w-])", text, flags)
    ]
    if len(present) == 1:
        return ParsedDecision(present[0], True)
    if present:
        return ParsedDecision(error=f"The answer names several labels: {present}.")
    return ParsedDecision(error="The answer names none of the labels.")


def _parse_json(text: str, decision: DecisionParams) -> ParsedDecision:
    validator = None
    if decision.json_schema is not None:
        from jsonschema.validators import validator_for

        validator = validator_for(decision.json_schema)(decision.json_schema)
    last_error = "The answer contains no JSON object."
    for value in _json_values(text):
        if not isinstance(value, dict | list):
            continue
        if validator is not None:
            errors = sorted(validator.iter_errors(value), key=lambda e: list(e.path))
            if errors:
                last_error = f"The JSON does not match the schema: {errors[0].message}"
                continue
        return ParsedDecision(value, True)
    return ParsedDecision(error=last_error)


def _parse_sql(text: str) -> ParsedDecision:
    fences = _FENCE.findall(text)
    sql_fences = [body for tag, body in fences if tag.lower() == "sql"]
    if sql_fences:
        query = sql_fences[-1].strip()
    elif fences:
        query = fences[-1][1].strip()
    else:
        starts = [m.start() for m in _SQL_START.finditer(text)]
        query = text[starts[-1] :].strip() if starts else text.strip()
    if not query:
        return ParsedDecision(error="The answer contains no SQL.")
    return ParsedDecision(query, True)


def parse_decision(text: str | None, decision: DecisionParams) -> ParsedDecision:
    """Parses a decision from an answer's text."""
    if text is None or not text.strip():
        return ParsedDecision(error="The answer is empty.")
    cleaned = strip_reasoning(text)
    if not cleaned:
        return ParsedDecision(error="The answer contains only reasoning.")
    decision_type = decision.decision_type
    if decision_type == DecisionType.CHOICE:
        return _parse_choice(cleaned, decision)
    if decision_type == DecisionType.JSON:
        return _parse_json(cleaned, decision)
    if decision_type == DecisionType.SQL:
        return _parse_sql(cleaned)
    return ParsedDecision(cleaned, True)


def guided_decoding_for(decision: DecisionParams) -> GuidedDecodingParams | None:
    """Returns output constraints that make answers parse by construction.

    ``choice`` decisions are limited to the labels and ``json`` decisions with a
    schema to that schema. Other types return None. Not every engine honors
    these constraints, so answers are parsed either way.
    """
    decision_type = decision.decision_type
    if decision_type == DecisionType.CHOICE and decision.choices:
        return GuidedDecodingParams(choice=list(decision.choices))
    if decision_type == DecisionType.JSON and decision.json_schema is not None:
        return GuidedDecodingParams(json=decision.json_schema)
    return None
