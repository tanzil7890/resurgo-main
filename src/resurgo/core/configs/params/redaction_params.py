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

"""Settings for removing sensitive content before it is written to disk."""

import re
from dataclasses import dataclass, field

from resurgo.core.configs.params.base_params import BaseParams
from resurgo.exceptions import ResurgoConfigError


@dataclass
class RedactionParams(BaseParams):
    """Which sensitive content to remove from stored text.

    Built-in pattern names are listed in ``resurgo.traces.redaction``.
    """

    enabled: bool = True
    """Whether to redact at all."""

    patterns: list[str] = field(
        default_factory=lambda: ["email", "credit_card", "secret_key"]
    )
    """Built-in patterns to apply. The defaults rarely match ordinary data;
    ``phone`` and ``ip_address`` are available but also match amounts and codes."""

    custom_patterns: dict[str, str] = field(default_factory=dict)
    """Extra regular expressions, keyed by a name used in the replacement."""

    drop_fields: list[str] = field(default_factory=list)
    """Field names whose values are removed entirely, at any nesting depth."""

    replacement: str = "[REDACTED_{name}]"
    """Replacement text. ``{name}`` becomes the upper-cased pattern name."""

    def __finalize_and_validate__(self) -> None:
        """Validates custom patterns and the replacement template."""
        for name, pattern in self.custom_patterns.items():
            if not name or not re.fullmatch(r"[A-Za-z0-9_]+", name):
                raise ResurgoConfigError(
                    f"RedactionParams.custom_patterns name {name!r} must use "
                    "letters, digits and '_'."
                )
            try:
                re.compile(pattern)
            except re.error as e:
                raise ResurgoConfigError(
                    f"RedactionParams.custom_patterns[{name!r}] is not a valid "
                    f"regular expression: {e}"
                ) from e
        try:
            self.replacement.format(name="X")
        except (KeyError, IndexError, ValueError) as e:
            raise ResurgoConfigError(
                "RedactionParams.replacement may only use the {name} placeholder."
            ) from e
