import os
import stat
from unittest.mock import patch

import pytest

from resurgo.backtest.exams import build_exam, load_exam
from resurgo.backtest.exams.exam_store import ExamIntegrityError, list_exams
from resurgo.backtest.records.importer import import_records
from resurgo.core.configs import WorkSpecConfig
from resurgo.core.configs.params.work_spec_params import DecisionParams, OutcomeParams
from resurgo.core.types.exam import ExamSplit, ReferenceQuality
from resurgo.exceptions import ResurgoConfigError
from tests.unit.backtest.conftest import (
    EXAMPLE_WORK_SPEC,
    REPO_ROOT,
    make_row,
    make_work_spec,
)


def _import(workspace, rows, config=None):
    config = config or make_work_spec()
    import_records(config, workspace, rows=rows)
    return config


def _rows(n=40, **overrides):
    return [
        make_row(i, text=f"Claim text {i} about item {chr(65 + i % 26)}", **overrides)
        for i in range(n)
    ]


def test_builds_an_exam_from_stored_records(workspace):
    config = _import(workspace, _rows())
    result = build_exam(config, workspace, exam_id="e1")
    manifest = result.manifest
    assert sum(manifest.task_counts.values()) == 40
    assert manifest.task_counts["train"] == 24
    assert manifest.decision_type == "choice"
    assert manifest.work_spec_hash == config.content_hash()
    assert manifest.record_time_range is not None
    exam = load_exam(workspace, "e1")
    open_tasks = exam.tasks(ExamSplit.OPEN)
    assert open_tasks and all(t.split == ExamSplit.OPEN for t in open_tasks)
    assert {t.reference_quality for t in open_tasks} == {ReferenceQuality.VALIDATED}
    assert exam.record_ids("train").isdisjoint(exam.record_ids("sealed"))


def test_exam_content_is_reproducible(workspace):
    config = _import(workspace, _rows())
    first = build_exam(config, workspace, exam_id="e1").manifest
    second = build_exam(config, workspace, exam_id="e2").manifest
    assert first.content_hash == second.content_hash
    assert first.file_hashes == second.file_hashes
    assert second.parent_exam_id == "e1"


