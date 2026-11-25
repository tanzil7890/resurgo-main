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

"""Data-quality profile of a work spec's records.

The profile answers whether the records can support a backtest: how many there
are and over what period, how complete the inputs are, which decisions can
ever be checked against an outcome, how many cases were handled more than once
(the raw material of a human baseline), and what the last import dropped.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone

import pydantic
from pydantic import Field

from resurgo.backtest.hashing import input_hash
from resurgo.backtest.records.importer import ImportReport, read_import_reports
from resurgo.backtest.records.record_store import RecordStore
from resurgo.core.configs.params.work_spec_params import DecisionType, FieldRole
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.core.types.work_record import WorkRecord
from resurgo.utils.workspace import Workspace

# A decision value whose share of known outcomes is below this is flagged.
UNOBSERVABLE_OUTCOME_SHARE = 0.05

_MAX_DECISION_VALUES = 50
_OTHER_DECISIONS = "(other)"


class WorkerSummary(pydantic.BaseModel):
    """How records are spread across workers. Counts only."""

    workers: int = 0
    min_records: int = 0
    median_records: float = 0.0
    max_records: int = 0


class RecordProfile(pydantic.BaseModel):
    """Data-quality profile of a work spec's records."""

    work_spec_id: str
    generated_at: datetime
    record_count: int = 0
    first_decision_at: datetime | None = None
    last_decision_at: datetime | None = None
    records_per_month: dict[str, int] = Field(default_factory=dict)
    missing_input_rate: dict[str, float] = Field(default_factory=dict)
    """Input field -> share of records where it has no value."""
    dropped_input_records: dict[str, int] = Field(default_factory=dict)
    """Input field -> records where the point-in-time rules dropped it."""
    decision_counts: dict[str, int] = Field(default_factory=dict)
    decisions_outside_choices: int = 0
    outcome_known_share: float = 0.0
    outcome_known_share_by_decision: dict[str, float] = Field(default_factory=dict)
    unobservable_decisions: list[str] = Field(default_factory=list)
    """Decision values whose correctness can rarely or never be checked."""
    outcome_before_decision: int = 0
    repeat_cases: int = 0
    """Cases handled more than once."""
    records_in_repeat_cases: int = 0
    worker_summary: WorkerSummary = Field(default_factory=WorkerSummary)
    duplicate_inputs_with_different_decisions: int = 0
    """Groups of records with identical inputs but different decisions."""
    strata_counts: dict[str, dict[str, int]] = Field(default_factory=dict)
    last_import: ImportReport | None = None
    flags: list[str] = Field(default_factory=list)
    """Problems a reader should know about, in plain language."""


def decision_key(record: WorkRecord, config: WorkSpecConfig) -> str:
    """Returns a short, stable label for a record's decision."""
    decision = record.decision
    if config.decision.decision_type == DecisionType.CHOICE:
        canonical = config.decision.canonical_choice(decision)
        return canonical if canonical is not None else str(decision)
    text = (
        decision if isinstance(decision, str) else json.dumps(decision, sort_keys=True)
    )
    return text if len(text) <= 80 else text[:77] + "..."


