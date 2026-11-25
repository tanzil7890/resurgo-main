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

"""Removes sensitive content from values before they are written to disk.

A :class:`Redactor` replaces matches of named regular expressions in every
string it sees, recursing into lists and dictionaries, and removes the values of
named fields entirely. It counts what it replaced so importers can report it.
Redaction is a best-effort safeguard, not an anonymization guarantee: patterns
catch common formats only.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any

from resurgo.exceptions import ResurgoConfigError

if TYPE_CHECKING:
    from resurgo.core.configs.params.redaction_params import RedactionParams

# Named patterns available to :class:`Redactor`.
BUILTIN_PATTERNS: dict[str, str] = {
    "email": (
        r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*"
        r"\.[A-Za-z]{2,}"
    ),
    "credit_card": r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)",
    "secret_key": (
        r"\b(?:sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}"
        r"|xox[abprs]-[A-Za-z0-9-]{10,})\b"
    ),
    "phone": r"(?<![\w+])\+?\d[\d\s().-]{7,}\d(?!\w)",
    "ip_address": r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])",
}


def _passes_luhn(candidate: str) -> bool:
    digits = [int(c) for c in candidate if c.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


# Extra checks a match must pass before it is replaced, to cut false matches.
_VALIDATORS: dict[str, Callable[[str], bool]] = {"credit_card": _passes_luhn}


class Redactor:
    """Replaces sensitive text and drops sensitive fields."""

    def __init__(
        self,
        patterns: Mapping[str, str] | None = None,
        *,
        drop_fields: Iterable[str] = (),
        replacement: str = "[REDACTED_{name}]",
    ) -> None:
        """Creates a redactor.

        Args:
            patterns: Regular expressions keyed by name.
            drop_fields: Dictionary keys whose values are removed at any depth.
            replacement: Replacement text; ``{name}`` becomes the upper-cased
                pattern name.
        """
        self._patterns = [
            (name, re.compile(pattern)) for name, pattern in (patterns or {}).items()
        ]
        self._drop_fields = frozenset(drop_fields)
        self._replacement = replacement
        self.counts: Counter[str] = Counter()

    @classmethod
    def from_params(cls, params: RedactionParams) -> Redactor:
        """Creates a redactor from config.

        Raises:
            ResurgoConfigError: If a built-in pattern name is unknown.
        """
        if not params.enabled:
            return cls.disabled()
        unknown = sorted(set(params.patterns) - set(BUILTIN_PATTERNS))
        if unknown:
            raise ResurgoConfigError(
                f"Unknown redaction pattern(s) {unknown}. Built-in patterns: "
                f"{sorted(BUILTIN_PATTERNS)}. Add others under custom_patterns."
            )
        patterns = {name: BUILTIN_PATTERNS[name] for name in params.patterns}
        patterns.update(params.custom_patterns)
        return cls(
            patterns, drop_fields=params.drop_fields, replacement=params.replacement
        )

    @classmethod
    def disabled(cls) -> Redactor:
        """Returns a redactor that changes nothing."""
        return cls({})

    @property
    def is_noop(self) -> bool:
        """Whether this redactor can change any value."""
        return not self._patterns and not self._drop_fields

    def redact_text(self, text: str) -> str:
        """Returns ``text`` with every pattern match replaced."""
        for name, pattern in self._patterns:
            validator = _VALIDATORS.get(name)
            replacement = self._replacement.format(name=name.upper())

            def _replace(
                match: re.Match[str],
                name: str = name,
                validator: Callable[[str], bool] | None = validator,
                replacement: str = replacement,
            ) -> str:
                if validator is not None and not validator(match.group(0)):
                    return match.group(0)
                self.counts[name] += 1
                return replacement

            text = pattern.sub(_replace, text)
        return text

    def redact_value(self, value: Any) -> Any:
        """Returns a copy of ``value`` with strings redacted and fields dropped."""
        if self.is_noop:
            return value
        if isinstance(value, str):
            return self.redact_text(value)
        if isinstance(value, Mapping):
            result = {}
            for key, item in value.items():
                if key in self._drop_fields:
                    self.counts[f"dropped_field:{key}"] += 1
                    continue
                result[key] = self.redact_value(item)
            return result
        if isinstance(value, list | tuple):
            return [self.redact_value(item) for item in value]
        return value
