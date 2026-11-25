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

"""Imports source rows into work records.

The importer reads the rows of a work spec's source, keeps only what the worker
could see at decision time, pseudonymizes identities, redacts sensitive text,
and appends the resulting records to the workspace. Nothing is dropped
silently: every rejected row and every dropped input is counted in the
:class:`ImportReport`, which is also appended to the workspace's import log.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

import pydantic
from pydantic import Field

from resurgo.backtest.records.point_in_time import (
    TimestampParseError,
    filter_inputs,
    parse_timestamp,
)
from resurgo.backtest.records.pseudonymize import Pseudonymizer
from resurgo.backtest.records.record_store import RecordStore
from resurgo.backtest.records.sources import read_source_rows
from resurgo.core.configs.params.work_spec_params import DecisionType, FieldRole
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.core.types.work_record import WorkRecord
from resurgo.traces.redaction import Redactor
from resurgo.utils.workspace import Workspace

REJECT_MISSING_ID = "missing_id"
REJECT_DUPLICATE_ID = "duplicate_id_in_source"
REJECT_MISSING_TIME = "missing_decision_time"
REJECT_UNPARSABLE_TIME = "unparsable_decision_time"
REJECT_MISSING_DECISION = "missing_decision"
REJECT_INVALID_VALUE = "invalid_value"

WARN_UNPARSABLE_OUTCOME_TIME = "unparsable_outcome_time"
WARN_OUTCOME_BEFORE_DECISION = "outcome_before_decision"
WARN_INVALID_JSON_DECISION = "decision_not_valid_json"

# Stratum label used when a stratum field has no value.
MISSING_STRATUM = "(missing)"

_BATCH_SIZE = 10_000


class ImportReport(pydantic.BaseModel):
    """What one import did."""

    work_spec_id: str
    source_path: str
    started_at: datetime
    finished_at: datetime | None = None
    rows_read: int = 0
    records_written: int = 0
    records_already_present: int = 0
    records_changed_not_updated: int = 0
    changed_record_ids_sample: list[str] = Field(default_factory=list)
    rejected: dict[str, int] = Field(default_factory=dict)
    """Reason -> rows rejected."""
    dropped_inputs: dict[str, int] = Field(default_factory=dict)
    """``field:reason`` -> inputs dropped by the point-in-time rules."""
    warnings: dict[str, int] = Field(default_factory=dict)
    """Problem -> rows imported with that problem."""
    redactions: dict[str, int] = Field(default_factory=dict)
    """Pattern or dropped field -> replacements made."""

    @property
    def rows_rejected(self) -> int:
        """Rows that did not become records."""
        return sum(self.rejected.values())


class _RowConverter:
    """Turns source rows into work records for one work spec."""

    def __init__(self, config: WorkSpecConfig) -> None:
        records = config.records
        self._config = config
        self._tz = ZoneInfo(records.timezone)
        self._time_format = records.time_format
        self._id_field = records.fields_with_role(FieldRole.ID)[0]
        self._time_field = records.fields_with_role(FieldRole.TIME)[0]
        self._decision_field = records.fields_with_role(FieldRole.DECISION)[0]
        self._input_fields = records.fields_with_role(FieldRole.INPUT)
        self._outcome_fields = records.fields_with_role(FieldRole.OUTCOME)
        self._stratum_fields = records.fields_with_role(FieldRole.STRATUM)
        outcome_time = records.fields_with_role(FieldRole.OUTCOME_TIME)
        worker = records.fields_with_role(FieldRole.WORKER)
        case = records.fields_with_role(FieldRole.CASE)
        self._outcome_time_field = outcome_time[0] if outcome_time else None
        self._worker_field = worker[0] if worker else None
        self._case_field = case[0] if case else None
        self._available_at = {
            name: mapping.available_at_field
            for name, mapping in records.fields.items()
            if mapping.available_at_field
        }
        privacy = config.privacy
        needs_key = bool(
            self._worker_field or self._case_field or privacy.pseudonymize_record_ids
        )
        self._pseudonymizer = (
            Pseudonymizer.from_env(privacy.pseudonym_key_env) if needs_key else None
        )
        self.redactor = Redactor.from_params(privacy.redaction)
        self.rejected: Counter[str] = Counter()
        self.dropped_inputs: Counter[str] = Counter()
        self.warnings: Counter[str] = Counter()
        self._seen_ids: set[str] = set()

    def _pseudonym(self, value: Any, namespace: str) -> str | None:
        assert self._pseudonymizer is not None
        return self._pseudonymizer.pseudonym(value, namespace)

    def _parse_decision(self, value: Any) -> Any:
        if self._config.decision.decision_type == DecisionType.JSON and isinstance(
            value, str
        ):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                self.warnings[WARN_INVALID_JSON_DECISION] += 1
        return value

    def convert(self, row: Mapping[str, Any]) -> WorkRecord | None:
        """Returns the record for ``row``, or None if the row is rejected."""
        source_id = row.get(self._id_field)
        if source_id is None or not str(source_id).strip():
            self.rejected[REJECT_MISSING_ID] += 1
            return None
        source_id = str(source_id).strip()
        if source_id in self._seen_ids:
            self.rejected[REJECT_DUPLICATE_ID] += 1
            return None
        self._seen_ids.add(source_id)

        try:
            occurred_at = parse_timestamp(
                row.get(self._time_field), tz=self._tz, time_format=self._time_format
            )
        except TimestampParseError:
            self.rejected[REJECT_UNPARSABLE_TIME] += 1
            return None
        if occurred_at is None:
            self.rejected[REJECT_MISSING_TIME] += 1
            return None

        decision = row.get(self._decision_field)
        if decision is None:
            self.rejected[REJECT_MISSING_DECISION] += 1
            return None
        decision = self._parse_decision(decision)

        filtered = filter_inputs(
            row,
            input_fields=self._input_fields,
            available_at_fields=self._available_at,
            decision_time=occurred_at,
            tz=self._tz,
            time_format=self._time_format,
        )
        for name, reason in filtered.dropped.items():
            self.dropped_inputs[f"{name}:{reason}"] += 1

        outcome = {
            name: row[name]
            for name in self._outcome_fields
            if row.get(name) is not None
        }
        outcome_at = None
        if self._outcome_time_field is not None:
            try:
                outcome_at = parse_timestamp(
                    row.get(self._outcome_time_field),
                    tz=self._tz,
                    time_format=self._time_format,
                )
            except TimestampParseError:
                self.warnings[WARN_UNPARSABLE_OUTCOME_TIME] += 1
            if outcome_at is not None and outcome_at < occurred_at:
                self.warnings[WARN_OUTCOME_BEFORE_DECISION] += 1

        record_id = (
            self._pseudonym(source_id, "record")
            if self._config.privacy.pseudonymize_record_ids
            else source_id
        )
        metadata: dict[str, Any] = {}
        if filtered.dropped:
            metadata["dropped_inputs"] = sorted(filtered.dropped)
        try:
            return WorkRecord(
                record_id=str(record_id),
                work_spec_id=self._config.work_spec_id,
                occurred_at=occurred_at,
                inputs=self.redactor.redact_value(filtered.inputs),
                decision=self.redactor.redact_value(decision),
                outcome=self.redactor.redact_value(outcome) if outcome else None,
                outcome_at=outcome_at,
                worker_id=(
                    self._pseudonym(row.get(self._worker_field), "worker")
                    if self._worker_field
                    else None
                ),
                case_id=(
                    self._pseudonym(row.get(self._case_field), "case")
                    if self._case_field
                    else None
                ),
                strata={
                    name: MISSING_STRATUM if row.get(name) is None else str(row[name])
                    for name in self._stratum_fields
                },
                metadata=metadata,
            )
        except pydantic.ValidationError:
            self.rejected[REJECT_INVALID_VALUE] += 1
            return None


def _batched(items: Iterable[WorkRecord], size: int) -> Iterator[list[WorkRecord]]:
    batch: list[WorkRecord] = []
    for item in items:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def import_records(
    config: WorkSpecConfig,
    workspace: Workspace | None = None,
    *,
    limit: int | None = None,
    rows: Iterable[Mapping[str, Any]] | None = None,
) -> ImportReport:
    """Imports the records of a work spec into its workspace.

    Args:
        config: The work spec. Validated by this function.
        workspace: Target workspace. Defaults to the one in ``config``.
        limit: Read at most this many source rows.
        rows: Rows to import instead of reading ``config.records.path``.

    Returns:
        The import report, also appended to the workspace's import log.

    Raises:
        ResurgoConfigError: If the config is invalid, the source cannot be read,
            or a pseudonym key is needed and not set.
    """
    config.finalize_and_validate()
    if workspace is None:
        workspace = Workspace.from_params(
            config.workspace, default_project=config.work_spec_id
        )
    report = ImportReport(
        work_spec_id=config.work_spec_id,
        source_path=config.records.path,
        started_at=datetime.now(timezone.utc),
    )
    converter = _RowConverter(config)
    store = RecordStore(workspace, config.work_spec_id)

    source = rows if rows is not None else read_source_rows(config.records)

    def _records() -> Iterator[WorkRecord]:
        for index, row in enumerate(source):
            if limit is not None and index >= limit:
                return
            report.rows_read += 1
            record = converter.convert(row)
            if record is not None:
                yield record

    for batch in _batched(_records(), _BATCH_SIZE):
        result = store.append(batch)
        report.records_written += result.written
        report.records_already_present += result.already_present
        report.records_changed_not_updated += len(result.changed)
        room = 20 - len(report.changed_record_ids_sample)
        report.changed_record_ids_sample.extend(result.changed[: max(room, 0)])

    report.rejected = dict(converter.rejected)
    report.dropped_inputs = dict(converter.dropped_inputs)
    report.warnings = dict(converter.warnings)
    report.redactions = dict(converter.redactor.counts)
    report.finished_at = datetime.now(timezone.utc)

    log_path = workspace.import_log_path(config.work_spec_id)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(report.model_dump_json() + "\n")
    return report


def read_import_reports(workspace: Workspace, work_spec_id: str) -> list[ImportReport]:
    """Returns every import report of a work spec, oldest first."""
    path = workspace.import_log_path(work_spec_id)
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as handle:
        return [
            ImportReport.model_validate_json(line) for line in handle if line.strip()
        ]
