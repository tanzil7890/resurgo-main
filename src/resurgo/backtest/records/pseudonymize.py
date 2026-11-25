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

"""Keyed pseudonyms for worker, case and record identifiers.

A pseudonym is an HMAC-SHA-256 of the original identifier under a secret key.
The same key always gives the same pseudonym, so records stay linkable across
imports; without the key, the original identifier cannot be recovered or
confirmed by guessing. The key is read from an environment variable and is
never written anywhere.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any

from resurgo.exceptions import ResurgoConfigError

# Shortest key accepted, in characters.
MIN_KEY_LENGTH = 16

_PREFIXES = {"worker": "w", "case": "c", "record": "r"}


class Pseudonymizer:
    """Turns identifiers into stable, unlinkable-without-the-key pseudonyms."""

    def __init__(self, key: str | bytes) -> None:
        """Creates a pseudonymizer.

        Raises:
            ResurgoConfigError: If the key is shorter than MIN_KEY_LENGTH.
        """
        key_bytes = key.encode("utf-8") if isinstance(key, str) else key
        if len(key_bytes) < MIN_KEY_LENGTH:
            raise ResurgoConfigError(
                f"The pseudonym key must be at least {MIN_KEY_LENGTH} characters."
            )
        self._key = key_bytes

    @classmethod
    def from_env(cls, env_var: str) -> Pseudonymizer:
        """Creates a pseudonymizer from the key in environment variable ``env_var``.

        Raises:
            ResurgoConfigError: If the variable is unset or the key is too short.
        """
        key = os.environ.get(env_var)
        if not key:
            raise ResurgoConfigError(
                f"Environment variable {env_var} is not set. It must hold a secret "
                "key used to pseudonymize worker and case identifiers, for example "
                f"`export {env_var}=$(openssl rand -hex 32)`. Keep the same key for "
                "every import of a project, and do not store it in the workspace."
            )
        return cls(key)

    def pseudonym(self, value: Any, namespace: str) -> str | None:
        """Returns the pseudonym of ``value``, or None when it is missing.

        Args:
            value: The identifier. Converted to a trimmed string.
            namespace: ``worker``, ``case`` or ``record``. The same identifier
                gets different pseudonyms in different namespaces.
        """
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        prefix = _PREFIXES.get(namespace, namespace[:1] or "x")
        message = f"{namespace}\x00{text}".encode()
        digest = hmac.new(self._key, message, hashlib.sha256).hexdigest()[:20]
        return f"{prefix}_{digest}"