def build_profile(config: WorkSpecConfig, workspace: Workspace) -> RecordProfile:
    """Computes the profile of a work spec's stored records."""
    store = RecordStore(workspace, config.work_spec_id)
    input_fields = config.records.fields_with_role(FieldRole.INPUT)
    is_choice = config.decision.decision_type == DecisionType.CHOICE

    count = 0
    first: datetime | None = None
    last: datetime | None = None
    per_month: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    dropped: Counter[str] = Counter()
    decisions: Counter[str] = Counter()
    decisions_with_outcome: Counter[str] = Counter()
    outside_choices = 0
    with_outcome = 0
    outcome_before = 0
    cases: Counter[str] = Counter()
    workers: Counter[str] = Counter()
    decisions_by_input: dict[str, set[str]] = defaultdict(set)
    strata: dict[str, Counter[str]] = defaultdict(Counter)

    for record in store.iter_records():
        count += 1
        when = record.occurred_at
        first = when if first is None or when < first else first
        last = when if last is None or when > last else last
        per_month[when.strftime("%Y-%m")] += 1
        for name in input_fields:
            if record.inputs.get(name) is None:
                missing[name] += 1
        dropped_names = record.metadata.get("dropped_inputs")
        if isinstance(dropped_names, list):
            for name in dropped_names:
                dropped[str(name)] += 1
        key = decision_key(record, config)
        decisions[key] += 1
        if is_choice and config.decision.canonical_choice(record.decision) is None:
            outside_choices += 1
        if record.outcome:
            with_outcome += 1
            decisions_with_outcome[key] += 1
        if record.outcome_at is not None and record.outcome_at < when:
            outcome_before += 1
        if record.case_id:
            cases[record.case_id] += 1
        if record.worker_id:
            workers[record.worker_id] += 1
        decisions_by_input[input_hash(record.inputs)].add(key)
        for name, value in record.strata.items():
            strata[name][value] += 1

    profile = RecordProfile(
        work_spec_id=config.work_spec_id,
        generated_at=datetime.now(timezone.utc),
        record_count=count,
        first_decision_at=first,
        last_decision_at=last,
        records_per_month=dict(sorted(per_month.items())),
        dropped_input_records=dict(dropped),
        decisions_outside_choices=outside_choices,
        outcome_before_decision=outcome_before,
        strata_counts={name: dict(c.most_common()) for name, c in strata.items()},
    )
    if count:
        profile.missing_input_rate = {
            name: missing[name] / count for name in input_fields
        }
        profile.outcome_known_share = with_outcome / count
    top = decisions.most_common(_MAX_DECISION_VALUES)
    profile.decision_counts = dict(top)
    rest = count - sum(n for _, n in top)
    if rest:
        profile.decision_counts[_OTHER_DECISIONS] = rest
    profile.outcome_known_share_by_decision = {
        key: decisions_with_outcome[key] / n for key, n in decisions.items()
    }
    profile.unobservable_decisions = sorted(
        key
        for key, share in profile.outcome_known_share_by_decision.items()
        if share < UNOBSERVABLE_OUTCOME_SHARE
    )
    repeat = {case: n for case, n in cases.items() if n > 1}
    profile.repeat_cases = len(repeat)
    profile.records_in_repeat_cases = sum(repeat.values())
    if workers:
        per_worker = list(workers.values())
        profile.worker_summary = WorkerSummary(
            workers=len(per_worker),
            min_records=min(per_worker),
            median_records=float(statistics.median(per_worker)),
            max_records=max(per_worker),
        )
    profile.duplicate_inputs_with_different_decisions = sum(
        1 for keys in decisions_by_input.values() if len(keys) > 1
    )
    reports = read_import_reports(workspace, config.work_spec_id)
    profile.last_import = reports[-1] if reports else None
    profile.flags = _flags(profile)

    path = workspace.record_profile_path(config.work_spec_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(profile.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return profile


def _flags(profile: RecordProfile) -> list[str]:
    flags: list[str] = []
    if profile.record_count == 0:
        flags.append("No records are stored. Run the import first.")
        return flags
    for key in profile.unobservable_decisions:
        share = profile.outcome_known_share_by_decision.get(key, 0.0)
        flags.append(
            f"Decision {key!r} has a known outcome in {share:.0%} of its records, so "
            "whether it was right can rarely be checked; reports must say so."
        )
    if profile.outcome_known_share == 0:
        flags.append(
            "No record has an outcome: results can measure agreement with the "
            "human team but not correctness."
        )
    if profile.decisions_outside_choices:
        flags.append(
            f"{profile.decisions_outside_choices} records have a decision outside "
            "the configured choices; they cannot become exam tasks."
        )
    for name, n in sorted(profile.dropped_input_records.items()):
        flags.append(
            f"Input {name!r} was dropped from {n} records because it was not known "
            "at decision time."
        )
    if profile.outcome_before_decision:
        flags.append(
            f"{profile.outcome_before_decision} records have an outcome time before "
            "the decision time; check the time columns."
        )
    if profile.duplicate_inputs_with_different_decisions:
        flags.append(
            f"{profile.duplicate_inputs_with_different_decisions} groups of records "
            "have identical inputs but different decisions."
        )
    if profile.repeat_cases == 0:
        flags.append(
            "No case was handled more than once, so human consistency cannot be "
            "measured from these records."
        )
    last = profile.last_import
    if last is not None:
        for reason, n in sorted(last.rejected.items()):
            flags.append(f"The last import rejected {n} rows: {reason}.")
        if last.records_changed_not_updated:
            flags.append(
                f"The last import found {last.records_changed_not_updated} records "
                "whose stored copy differs from the source; stored records are not "
                "overwritten."
            )
    return flags
