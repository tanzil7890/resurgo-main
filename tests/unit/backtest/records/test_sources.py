import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from resurgo.backtest.records.sources import normalize_value, read_source_rows
from resurgo.core.configs.params.work_spec_params import RecordSourceParams
from resurgo.exceptions import ResurgoConfigError


def _rows(path: str, **kwargs) -> list[dict]:
    return list(read_source_rows(RecordSourceParams(path=path, **kwargs)))


def test_csv_keeps_text_exactly(tmp_path: Path):
    path = tmp_path / "r.csv"
    path.write_text("id,status,amount,note\n00042,None,007,\n00043,NA,1.50, x \n")
    rows = _rows(str(path))
    assert rows[0] == {"id": "00042", "status": "None", "amount": "007", "note": None}
    assert rows[1] == {"id": "00043", "status": "NA", "amount": "1.50", "note": " x "}


def test_tsv(tmp_path: Path):
    path = tmp_path / "r.tsv"
    path.write_text("id\ttext\n1\ta, b\n")
    assert _rows(str(path)) == [{"id": "1", "text": "a, b"}]


def test_jsonl_keeps_json_types(tmp_path: Path):
    path = tmp_path / "r.jsonl"
    path.write_text('{"id": "007", "n": 3, "f": 1.5, "b": true, "d": {"k": [1]}}\n\n')
    assert _rows(str(path)) == [
        {"id": "007", "n": 3, "f": 1.5, "b": True, "d": {"k": [1]}}
    ]


def test_jsonl_reports_bad_lines(tmp_path: Path):
    path = tmp_path / "r.jsonl"
    path.write_text('{"id": 1}\nnot json\n')
    with pytest.raises(ResurgoConfigError, match=":2 is not valid JSON"):
        _rows(str(path))
    path.write_text("[1, 2]\n")
    with pytest.raises(ResurgoConfigError, match="must be a JSON object"):
        _rows(str(path))


def test_json_array(tmp_path: Path):
    path = tmp_path / "r.json"
    path.write_text(json.dumps([{"id": 1}, {"id": 2}]))
    assert _rows(str(path)) == [{"id": 1}, {"id": 2}]
    path.write_text(json.dumps({"id": 1}))
    with pytest.raises(ResurgoConfigError, match="JSON array"):
        _rows(str(path))


def test_glob_reads_files_in_sorted_order(tmp_path: Path):
    (tmp_path / "b.jsonl").write_text('{"id": "b"}\n')
    (tmp_path / "a.jsonl").write_text('{"id": "a"}\n')
    assert [r["id"] for r in _rows(str(tmp_path / "*.jsonl"))] == ["a", "b"]
    with pytest.raises(ResurgoConfigError, match="No record files match"):
        _rows(str(tmp_path / "*.csv"))


def test_missing_file(tmp_path: Path):
    with pytest.raises(ResurgoConfigError, match="not found"):
        _rows(str(tmp_path / "missing.csv"))


def test_parquet_goes_through_dataset_reader(tmp_path: Path):
    path = tmp_path / "r.parquet"
    pd.DataFrame({"id": ["1", "2"], "n": [1, None]}).to_parquet(path)
    assert _rows(str(path)) == [{"id": "1", "n": 1.0}, {"id": "2", "n": None}]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (float("nan"), None),
        (np.int64(3), 3),
        (np.float32(1.5), 1.5),
        (np.bool_(True), True),
        (pd.Timestamp("2025-01-01T10:00"), "2025-01-01T10:00:00"),
        (pd.NaT, None),
        (datetime(2025, 1, 1), "2025-01-01T00:00:00"),
        (np.array([1, 2]), [1, 2]),
        ({"a": np.int64(1)}, {"a": 1}),
        (b"bytes", "bytes"),
        ("  ", None),
    ],
)
def test_normalize_value(value, expected):
    assert normalize_value(value) == expected
