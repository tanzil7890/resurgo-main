from datetime import datetime, timezone

import pytest

from resurgo.core.configs.params.backtest_params import (
    DuplicateInputPolicy,
    ExamBuildParams,
    PromptLeakPolicy,
    SplitParams,
)
from resurgo.exceptions import ResurgoConfigError


def test_defaults_are_valid():
    params = ExamBuildParams()
    params.finalize_and_validate()
    assert params.duplicate_input_policy == DuplicateInputPolicy.DROP
    assert params.prompt_leak_policy == PromptLeakPolicy.FAIL
    assert not params.split.uses_dates


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"train_share": 0.5}, "add up to 1"),
        ({"train_share": -0.1, "sealed_share": 0.45}, "cannot be negative"),
        (
            {"train_share": 0.85, "open_share": 0.0, "sealed_share": 0.05},
            "greater than 0",
        ),
        ({"min_tasks_per_stratum": 0}, ">= 1"),
        ({"train_until": "2025-06-01"}, "or none of them"),
        (
            {
                "train_until": "2025-06-01",
                "calibration_until": "2025-05-01",
                "open_until": "2025-07-01",
            },
            "train_until < calibration_until",
        ),
        (
            {
                "train_until": "June",
                "calibration_until": "2025-05-01",
                "open_until": "2025-07-01",
            },
            "not an ISO 8601",
        ),
    ],
)
def test_split_validation(kwargs, match):
    with pytest.raises(ResurgoConfigError, match=match):
        SplitParams(**kwargs).finalize_and_validate()


def test_calibration_may_be_empty():
    SplitParams(calibration_share=0.0, open_share=0.25).finalize_and_validate()


def test_dates_are_read_as_utc():
    params = SplitParams(
        train_until="2025-06-01",
        calibration_until="2025-07-01T00:00:00+02:00",
        open_until="2025-08-01",
    )
    params.finalize_and_validate()
    first, second, _ = params.cutoff_dates()
    assert first == datetime(2025, 6, 1, tzinfo=timezone.utc)
    assert second == datetime(2025, 6, 30, 22, tzinfo=timezone.utc)


@pytest.mark.parametrize("field", ["duplicate_inputs", "prompt_leak"])
def test_policy_names_are_validated(field):
    params = ExamBuildParams()
    setattr(params, field, "ignore")
    with pytest.raises(ResurgoConfigError, match=f"exam.{field}"):
        params.finalize_and_validate()


def test_policy_names_are_case_insensitive():
    params = ExamBuildParams(duplicate_inputs="FAIL", prompt_leak=" Warn ")
    params.finalize_and_validate()
    assert params.duplicate_input_policy == DuplicateInputPolicy.FAIL
    assert params.prompt_leak_policy == PromptLeakPolicy.WARN
