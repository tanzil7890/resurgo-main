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

"""Builds a frozen exam from a work spec's records.

The build turns every usable record into a task, splits the tasks by time,
removes scored tasks whose inputs also appear in the training split, checks that
no prompt contains its own decision or outcome, and writes the exam atomically:
the exam directory appears complete or not at all. Task files and the manifest
are made read-only, and the manifest hashes every file so later changes are
detected when the exam is loaded.
"""

from __future__ import annotations

import re
import shutil
import stat
import uuid
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from resurgo.backtest.exams.exam_store import (
    Exam,
    combined_hash,
    exam_exists,
    file_sha256,
    list_exams,
    load_exam,
)
from resurgo.backtest.exams.prompt_renderer import PromptRenderer
from resurgo.backtest.exams.references import ReferenceResolver
from resurgo.backtest.exams.splitter import assign_splits
from resurgo.backtest.hashing import input_hash, near_duplicate_hash
from resurgo.backtest.records.record_store import RecordStore
from resurgo.core.configs.params.backtest_params import (
    DuplicateInputPolicy,
    PromptLeakPolicy,
)
from resurgo.core.configs.params.work_spec_params import DecisionType
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.core.types.exam import (
    EVALUATION_SPLITS,
    ExamManifest,
    ExamSplit,
    ExamTask,
)
from resurgo.core.types.work_record import WorkRecord
from resurgo.exceptions import ResurgoConfigError
from resurgo.utils.git_utils import get_git_revision_hash
from resurgo.utils.logging import logger
from resurgo.utils.version_utils import get_resurgo_version
from resurgo.utils.workspace import Workspace, validate_identifier

EXCLUDE_DUPLICATE_OF_TRAIN = "duplicate_of_train_input"
EXCLUDE_PROMPT_LEAK = "prompt_contains_decision_or_outcome"
WARN_NEAR_DUPLICATE = "near_duplicate_of_train_input"

# Shortest decision or outcome text the leak scan looks for. Shorter strings
# match ordinary words too often to mean anything.
MIN_LEAK_LENGTH = 8

_WHITESPACE = re.compile(r"\s+")
_READ_ONLY = stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH


@dataclass
class ExamBuildResult:
    """A built exam and what the build found."""

    exam: Exam
    manifest: ExamManifest
    warnings: list[str] = field(default_factory=list)


def default_exam_id(work_spec_id: str) -> str:
    """Returns an exam id made of the work spec id and the current UTC time."""
    return f"{work_spec_id}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"


def _normalize(text: str) -> str:
    return _WHITESPACE.sub(" ", text.casefold()).strip()


