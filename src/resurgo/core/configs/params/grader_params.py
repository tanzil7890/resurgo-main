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

"""Parameters of one grader."""

import math
import re
from dataclasses import dataclass, field
from typing import Any

from resurgo.core.configs.params.base_params import BaseParams
from resurgo.exceptions import ResurgoConfigError

# Registry name of the grader that combines other graders.
COMPOSITE_GRADER_TYPE = "composite"

_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


@dataclass
class GraderParams(BaseParams):
    """One grader: which implementation, how to configure it, and when it passes.

    Example:
        .. code-block:: yaml

            id: claims_exact
            type: exact_match
            kwargs:
              case_sensitive: false
    """

    id: str = ""
    """Identifier of the grader. Stored with every grade, and used in paths."""

    type: str = ""
    """Registry name of the implementation, such as ``exact_match``,
    ``field_match``, ``reward_function``, ``judge`` or ``composite``."""

    version: str = "1"
    """Version of this grader's settings. Change it whenever grading changes, so
    grades made under different settings are never mixed."""

    pass_threshold: float | None = None
    """Score at or above which an answer passes. Each type has a default."""

    weight: float = 1.0
    """Weight of this grader inside a ``composite`` grader."""

    kwargs: dict[str, Any] = field(default_factory=dict)
    """Type-specific settings."""

    components: list[Any] = field(default_factory=list)
    """Graders combined by a ``composite`` grader. Coerced to GraderParams."""

    def __post_init__(self) -> None:
        """Coerces component dictionaries into GraderParams."""
        self.components = [
            c if isinstance(c, GraderParams) else GraderParams(**c)
            for c in self.components
        ]

    def __finalize_and_validate__(self) -> None:
        """Validates the fields that do not depend on the implementation."""
        if not _ID_PATTERN.match(self.id or "") or ".." in self.id:
            raise ResurgoConfigError(
                f"Grader id {self.id!r} is not valid: use 1-128 letters, digits, "
                "'_', '.' or '-', starting with a letter or digit."
            )
        if not self.type or not self.type.strip():
            raise ResurgoConfigError(f"Grader {self.id!r} needs a type.")
        if not str(self.version).strip():
            raise ResurgoConfigError(f"Grader {self.id!r} needs a version.")
        if self.pass_threshold is not None and not (
            math.isfinite(self.pass_threshold) and 0.0 <= self.pass_threshold <= 1.0
        ):
            raise ResurgoConfigError(
                f"Grader {self.id!r}: pass_threshold must be in [0, 1]."
            )
        if not (math.isfinite(self.weight) and self.weight >= 0.0):
            raise ResurgoConfigError(f"Grader {self.id!r}: weight cannot be negative.")
        if self.type == COMPOSITE_GRADER_TYPE:
            if not self.components:
                raise ResurgoConfigError(
                    f"Composite grader {self.id!r} needs at least one component."
                )
            ids = [c.id for c in self.components]
            if len(set(ids)) != len(ids):
                raise ResurgoConfigError(
                    f"Composite grader {self.id!r} has duplicate component ids: {ids}."
                )
            if sum(c.weight for c in self.components) <= 0:
                raise ResurgoConfigError(
                    f"Composite grader {self.id!r}: component weights add up to 0."
                )
        elif self.components:
            raise ResurgoConfigError(
                f"Grader {self.id!r}: components are only allowed for the "
                f"{COMPOSITE_GRADER_TYPE!r} type."
            )