def test_example_exam_is_reproducible(workspace, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    config = WorkSpecConfig.from_yaml(EXAMPLE_WORK_SPEC)
    import_records(config, workspace)
    first = build_exam(config, workspace, exam_id="a").manifest
    second = build_exam(config, workspace, exam_id="b").manifest
    assert first.content_hash == second.content_hash
    assert first.task_counts == {"train": 21, "calibration": 4, "open": 5, "sealed": 5}
    assert first.reference_quality_counts["sealed"]["corrected"] == 1
    assert first.instructions_hash is not None


def test_exams_cannot_be_rebuilt(workspace):
    config = _import(workspace, _rows())
    build_exam(config, workspace, exam_id="e1")
    with pytest.raises(ResurgoConfigError, match="already exists"):
        build_exam(config, workspace, exam_id="e1")


def test_explicit_parent_must_exist(workspace):
    config = _import(workspace, _rows())
    with pytest.raises(ResurgoConfigError, match="not found"):
        build_exam(config, workspace, exam_id="e1", parent_exam_id="missing")


def test_requires_records(workspace):
    with pytest.raises(ResurgoConfigError, match="No records"):
        build_exam(make_work_spec(), workspace, exam_id="e1")


def test_unusable_records_are_counted(workspace):
    rows = _rows()
    rows[0]["decision"] = "maybe"
    rows[1].update(appeal="overturned", corrected=None)
    config = _import(workspace, rows)
    manifest = build_exam(config, workspace, exam_id="e1").manifest
    assert manifest.excluded_counts == {"decision_not_in_choices": 1}
    assert manifest.reference_quality_counts["train"]["overturned"] == 1


def test_scored_duplicates_of_training_inputs_are_dropped(workspace):
    rows = _rows()
    rows[39].update(text=rows[0]["text"], amount=rows[0]["amount"])
    config = _import(workspace, rows)
    manifest = build_exam(config, workspace, exam_id="e1").manifest
    assert manifest.excluded_counts == {"duplicate_of_train_input": 1}
    assert manifest.task_counts["sealed"] == 5


def test_duplicate_policy_fail(workspace):
    rows = _rows()
    rows[39].update(text=rows[0]["text"], amount=rows[0]["amount"])
    config = _import(workspace, rows)
    config.exam.duplicate_inputs = "fail"
    with pytest.raises(ResurgoConfigError, match="same inputs as a training task"):
        build_exam(config, workspace, exam_id="e1")
    assert not workspace.exam_dir("e1").exists()


def test_near_duplicates_are_warned(workspace):
    rows = _rows()
    rows[39].update(text=rows[0]["text"] + " 2", amount="1")
    config = _import(workspace, rows)
    warnings = build_exam(config, workspace, exam_id="e1").warnings
    assert any("near duplicates" in w for w in warnings)


def _text_spec():
    return make_work_spec(
        decision=DecisionParams(type="text"),
        outcome=OutcomeParams(),
    )


def test_prompt_leak_fails_by_default(workspace):
    rows = _rows(10, decision="Refund the full amount today")
    rows[3]["text"] = "Agent replied: refund the full   amount today."
    config = _import(workspace, rows, _text_spec())
    with pytest.raises(ResurgoConfigError, match="contain their own decision"):
        build_exam(config, workspace, exam_id="e1")
    assert not workspace.exam_dir("e1").exists()
    assert not workspace.exams_root.exists() or not any(workspace.exams_root.iterdir())


@pytest.mark.parametrize(
    ("policy", "tasks", "excluded"), [("drop", 9, 1), ("warn", 10, 0)]
)
def test_prompt_leak_policies(workspace, policy, tasks, excluded):
    rows = _rows(10, decision="Refund the full amount today")
    rows[3]["text"] = "Agent replied: refund the full amount today."
    config = _import(workspace, rows, _text_spec())
    config.exam.prompt_leak = policy
    result = build_exam(config, workspace, exam_id="e1")
    assert sum(result.manifest.task_counts.values()) == tasks
    assert (
        result.manifest.excluded_counts.get("prompt_contains_decision_or_outcome", 0)
        == excluded
    )
    assert any("contain their own decision" in w for w in result.warnings)


def test_choice_labels_in_inputs_are_not_leaks(workspace):
    rows = _rows()
    rows[5]["text"] = "Customer asked us to escalate and approve quickly."
    config = _import(workspace, rows)
    build_exam(config, workspace, exam_id="e1")


def test_files_are_read_only_and_tampering_is_detected(workspace):
    config = _import(workspace, _rows())
    build_exam(config, workspace, exam_id="e1")
    path = workspace.exam_tasks_path("e1", "open")
    assert not os.stat(path).st_mode & stat.S_IWUSR
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    with path.open("a") as handle:
        handle.write("\n")
    with pytest.raises(ExamIntegrityError, match="modified"):
        load_exam(workspace, "e1")
    assert load_exam(workspace, "e1", verify=False).exam_id == "e1"


def test_failed_write_leaves_nothing_behind(workspace):
    config = _import(workspace, _rows())
    with patch(
        "resurgo.backtest.exams.builder._make_read_only", side_effect=OSError("disk")
    ):
        with pytest.raises(OSError, match="disk"):
            build_exam(config, workspace, exam_id="e1")
    assert list(workspace.exams_root.iterdir()) == []
    assert list_exams(workspace) == []


def test_small_strata_are_warned(workspace):
    config = _import(workspace, _rows())
    warnings = build_exam(config, workspace, exam_id="e1").warnings
    assert any("The sealed split has 6 tasks" in w for w in warnings)
    assert any("region=" in w for w in warnings)


def test_sealed_use_is_logged(workspace):
    config = _import(workspace, _rows())
    exam = build_exam(config, workspace, exam_id="e1").exam
    assert exam.sealed_uses() == []
    assert exam.record_sealed_use("run-1") == 1
    assert exam.record_sealed_use("run-2", note="final") == 2
    assert [u["run_id"] for u in load_exam(workspace, "e1").sealed_uses()] == [
        "run-1",
        "run-2",
    ]


def test_list_exams_is_ordered(workspace):
    config = _import(workspace, _rows())
    build_exam(config, workspace, exam_id="b")
    build_exam(config, workspace, exam_id="a")
    assert [m.exam_id for m in list_exams(workspace)] == ["b", "a"]
