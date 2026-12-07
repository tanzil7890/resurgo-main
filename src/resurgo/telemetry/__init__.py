# Copyright 2025 - Oumi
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

"""Telemetry module for Resurgo usage analytics.

This module provides anonymous usage telemetry to help improve Resurgo.
Analytics is enabled by default but can be disabled by setting
the environment variable DO_NOT_TRACK=1.

Use `TelemetryManager.capture_operation()` to track operations with
automatic timing, success/failure, and exception capture.

For more information, see: https://tanzil7890.github.io/resurgo-main/about/telemetry.html
"""

from resurgo.telemetry.manager import TelemetryManager

__all__ = [
    "TelemetryManager",
]
