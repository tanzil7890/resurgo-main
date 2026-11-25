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

"""Exams: frozen sets of tasks built from work records.

An exam is written once and never changed. Its tasks are split by time into
``train`` (oldest), ``calibration``, ``open`` and ``sealed`` (newest). The
manifest records how the exam was built and hashes every task file, so any later
change to the files is detected.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

import pydantic
from pydantic import ConfigDict, Field, JsonValue

from resurgo.core.types.conversation import Conversation

# Version written into new tasks and manifests.
EXAM_SCHEMA_VERSION = 1


class ExamSplit(str, Enum):
    """The four consecutive time periods of an exam."""

    TRAIN = "train"
    """Oldest records. May be used to train or prompt candidates; never scored."""

    CALIBRATION = "calibration"
    """Used to choose thresholds, such as a confidence cut-off."""

    OPEN = "open"
    """Scored with item-level results, for iterating on a candidate."""

    SEALED = "sealed"
    """Newest records. Scored for the final verdict; aggregate results only."""


# Splits that are scored; their inputs must not also appear in ``train``.
EVALUATION_SPLITS = (ExamSplit.CALIBRATION, ExamSplit.OPEN, ExamSplit.SEALED)


class ReferenceQuality(str, Enum):
    """How far a task's reference decision can be trusted."""

    UNVALIDATED = "unvalidated"
    """The human decision, with no outcome that confirms it."""

    VALIDATED = "validated"
    """The human decision, confirmed by the outcome."""

    CORRECTED = "corrected"
    """The outcome overturned the human decision; the reference is the
    corrected decision."""

    OVERTURNED = "overturned"
    """The outcome overturned the human decision and no corrected decision was
    recorded. The reference is unknown, so the task counts only toward
    agreement with the human team, not toward accuracy."""

    ADJUDICATED = "adjudicated"
    """An expert reviewed the case and set the reference."""


# Reference qualities that count toward validated accuracy.
ACCURACY_QUALITIES = (
    ReferenceQuality.VALIDATED,
    ReferenceQuality.CORRECTED,
    ReferenceQuality.ADJUDICATED,
)


class ExamTask(pydantic.BaseModel):
    """One exam item: the prompt a candidate answers and what to compare with."""

    model_config = ConfigDict(extra="allow")

    schema_version: int = EXAM_SCHEMA_VERSION
    """Schema version of this task."""

    task_id: str
    """Identifier of the task, unique within its exam. Equal to the record id."""

    record_id: str
    """The work record the task was built from."""

    split: ExamSplit
    """The split the task belongs to."""

    prompt: Conversation
    """System and user messages, and tool definitions when the task has tools."""

    reference: JsonValue = None
    """The decision to compare against. None when quality is ``overturned``."""

    reference_quality: ReferenceQuality
    """How far ``reference`` can be trusted."""

    human_decision: JsonValue
    """What the worker decided. Kept even when the reference was corrected."""

    occurred_at: datetime
    """When the worker decided."""

    strata: dict[str, str] = Field(default_factory=dict)
    """Segment labels for breaking results down."""

    case_id: str | None = None
    """Pseudonym of the case; tasks of one case are resampled together."""

    worker_id: str | None = None
    """Pseudonym of the worker who decided."""

    environment_id: str | None = None
    """The tool environment, when the task has tools."""

    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    """Build details, such as the inputs dropped at import."""


class ExamManifest(pydantic.BaseModel):
    """How an exam was built, and the hashes that prove it is unchanged."""

    model_config = ConfigDict(extra="allow")

    schema_version: int = EXAM_SCHEMA_VERSION
    exam_id: str
    parent_exam_id: str | None = None
    work_spec_id: str
    work_spec_hash: str
    """Hash of the work spec the exam was built from."""
    decision_type: str
    choices: list[str] | None = None
    created_at: datetime
    record_time_range: tuple[datetime, datetime] | None = None
    """Decision times of the oldest and newest record used."""
    split_cutoffs: dict[str, datetime] = Field(default_factory=dict)
    """Split name -> decision time of its first task, for every split after
    ``train`` that has tasks."""
    task_counts: dict[str, int] = Field(default_factory=dict)
    reference_quality_counts: dict[str, dict[str, int]] = Field(default_factory=dict)
    """Split -> reference quality -> tasks."""
    excluded_counts: dict[str, int] = Field(default_factory=dict)
    """Reason -> records that did not become tasks."""
    stratum_counts: dict[str, dict[str, dict[str, int]]] = Field(default_factory=dict)
    """Split -> stratum field -> value -> tasks."""
    warnings: list[str] = Field(default_factory=list)
    instructions_hash: str | None = None
    file_hashes: dict[str, str] = Field(default_factory=dict)
    """Task file name -> SHA-256 of its bytes."""
    content_hash: str
    """SHA-256 over every task file hash, in split order."""
    resurgo_version: str | None = None
    git_commit: str | None = None
