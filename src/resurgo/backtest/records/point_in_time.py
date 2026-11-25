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

"""Point-in-time rules: a record may only hold what was known when it was decided.

Only fields with role ``input`` reach a record's inputs. An input that declares
``available_at_field`` keeps its value only when that time is at or before the
decision time; otherwise the value is dropped and the drop is reported. A record
without a usable decision time is rejected, because nothing can be checked
against it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

# Reason for dropping an input that became known after the decision.
DROP_LATE = "known_after_decision"

# Reason for dropping an input whose availability time is missing.
DROP_UNKNOWN_AVAILABILITY = "availability_time_missing"

# Reason for dropping an input whose availability time cannot be parsed.
DROP_UNPARSABLE_AVAILABILITY = "availability_time_unparsable"

# Numeric timestamps above this are read as milliseconds, below as seconds.
_EPOCH_MILLISECONDS_THRESHOLD = 100_000_000_000


class TimestampParseError(ValueError):
    """Raised when a value is present but is not a recognizable timestamp."""


def parse_timestamp(
    value: Any, *, tz: ZoneInfo | timezone, time_format: str | None = None
) -> datetime | None:
    """Parses a timestamp and returns it in UTC.

    Strings are parsed with ``time_format`` when given, else as ISO 8601, else
    with pandas' parser. Numbers are Unix time in seconds, or in milliseconds
    when larger than 1e11. A timestamp without an offset is read in ``tz``.

    Returns:
        The timestamp in UTC, or None when the value is missing.

    Raises:
        TimestampParseError: If the value is present but cannot be parsed.
    """
    if value is None:
        return None
    parsed: datetime
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime(value.year, value.month, value.day)
    elif isinstance(value, bool):
        raise TimestampParseError(f"{value!r} is not a timestamp.")
    elif isinstance(value, int | float):
        seconds = float(value)
        if abs(seconds) > _EPOCH_MILLISECONDS_THRESHOLD:
            seconds /= 1000.0
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc)
        except (OverflowError, OSError, ValueError) as e:
            raise TimestampParseError(f"{value!r} is not a valid Unix time.") from e
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        parsed = _parse_text(text, time_format)
    else:
        raise TimestampParseError(f"{value!r} is not a timestamp.")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=tz)
    return parsed.astimezone(timezone.utc)


def _parse_text(text: str, time_format: str | None) -> datetime:
    if time_format:
        try:
            return datetime.strptime(text, time_format)
        except ValueError as e:
            raise TimestampParseError(
                f"{text!r} does not match time_format {time_format!r}."
            ) from e
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        pass
    import pandas as pd

    try:
        result = pd.to_datetime(text)
    except (ValueError, TypeError, OverflowError) as e:
        raise TimestampParseError(f"{text!r} is not a recognizable timestamp.") from e
    if result is pd.NaT:
        raise TimestampParseError(f"{text!r} is not a recognizable timestamp.")
    return result.to_pydatetime()


@dataclass
class InputFilterResult:
    """Inputs that passed the point-in-time rules, and the ones that did not."""

    inputs: dict[str, Any] = field(default_factory=dict)
    """Input values; a dropped input is present with value None."""

    dropped: dict[str, str] = field(default_factory=dict)
    """Dropped input name -> reason."""


def filter_inputs(
    row: Mapping[str, Any],
    *,
    input_fields: Sequence[str],
    available_at_fields: Mapping[str, str],
    decision_time: datetime,
    tz: ZoneInfo | timezone,
    time_format: str | None = None,
) -> InputFilterResult:
    """Applies the point-in-time rules to one source row.

    Args:
        row: The source row.
        input_fields: Names of the fields with role ``input``.
        available_at_fields: Input name -> column holding when it became known.
        decision_time: When the worker decided, in UTC.
        tz: Time zone of availability times without an offset.
        time_format: ``strptime`` format of availability times, if fixed.

    Returns:
        The kept inputs and the dropped ones with their reasons. Inputs without
        an availability column are kept as they are.
    """
    result = InputFilterResult()
    for name in input_fields:
        value = row.get(name)
        availability_column = available_at_fields.get(name)
        if availability_column is not None and value is not None:
            try:
                available_at = parse_timestamp(
                    row.get(availability_column), tz=tz, time_format=time_format
                )
            except TimestampParseError:
                result.dropped[name] = DROP_UNPARSABLE_AVAILABILITY
                value = None
            else:
                if available_at is None:
                    result.dropped[name] = DROP_UNKNOWN_AVAILABILITY
                    value = None
                elif available_at > decision_time:
                    result.dropped[name] = DROP_LATE
                    value = None
        result.inputs[name] = value
    return result
