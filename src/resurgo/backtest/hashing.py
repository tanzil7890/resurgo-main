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

"""Stable hashes of record inputs, used to find duplicates and leaks."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

_WHITESPACE = re.compile(r"\s+")
_NEAR_DUPLICATE_NOISE = re.compile(r"[\d\W_]+")


def _normalize(value: Any, *, aggressive: bool) -> Any:
    if isinstance(value, str):
        text = value.casefold()
        if aggressive:
            text = _NEAR_DUPLICATE_NOISE.sub(" ", text)
        return _WHITESPACE.sub(" ", text).strip()
    if isinstance(value, Mapping):
        return {str(k): _normalize(v, aggressive=aggressive) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_normalize(v, aggressive=aggressive) for v in value]
    if aggressive and isinstance(value, int | float) and not isinstance(value, bool):
        return None
    return value


def canonical_json(value: Any) -> str:
    """Returns JSON with sorted keys and no insignificant whitespace."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(text: str) -> str:
    """Returns the SHA-256 hex digest of ``text``."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def input_hash(inputs: Mapping[str, Any]) -> str:
    """Returns a hash equal for inputs that differ only in case or whitespace."""
    return sha256_hex(canonical_json(_normalize(dict(inputs), aggressive=False)))


def near_duplicate_hash(inputs: Mapping[str, Any]) -> str:
    """Returns a hash that also ignores digits, numbers and punctuation.

    Inputs that share this hash but not :func:`input_hash` are near duplicates,
    such as the same message with a different reference number.
    """
    return sha256_hex(canonical_json(_normalize(dict(inputs), aggressive=True)))
