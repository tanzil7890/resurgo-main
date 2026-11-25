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

"""Importing work records and profiling their quality."""

from resurgo.backtest.records.importer import (
    ImportReport,
    import_records,
    read_import_reports,
)
from resurgo.backtest.records.profile import RecordProfile, build_profile
from resurgo.backtest.records.record_store import AppendResult, RecordStore

__all__ = [
    "AppendResult",
    "ImportReport",
    "RecordProfile",
    "RecordStore",
    "build_profile",
    "import_records",
    "read_import_reports",
]