def _string_leaves(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _string_leaves(item)
    elif isinstance(value, list):
        for item in value:
            yield from _string_leaves(item)


class _PromptLeakChecker:
    """Finds prompts that contain their own decision or outcome text.

    Field roles already keep decisions and outcomes out of templates. This scan
    catches the remaining case: a decision copied into a free-text input, such
    as a note that says what was decided. Labels shared by many records, such as
    choice labels and outcome rule values, are not searched for, because their
    presence in an input does not reveal the answer.
    """

    def __init__(self, config: WorkSpecConfig) -> None:
        self._config = config
        self._is_choice = config.decision.decision_type == DecisionType.CHOICE
        skip = {_normalize(c) for c in config.decision.choices or []}
        for rules in (config.outcome.confirms_when, config.outcome.overturns_when):
            for values in rules.values():
                skip.update(_normalize(str(v)) for v in values if v is not None)
        self._skip = skip

    def find(self, record: WorkRecord, renderer: PromptRenderer) -> list[str]:
        """Returns the names of the fields whose text appears in the prompt."""
        system, user = renderer.render_text(record, include_instructions=False)
        haystack = _normalize(f"{system}\n{user}")
        candidates: list[tuple[str, Any]] = []
        if not self._is_choice:
            candidates.append(("decision", record.decision))
        for name, value in (record.outcome or {}).items():
            candidates.append((f"outcome.{name}", value))
        leaked = []
        for name, value in candidates:
            for text in _string_leaves(value):
                needle = _normalize(text)
                if (
                    len(needle) >= MIN_LEAK_LENGTH
                    and needle not in self._skip
                    and needle in haystack
                ):
                    leaked.append(name)
                    break
        return leaked


def _make_read_only(path: Path) -> None:
    path.chmod(_READ_ONLY)


def build_exam(
    config: WorkSpecConfig,
    workspace: Workspace | None = None,
    *,
    exam_id: str | None = None,
    parent_exam_id: str | None = None,
    records: Sequence[WorkRecord] | None = None,
    renderer: PromptRenderer | None = None,
) -> ExamBuildResult:
    """Builds and freezes an exam from a work spec's stored records.

    Args:
        config: The work spec. Validated by this function.
        workspace: Where the records are and the exam is written. Defaults to
            the workspace in ``config``.
        exam_id: Id of the new exam. Defaults to the work spec id and the time.
        parent_exam_id: The exam this one replaces. Defaults to the newest exam
            of the same work spec, if any.
        records: Records to use instead of the stored ones.
        renderer: Prompt renderer to use instead of one built from ``config``.

    Returns:
        The built exam, its manifest and the build warnings.

    Raises:
        ResurgoConfigError: If the exam already exists, there are no records, a
            prompt leaks its answer under the ``fail`` policy, or a scored task
            duplicates a training input under the ``fail`` policy.
    """
    config.finalize_and_validate()
    if workspace is None:
        workspace = Workspace.from_params(
            config.workspace, default_project=config.work_spec_id
        )
    exam_id = validate_identifier(
        exam_id or default_exam_id(config.work_spec_id), "exam id"
    )
    if exam_exists(workspace, exam_id):
        raise ResurgoConfigError(
            f"Exam {exam_id!r} already exists. Exams are immutable: choose a new "
            "exam id to build again."
        )
    if parent_exam_id is not None:
        load_exam(workspace, parent_exam_id, verify=False)
    else:
        same_spec = [
            m for m in list_exams(workspace) if m.work_spec_id == config.work_spec_id
        ]
        parent_exam_id = same_spec[-1].exam_id if same_spec else None

    if records is None:
        records = list(RecordStore(workspace, config.work_spec_id).iter_records())
    if not records:
        raise ResurgoConfigError(
            f"No records for work spec {config.work_spec_id!r}. Run "
            "`resurgo backtest records import` first."
        )
    renderer = renderer or PromptRenderer(config)
    resolver = ReferenceResolver(config)
    leak_checker = _PromptLeakChecker(config)
    leak_policy = config.exam.prompt_leak_policy
    assignment = assign_splits(records, config.exam.split)

    excluded: Counter[str] = Counter()
    notes: Counter[str] = Counter()
    leaks: list[tuple[str, list[str]]] = []
    tasks: list[ExamTask] = []
    inputs_by_record: dict[str, dict[str, Any]] = {}
    for record in sorted(records, key=lambda r: (r.occurred_at, r.record_id)):
        resolved = resolver.resolve(record)
        if resolved.excluded is not None:
            excluded[resolved.excluded] += 1
            continue
        if resolved.note:
            notes[resolved.note] += 1
        leaked_fields = leak_checker.find(record, renderer)
        if leaked_fields:
            leaks.append((record.record_id, leaked_fields))
            if leak_policy == PromptLeakPolicy.DROP:
                excluded[EXCLUDE_PROMPT_LEAK] += 1
                continue
        metadata: dict[str, Any] = {}
        dropped = record.metadata.get("dropped_inputs")
        if dropped:
            metadata["dropped_inputs"] = dropped
        if resolved.note:
            metadata["reference_note"] = resolved.note
        assert resolved.quality is not None
        tasks.append(
            ExamTask(
                task_id=record.record_id,
                record_id=record.record_id,
                split=assignment.splits[record.record_id],
                prompt=renderer.render(record),
                reference=resolved.reference,
                reference_quality=resolved.quality,
                human_decision=resolved.human_decision,
                occurred_at=record.occurred_at,
                strata=dict(record.strata),
                case_id=record.case_id,
                worker_id=record.worker_id,
                metadata=metadata,
            )
        )
        inputs_by_record[record.record_id] = record.inputs

    warnings: list[str] = []
    if leaks:
        sample = ", ".join(f"{rid} ({'/'.join(f)})" for rid, f in leaks[:5])
        message = (
            f"{len(leaks)} prompts contain their own decision or outcome text, for "
            f"example: {sample}. A free-text input probably records the answer; "
            "change that field's role, or set exam.prompt_leak."
        )
        if leak_policy == PromptLeakPolicy.FAIL:
            raise ResurgoConfigError(message)
        warnings.append(message)

    tasks, near_duplicates = _remove_train_duplicates(
        tasks, inputs_by_record, config.exam.duplicate_input_policy, excluded
    )
    if near_duplicates:
        warnings.append(
            f"{near_duplicates} scored tasks are near duplicates of training inputs "
            "(same text apart from numbers and punctuation)."
        )
    if notes:
        for note, count in sorted(notes.items()):
            warnings.append(f"{count} tasks: {note.replace('_', ' ')}.")

    manifest = _write_exam(
        workspace,
        config,
        exam_id=exam_id,
        parent_exam_id=parent_exam_id,
        tasks=tasks,
        cutoffs=assignment.cutoffs,
        excluded=excluded,
        warnings=warnings,
        instructions_hash=renderer.instructions_hash,
    )
    for warning in manifest.warnings:
        logger.warning(warning)
    return ExamBuildResult(
        exam=load_exam(workspace, exam_id),
        manifest=manifest,
        warnings=manifest.warnings,
    )


def _remove_train_duplicates(
    tasks: list[ExamTask],
    inputs_by_record: dict[str, dict[str, Any]],
    policy: DuplicateInputPolicy,
    excluded: Counter[str],
) -> tuple[list[ExamTask], int]:
    train_exact = set()
    train_near = set()
    for task in tasks:
        if task.split == ExamSplit.TRAIN:
            inputs = inputs_by_record[task.record_id]
            train_exact.add(input_hash(inputs))
            train_near.add(near_duplicate_hash(inputs))
    kept: list[ExamTask] = []
    duplicates: list[str] = []
    near = 0
    for task in tasks:
        if task.split in EVALUATION_SPLITS:
            inputs = inputs_by_record[task.record_id]
            if input_hash(inputs) in train_exact:
                duplicates.append(task.task_id)
                if policy == DuplicateInputPolicy.DROP:
                    excluded[EXCLUDE_DUPLICATE_OF_TRAIN] += 1
                    continue
            elif near_duplicate_hash(inputs) in train_near:
                near += 1
        kept.append(task)
    if duplicates and policy == DuplicateInputPolicy.FAIL:
        raise ResurgoConfigError(
            f"{len(duplicates)} scored tasks have the same inputs as a training "
            f"task, for example {duplicates[:5]}. Set exam.duplicate_inputs to "
            "'drop' to remove them from the scored splits."
        )
    return kept, near


def _write_exam(
    workspace: Workspace,
    config: WorkSpecConfig,
    *,
    exam_id: str,
    parent_exam_id: str | None,
    tasks: list[ExamTask],
    cutoffs: dict[str, datetime],
    excluded: Counter[str],
    warnings: list[str],
    instructions_hash: str | None,
) -> ExamManifest:
    by_split: dict[ExamSplit, list[ExamTask]] = {split: [] for split in ExamSplit}
    for task in tasks:
        by_split[task.split].append(task)

    quality_counts: dict[str, dict[str, int]] = {}
    stratum_counts: dict[str, dict[str, dict[str, int]]] = {}
    min_tasks = config.exam.split.min_tasks_per_stratum
    for split, split_tasks in by_split.items():
        quality = Counter(t.reference_quality.value for t in split_tasks)
        quality_counts[split.value] = dict(sorted(quality.items()))
        strata: dict[str, Counter[str]] = defaultdict(Counter)
        for task in split_tasks:
            for name, value in task.strata.items():
                strata[name][value] += 1
        stratum_counts[split.value] = {
            name: dict(sorted(counts.items())) for name, counts in strata.items()
        }
        if split in (ExamSplit.OPEN, ExamSplit.SEALED):
            if len(split_tasks) < min_tasks:
                warnings.append(
                    f"The {split.value} split has {len(split_tasks)} tasks, fewer "
                    f"than min_tasks_per_stratum ({min_tasks})."
                )
            for name, counts in sorted(strata.items()):
                small = sorted(v for v, n in counts.items() if n < min_tasks)
                if small:
                    warnings.append(
                        f"In the {split.value} split, {name}={small} have fewer "
                        f"than {min_tasks} tasks; reports will show their counts "
                        "without rates."
                    )

    exams_root = workspace.exams_root
    exams_root.mkdir(parents=True, exist_ok=True)
    staging = exams_root / f".{exam_id}.building-{uuid.uuid4().hex}"
    staging.mkdir()
    try:
        file_hashes: dict[str, str] = {}
        for split in ExamSplit:
            name = f"tasks_{split.value}.jsonl"
            path = staging / name
            with path.open("w", encoding="utf-8") as handle:
                for task in by_split[split]:
                    handle.write(task.model_dump_json(exclude_none=True) + "\n")
            file_hashes[name] = file_sha256(path)
        times = [task.occurred_at for task in tasks]
        manifest = ExamManifest(
            exam_id=exam_id,
            parent_exam_id=parent_exam_id,
            work_spec_id=config.work_spec_id,
            work_spec_hash=config.content_hash(),
            decision_type=config.decision.type,
            choices=list(config.decision.choices) if config.decision.choices else None,
            created_at=datetime.now(timezone.utc),
            record_time_range=(min(times), max(times)) if times else None,
            split_cutoffs=dict(cutoffs),
            task_counts={s.value: len(by_split[s]) for s in ExamSplit},
            reference_quality_counts=quality_counts,
            excluded_counts=dict(sorted(excluded.items())),
            stratum_counts=stratum_counts,
            warnings=warnings,
            instructions_hash=instructions_hash,
            file_hashes=file_hashes,
            content_hash=combined_hash(file_hashes),
            resurgo_version=get_resurgo_version(),
            git_commit=get_git_revision_hash(),
        )
        (staging / "manifest.json").write_text(
            manifest.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
        for path in staging.iterdir():
            _make_read_only(path)
        (staging / "usage").mkdir()
        final = workspace.exam_dir(exam_id)
        try:
            staging.rename(final)
        except OSError as e:
            raise ResurgoConfigError(
                f"Exam {exam_id!r} could not be created; another build may have "
                f"created it first: {e}"
            ) from e
    except BaseException:
        if staging.exists():
            for path in staging.iterdir():
                if path.is_file():
                    path.chmod(stat.S_IRUSR | stat.S_IWUSR)
            shutil.rmtree(staging, ignore_errors=True)
        raise
    return manifest
