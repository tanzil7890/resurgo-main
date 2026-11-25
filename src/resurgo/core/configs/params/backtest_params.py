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

"""Parameter groups for building and running backtests."""

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from resurgo.core.configs.params.base_params import BaseParams
from resurgo.exceptions import ResurgoConfigError


class DuplicateInputPolicy(str, Enum):
    """What to do with a scored task whose inputs also appear in ``train``."""

    DROP = "drop"
    """Remove it from the scored split and count it in the manifest."""

    FAIL = "fail"
    """Stop the build."""


class PromptLeakPolicy(str, Enum):
    """What to do when a prompt contains the record's decision or outcome."""

    FAIL = "fail"
    """Stop the build and list the affected tasks."""

    DROP = "drop"
    """Remove the affected tasks and count them in the manifest."""

    WARN = "warn"
    """Keep the tasks and record a warning."""


def _parse_date(value: str, name: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as e:
        raise ResurgoConfigError(
            f"exam.split.{name} {value!r} is not an ISO 8601 date or time."
        ) from e


@dataclass
class SplitParams(BaseParams):
    """How records are divided by time into the four exam splits.

    Records are ordered by decision time and cut into ``train`` (oldest),
    ``calibration``, ``open`` and ``sealed`` (newest), either by share of records
    or at fixed dates. All records of one case go to the split of the case's
    earliest record.
    """

    train_share: float = 0.60
    calibration_share: float = 0.10
    open_share: float = 0.15
    sealed_share: float = 0.15

    train_until: str | None = None
    """When set together with the other two dates, the splits are cut at these
    ISO 8601 times instead of by share: ``train`` holds cases that start before
    ``train_until``, and so on. Times without an offset are read as UTC."""

    calibration_until: str | None = None
    open_until: str | None = None

    min_tasks_per_stratum: int = 30
    """A stratum with fewer scored tasks than this gets a warning, and reports
    show its count without a rate."""

    @property
    def uses_dates(self) -> bool:
        """Whether the splits are cut at fixed dates."""
        return any(
            v is not None
            for v in (self.train_until, self.calibration_until, self.open_until)
        )

    def cutoff_dates(self) -> tuple[datetime, datetime, datetime]:
        """Returns the three cut-off times, in order, timezone-aware."""
        values = (self.train_until, self.calibration_until, self.open_until)
        names = ("train_until", "calibration_until", "open_until")
        parsed = []
        for value, name in zip(values, names):
            assert value is not None
            moment = _parse_date(value, name)
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            parsed.append(moment.astimezone(timezone.utc))
        return parsed[0], parsed[1], parsed[2]

    def __finalize_and_validate__(self) -> None:
        """Validates shares or dates."""
        if self.min_tasks_per_stratum < 1:
            raise ResurgoConfigError("exam.split.min_tasks_per_stratum must be >= 1.")
        if self.uses_dates:
            if None in (self.train_until, self.calibration_until, self.open_until):
                raise ResurgoConfigError(
                    "Set all of exam.split.train_until, calibration_until and "
                    "open_until, or none of them."
                )
            first, second, third = self.cutoff_dates()
            if not first < second <= third:
                raise ResurgoConfigError(
                    "exam.split dates must satisfy train_until < calibration_until "
                    "<= open_until."
                )
            return
        shares = (
            self.train_share,
            self.calibration_share,
            self.open_share,
            self.sealed_share,
        )
        if any(s < 0 or not math.isfinite(s) for s in shares):
            raise ResurgoConfigError("exam.split shares cannot be negative.")
        if not math.isclose(sum(shares), 1.0, abs_tol=1e-6):
            raise ResurgoConfigError(
                f"exam.split shares must add up to 1; they add up to {sum(shares)}."
            )
        if self.train_share <= 0 or self.open_share <= 0 or self.sealed_share <= 0:
            raise ResurgoConfigError(
                "exam.split.train_share, open_share and sealed_share must be "
                "greater than 0."
            )


@dataclass
class ExamBuildParams(BaseParams):
    """How an exam is built from a work spec's records."""

    split: SplitParams = field(default_factory=SplitParams)
    """How records are divided into splits."""

    duplicate_inputs: str = DuplicateInputPolicy.DROP.value
    """What to do with a scored task whose inputs also appear in ``train``:
    ``drop`` (default) or ``fail``."""

    prompt_leak: str = PromptLeakPolicy.FAIL.value
    """What to do when a prompt contains the record's decision or outcome:
    ``fail`` (default), ``drop`` or ``warn``."""

    def __post_init__(self) -> None:
        """Normalizes policy names."""
        self.duplicate_inputs = str(self.duplicate_inputs).strip().lower()
        self.prompt_leak = str(self.prompt_leak).strip().lower()

    @property
    def duplicate_input_policy(self) -> DuplicateInputPolicy:
        """The duplicate-input policy as an enum."""
        return DuplicateInputPolicy(self.duplicate_inputs)

    @property
    def prompt_leak_policy(self) -> PromptLeakPolicy:
        """The prompt-leak policy as an enum."""
        return PromptLeakPolicy(self.prompt_leak)

    def __finalize_and_validate__(self) -> None:
        """Validates policy names."""
        for name, enum_type in (
            ("duplicate_inputs", DuplicateInputPolicy),
            ("prompt_leak", PromptLeakPolicy),
        ):
            valid = [e.value for e in enum_type]
            if getattr(self, name) not in valid:
                raise ResurgoConfigError(
                    f"exam.{name} must be one of {valid}; got {getattr(self, name)!r}."
                )
