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

"""Shared building blocks for recorded work: redaction today, traces later.

This package must stay light: it imports only ``resurgo.core.types``,
``resurgo.utils`` and the standard library, so it can be split into a thin
client package in the future.
"""

from resurgo.traces.redaction import BUILTIN_PATTERNS, Redactor

__all__ = ["BUILTIN_PATTERNS", "Redactor"]
