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

"""Value comparison shared by the matching graders."""

from __future__ import annotations

import math
import re
from typing import Any

_WHITESPACE = re.compile(r"\s+")


def normalize_text(
    text: str, *, case_sensitive: bool, collapse_whitespace: bool
) -> str:
    """Returns ``text`` trimmed, optionally case-folded and whitespace-collapsed."""
    text = text.strip()
    if collapse_whitespace:
        text = _WHITESPACE.sub(" ", text)
    return text if case_sensitive else text.casefold()


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            number = float(value.strip().replace(",", ""))
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return None


def values_equal(
    actual: Any,
    expected: Any,
    *,
    case_sensitive: bool = False,
    collapse_whitespace: bool = True,
    absolute_tolerance: float = 0.0,
    relative_tolerance: float = 0.0,
) -> bool:
    """Returns whether two JSON values are equal under the given tolerances.

    Strings compare after normalization. Numbers, and numeric strings compared
    with numbers, compare within ``max(absolute_tolerance, relative_tolerance *
    |expected|)``. Lists compare element by element, in order; objects compare
    key by key.
    """
    if isinstance(expected, bool) or isinstance(actual, bool):
        return type(actual) is type(expected) and actual == expected
    expected_number = _as_number(expected) if not isinstance(expected, str) else None
    actual_number = _as_number(actual) if not isinstance(actual, str) else None
    if expected_number is not None or actual_number is not None:
        left = _as_number(actual)
        right = _as_number(expected)
        if left is None or right is None:
            return False
        tolerance = max(absolute_tolerance, relative_tolerance * abs(right))
        return abs(left - right) <= tolerance
    if isinstance(expected, str) and isinstance(actual, str):
        options = {"case_sensitive": case_sensitive}
        return normalize_text(
            actual, collapse_whitespace=collapse_whitespace, **options
        ) == normalize_text(
            expected, collapse_whitespace=collapse_whitespace, **options
        )
    if isinstance(expected, list) and isinstance(actual, list):
        return len(actual) == len(expected) and all(
            values_equal(
                a,
                e,
                case_sensitive=case_sensitive,
                collapse_whitespace=collapse_whitespace,
                absolute_tolerance=absolute_tolerance,
                relative_tolerance=relative_tolerance,
            )
            for a, e in zip(actual, expected)
        )
    if isinstance(expected, dict) and isinstance(actual, dict):
        return set(actual) == set(expected) and all(
            values_equal(
                actual[k],
                expected[k],
                case_sensitive=case_sensitive,
                collapse_whitespace=collapse_whitespace,
                absolute_tolerance=absolute_tolerance,
                relative_tolerance=relative_tolerance,
            )
            for k in expected
        )
    return actual == expected
