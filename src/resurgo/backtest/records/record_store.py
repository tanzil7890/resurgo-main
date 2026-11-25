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

"""Append-only storage of work records as JSON Lines files.

Records of one work spec live in ``records/<work_spec_id>/part-NNNN.jsonl``.
Appends are idempotent by ``record_id``: a record that is already stored is
never written again, and one whose content differs from the stored copy is
reported rather than overwritten, because stored records are immutable. Writers
take an exclusive lock, so two imports cannot interleave lines.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from resurgo.core.types.work_record import WorkRecord
from resurgo.utils.logging import logger
from resurgo.utils.workspace import Workspace

try:  # POSIX only; on other platforms appends are not locked.
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None  # type: ignore[assignment]

# Size at which a new part file is started.
DEFAULT_MAX_PART_BYTES = 64 * 1024 * 1024


class RecordStoreError(RuntimeError):
    """Raised when a stored record file is corrupt."""


@dataclass
class AppendResult:
    """What an append did."""

    written: int = 0
    """Records written."""

    already_present: int = 0
    """Records skipped because an identical copy was stored."""

    changed: list[str] = field(default_factory=list)
    """Ids of records skipped because a different version was stored."""


@contextlib.contextmanager
def _exclusive_lock(lock_path: Path) -> Iterator[None]:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


class RecordStore:
    """Reads and appends the records of one work spec."""

    def __init__(
        self,
        workspace: Workspace,
        work_spec_id: str,
        *,
        max_part_bytes: int = DEFAULT_MAX_PART_BYTES,
    ) -> None:
        """Opens the store of ``work_spec_id`` in ``workspace``."""
        self.work_spec_id = work_spec_id
        self.directory = workspace.records_dir(work_spec_id)
        self._max_part_bytes = max_part_bytes

    @property
    def _lock_path(self) -> Path:
        return self.directory / ".lock"

    def part_files(self) -> list[Path]:
        """Returns the part files in write order."""
        if not self.directory.is_dir():
            return []
        return sorted(self.directory.glob("part-*.jsonl"))

    def iter_records(self) -> Iterator[WorkRecord]:
        """Yields every stored record in write order.

        A final line without a newline that does not parse is treated as an
        interrupted write and skipped with a warning.

        Raises:
            RecordStoreError: If any other line does not parse.
        """
        for part in self.part_files():
            with part.open(encoding="utf-8") as handle:
                lines = handle.readlines()
            for index, line in enumerate(lines):
                if not line.strip():
                    continue
                try:
                    yield WorkRecord.from_json(line)
                except ValueError as e:
                    is_last = index == len(lines) - 1
                    if is_last and not line.endswith("\n"):
                        logger.warning(
                            f"Skipping an incomplete last line in {part}; the "
                            "previous write was probably interrupted."
                        )
                        continue
                    raise RecordStoreError(
                        f"{part}:{index + 1} is not a valid work record: {e}"
                    ) from e

    def stored_hashes(self) -> dict[str, str]:
        """Returns record id -> content hash of every stored record."""
        return {r.record_id: r.content_hash() for r in self.iter_records()}

    def count(self) -> int:
        """Returns the number of stored records."""
        return sum(1 for _ in self.iter_records())

    def append(self, records: Iterable[WorkRecord]) -> AppendResult:
        """Appends records whose ids are not stored yet.

        Raises:
            ValueError: If a record belongs to another work spec.
        """
        result = AppendResult()
        with _exclusive_lock(self._lock_path):
            stored = self.stored_hashes()
            lines: list[str] = []
            for record in records:
                if record.work_spec_id != self.work_spec_id:
                    raise ValueError(
                        f"Record {record.record_id} belongs to work spec "
                        f"{record.work_spec_id!r}, not {self.work_spec_id!r}."
                    )
                digest = record.content_hash()
                existing = stored.get(record.record_id)
                if existing == digest:
                    result.already_present += 1
                    continue
                if existing is not None:
                    result.changed.append(record.record_id)
                    continue
                stored[record.record_id] = digest
                lines.append(record.to_json() + "\n")
            if lines:
                self._write_lines(lines)
            result.written = len(lines)
        return result

    def _write_lines(self, lines: list[str]) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        parts = self.part_files()
        current = parts[-1] if parts else self.directory / "part-0001.jsonl"
        batch: list[str] = []
        size = current.stat().st_size if current.exists() else 0
        for line in lines:
            encoded = len(line.encode("utf-8"))
            if batch and size + encoded > self._max_part_bytes:
                self._flush(current, batch)
                current = self._next_part(current)
                batch, size = [], 0
            elif not batch and size > 0 and size + encoded > self._max_part_bytes:
                current = self._next_part(current)
                size = 0
            batch.append(line)
            size += encoded
        if batch:
            self._flush(current, batch)

    @staticmethod
    def _next_part(current: Path) -> Path:
        number = int(current.stem.split("-")[1]) + 1
        return current.with_name(f"part-{number:04d}.jsonl")

    @staticmethod
    def _flush(path: Path, lines: list[str]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write("".join(lines))
            handle.flush()
            os.fsync(handle.fileno())
