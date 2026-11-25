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

"""Reads source rows from record files without changing their values.

CSV and TSV files are read with every column as text, so identifiers keep their
leading zeros and words such as ``None`` or ``NA`` stay words; only an empty cell
counts as missing. JSON Lines and JSON files are parsed with the standard
library, which keeps JSON types exactly. Parquet, Excel and Hugging Face datasets
are read through :class:`~resurgo.core.synthesis.dataset_ingestion.DatasetReader`.
Every value is converted to a plain JSON-compatible Python value.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from resurgo.core.configs.params.work_spec_params import RecordSourceParams
from resurgo.exceptions import ResurgoConfigError


def normalize_value(value: Any) -> Any:
    """Converts a value read from a file into a JSON-compatible Python value.

    Missing values (``None``, NaN, ``NaT``, empty strings) become ``None``.
    NumPy and pandas scalars become Python scalars, timestamps become ISO 8601
    strings, and containers are converted recursively.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value if value.strip() else None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if isinstance(value, Decimal):
        return normalize_value(float(value))
    if type(value).__name__ == "NaTType":
        # pandas' missing timestamp subclasses datetime; check it first.
        return None
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", "backslashreplace")
    if isinstance(value, dict):
        return {str(k): normalize_value(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [normalize_value(v) for v in value]
    # pandas Timestamp / NaT and NumPy scalars and arrays.
    try:
        import pandas as pd

        if value is pd.NaT:
            return None
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
    except ImportError:  # pragma: no cover
        pass
    to_python = getattr(value, "item", None)
    if callable(to_python):
        try:
            return normalize_value(to_python())
        except (ValueError, TypeError):
            pass
    to_list = getattr(value, "tolist", None)
    if callable(to_list):
        return normalize_value(to_list())
    return str(value)


def _expand_paths(path: str) -> list[Path]:
    if any(char in path for char in "*?["):
        candidate = Path(path)
        matches = sorted(
            p for p in candidate.parent.glob(candidate.name) if p.is_file()
        )
        if not matches:
            raise ResurgoConfigError(f"No record files match {path!r}.")
        return matches
    file_path = Path(path)
    if not file_path.is_file():
        raise ResurgoConfigError(f"Record file not found: {path}")
    return [file_path]


def _read_delimited(path: Path, sep: str) -> Iterator[dict[str, Any]]:
    import pandas as pd

    frame = pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False)
    for row in frame.to_dict(orient="records"):
        yield {str(k): normalize_value(v) for k, v in row.items()}


def _read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                raise ResurgoConfigError(
                    f"{path}:{line_number} is not valid JSON: {e}"
                ) from e
            if not isinstance(row, dict):
                raise ResurgoConfigError(
                    f"{path}:{line_number} must be a JSON object, got "
                    f"{type(row).__name__}."
                )
            yield {str(k): normalize_value(v) for k, v in row.items()}


def _read_json(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ResurgoConfigError(f"{path} must contain a JSON array of objects.")
    for index, row in enumerate(data):
        if not isinstance(row, dict):
            raise ResurgoConfigError(f"{path}[{index}] must be a JSON object.")
        yield {str(k): normalize_value(v) for k, v in row.items()}


def _read_with_dataset_reader(
    path: str, hf_split: str | None
) -> Iterator[dict[str, Any]]:
    from resurgo.core.configs.params.synthesis_params import DatasetSource
    from resurgo.core.synthesis.dataset_ingestion import DatasetReader

    for row in DatasetReader().read(DatasetSource(path=path, hf_split=hf_split)):
        yield {str(k): normalize_value(v) for k, v in row.items()}


def read_source_rows(params: RecordSourceParams) -> Iterator[dict[str, Any]]:
    """Yields the rows of the record source as plain dictionaries.

    Files matched by a glob are read in sorted order, so the row order is the
    same on every run.

    Raises:
        ResurgoConfigError: If the source does not exist or cannot be parsed.
    """
    source_format = params.resolved_format()
    if source_format == "hf":
        yield from _read_with_dataset_reader(params.path, params.hf_split)
        return
    for path in _expand_paths(params.path):
        if source_format == "csv":
            yield from _read_delimited(path, ",")
        elif source_format == "tsv":
            yield from _read_delimited(path, "\t")
        elif source_format == "jsonl":
            yield from _read_jsonl(path)
        elif source_format == "json":
            yield from _read_json(path)
        elif source_format in ("parquet", "xlsx"):
            yield from _read_with_dataset_reader(str(path), None)
        else:
            raise ResurgoConfigError(f"Unsupported record format {source_format!r}.")
