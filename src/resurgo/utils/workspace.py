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

"""The on-disk layout of a Resurgo workspace.

A workspace holds the data of one project: work records, exams, backtest runs,
reviews, datasets and environments. This module is the only place that builds
those paths, so every feature agrees on where things live. Workspaces hold
sensitive data, so by default one may not be created inside a git work tree
unless git ignores that location.
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from resurgo.exceptions import ResurgoConfigError
from resurgo.utils.logging import logger

if TYPE_CHECKING:
    from resurgo.core.configs.params.workspace_params import WorkspaceParams

WORKSPACE_SCHEMA_VERSION = 1
_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


class WorkspaceError(ResurgoConfigError):
    """Raised when a workspace location or identifier is not allowed."""


def is_valid_identifier(value: str) -> bool:
    """Returns whether ``value`` is safe to use as a single path component.

    Allowed: letters, digits, ``_``, ``.`` and ``-``, starting with a letter or
    digit, at most 128 characters, and never ``..``.
    """
    return bool(_IDENTIFIER_PATTERN.match(value)) and ".." not in value


def validate_identifier(value: str, what: str) -> str:
    """Returns ``value`` if it is a valid identifier, else raises WorkspaceError."""
    if not is_valid_identifier(value):
        raise WorkspaceError(
            f"Invalid {what} {value!r}: use 1-128 letters, digits, '_', '.' or "
            "'-', starting with a letter or digit, and no '..'."
        )
    return value


def _git_root_of(path: Path) -> Path | None:
    """Returns the root of the git work tree containing ``path``, if any."""
    existing = path
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    try:
        output = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=existing if existing.is_dir() else existing.parent,
            capture_output=True,
            text=True,
            check=False,
        )
    except (FileNotFoundError, OSError):
        return None
    if output.returncode != 0 or not output.stdout.strip():
        return None
    return Path(output.stdout.strip()).resolve()


def _is_git_ignored(path: Path, git_root: Path) -> bool:
    """Returns whether git ignores ``path`` inside the work tree at ``git_root``."""
    try:
        relative = path.resolve().relative_to(git_root)
    except ValueError:
        return True
    result = subprocess.run(
        ["git", "check-ignore", "-q", str(relative)],
        cwd=git_root,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


class Workspace:
    """Paths of one project inside a workspace directory."""

    def __init__(
        self,
        workspace_dir: str | Path,
        project: str,
        *,
        allow_unignored_git_path: bool = False,
        create: bool = True,
    ) -> None:
        """Creates the workspace for ``project`` under ``workspace_dir``.

        Args:
            workspace_dir: Directory that holds one folder per project.
            project: Project name; becomes a folder name.
            allow_unignored_git_path: Allow a location inside a git work tree
                that git does not ignore. Off by default so records are not
                committed by accident.
            create: Create the project folder and ``project.yaml`` if missing.

        Raises:
            WorkspaceError: If the project name is invalid, or the location is
                tracked by git and ``allow_unignored_git_path`` is false.
        """
        self.project = validate_identifier(project, "project name")
        self.workspace_dir = Path(workspace_dir).expanduser()
        self.root = (self.workspace_dir / self.project).absolute()
        self._check_git_location(allow_unignored_git_path)
        if create:
            self._create()

    @classmethod
    def from_params(
        cls, params: WorkspaceParams, *, default_project: str, create: bool = True
    ) -> Workspace:
        """Creates a workspace from config, using ``default_project`` if unset."""
        return cls(
            params.workspace_dir,
            params.project or default_project,
            allow_unignored_git_path=params.allow_unignored_git_path,
            create=create,
        )

    def _check_git_location(self, allow_unignored_git_path: bool) -> None:
        git_root = _git_root_of(self.root)
        if git_root is None or _is_git_ignored(self.root, git_root):
            return
        message = (
            f"Workspace {self.root} is inside the git work tree {git_root} and is "
            "not ignored by git, so its records could be committed. Use a path "
            "under the ignored 'output/' directory, add the path to .gitignore, "
            "or set allow_unignored_git_path."
        )
        if not allow_unignored_git_path:
            raise WorkspaceError(message)
        logger.warning(message)

    def _create(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.project_file.exists():
            self.project_file.write_text(
                json.dumps(
                    {
                        "project": self.project,
                        "schema_version": WORKSPACE_SCHEMA_VERSION,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

    @property
    def project_file(self) -> Path:
        """File describing the project. JSON, which is also valid YAML."""
        return self.root / "project.yaml"

    # Work records.
    def records_dir(self, work_spec_id: str) -> Path:
        """Directory holding the work records of one work spec."""
        return self.root / "records" / validate_identifier(work_spec_id, "work spec id")

    def record_profile_path(self, work_spec_id: str) -> Path:
        """Data-quality profile of a work spec's records."""
        return self.records_dir(work_spec_id) / "profile.json"

    def import_log_path(self, work_spec_id: str) -> Path:
        """Append-only log with one import report per line."""
        return self.records_dir(work_spec_id) / "imports.jsonl"

    # Exams.
    @property
    def exams_root(self) -> Path:
        """Directory holding all exams."""
        return self.root / "exams"

    def exam_dir(self, exam_id: str) -> Path:
        """Directory of one exam."""
        return self.exams_root / validate_identifier(exam_id, "exam id")

    def exam_manifest_path(self, exam_id: str) -> Path:
        """Manifest of one exam."""
        return self.exam_dir(exam_id) / "manifest.json"

    def exam_tasks_path(self, exam_id: str, split: str) -> Path:
        """Task file of one split of an exam."""
        return (
            self.exam_dir(exam_id)
            / f"tasks_{validate_identifier(split, 'split')}.jsonl"
        )

    def exam_usage_dir(self, exam_id: str) -> Path:
        """Writable directory recording how an exam has been used."""
        return self.exam_dir(exam_id) / "usage"

    def exam_sealed_log_path(self, exam_id: str) -> Path:
        """Log with one line per scoring of the sealed split."""
        return self.exam_usage_dir(exam_id) / "sealed_runs.jsonl"

    def exam_human_baseline_path(self, exam_id: str) -> Path:
        """Human baseline of an exam."""
        return self.exam_dir(exam_id) / "human_baseline.json"

    # Backtest runs.
    def run_dir(self, run_id: str) -> Path:
        """Directory of one backtest run."""
        return self.root / "runs" / validate_identifier(run_id, "run id")

    # Reviews, datasets, environments.
    def review_dir(self, batch_id: str) -> Path:
        """Directory of one review batch."""
        return self.root / "review" / validate_identifier(batch_id, "review batch id")

    def dataset_dir(self, dataset_id: str) -> Path:
        """Directory of one training dataset."""
        return self.root / "datasets" / validate_identifier(dataset_id, "dataset id")

    def environment_dir(self, environment_id: str) -> Path:
        """Directory of one generated tool environment."""
        return (
            self.root
            / "environments"
            / validate_identifier(environment_id, "environment id")
        )
