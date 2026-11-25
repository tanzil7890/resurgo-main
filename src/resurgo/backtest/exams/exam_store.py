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

"""Reading frozen exams and recording how their sealed split is used.

An exam's task files and manifest are never changed after the build. Loading an
exam recomputes every file hash and refuses an exam whose files no longer match
its manifest. The only thing that changes over an exam's life is the log of how
often its sealed split was scored, kept in a separate ``usage`` directory.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

from resurgo.core.types.exam import ExamManifest, ExamSplit, ExamTask
from resurgo.exceptions import ResurgoConfigError
from resurgo.utils.workspace import Workspace


class ExamIntegrityError(ResurgoConfigError):
    """Raised when an exam's files do not match its manifest."""


def file_sha256(path: Path) -> str:
    """Returns the SHA-256 of a file's bytes."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def combined_hash(file_hashes: dict[str, str]) -> str:
    """Returns the exam content hash: SHA-256 over the file hashes, in split order."""
    lines = [
        f"{name}:{file_hashes[name]}\n"
        for name in (f"tasks_{split.value}.jsonl" for split in ExamSplit)
        if name in file_hashes
    ]
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


class Exam:
    """A loaded exam."""

    def __init__(self, workspace: Workspace, manifest: ExamManifest) -> None:
        """Wraps ``manifest`` of an exam stored in ``workspace``."""
        self.workspace = workspace
        self.manifest = manifest

    @property
    def exam_id(self) -> str:
        """The exam id."""
        return self.manifest.exam_id

    def iter_tasks(self, split: ExamSplit | str) -> Iterator[ExamTask]:
        """Yields the tasks of one split in stored order."""
        split = ExamSplit(split)
        path = self.workspace.exam_tasks_path(self.exam_id, split.value)
        if not path.is_file():
            return
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    yield ExamTask.model_validate_json(line)

    def tasks(self, split: ExamSplit | str) -> list[ExamTask]:
        """Returns the tasks of one split."""
        return list(self.iter_tasks(split))

    def record_ids(self, split: ExamSplit | str) -> set[str]:
        """Returns the record ids of one split."""
        return {task.record_id for task in self.iter_tasks(split)}

    def sealed_uses(self) -> list[dict]:
        """Returns one entry per scoring of the sealed split, oldest first."""
        path = self.workspace.exam_sealed_log_path(self.exam_id)
        if not path.is_file():
            return []
        with path.open(encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def record_sealed_use(self, run_id: str, note: str | None = None) -> int:
        """Records one scoring of the sealed split and returns the new count."""
        path = self.workspace.exam_sealed_log_path(self.exam_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "run_id": run_id,
            "scored_at": datetime.now(timezone.utc).isoformat(),
            "note": note,
        }
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        return len(self.sealed_uses())


def exam_exists(workspace: Workspace, exam_id: str) -> bool:
    """Returns whether an exam with ``exam_id`` exists."""
    return workspace.exam_manifest_path(exam_id).is_file()


def load_exam(workspace: Workspace, exam_id: str, *, verify: bool = True) -> Exam:
    """Loads an exam, verifying that its files match the manifest.

    Raises:
        ResurgoConfigError: If the exam does not exist.
        ExamIntegrityError: If a task file was changed, added or removed.
    """
    manifest_path = workspace.exam_manifest_path(exam_id)
    if not manifest_path.is_file():
        raise ResurgoConfigError(f"Exam {exam_id!r} not found in {workspace.root}.")
    manifest = ExamManifest.model_validate_json(manifest_path.read_text("utf-8"))
    if verify:
        exam_dir = workspace.exam_dir(exam_id)
        actual = {
            path.name: file_sha256(path)
            for path in sorted(exam_dir.glob("tasks_*.jsonl"))
        }
        if actual != manifest.file_hashes:
            changed = sorted(
                name
                for name in set(actual) | set(manifest.file_hashes)
                if actual.get(name) != manifest.file_hashes.get(name)
            )
            raise ExamIntegrityError(
                f"Exam {exam_id!r} has been modified since it was built: {changed}. "
                "Exams are immutable; build a new exam instead."
            )
        if combined_hash(actual) != manifest.content_hash:
            raise ExamIntegrityError(
                f"Exam {exam_id!r} content hash does not match its manifest."
            )
    return Exam(workspace, manifest)


def list_exams(workspace: Workspace) -> list[ExamManifest]:
    """Returns the manifests of every exam in the workspace, oldest first."""
    root = workspace.exams_root
    if not root.is_dir():
        return []
    manifests = []
    for path in root.glob("*/manifest.json"):
        manifests.append(ExamManifest.model_validate_json(path.read_text("utf-8")))
    return sorted(manifests, key=lambda m: (m.created_at, m.exam_id))
