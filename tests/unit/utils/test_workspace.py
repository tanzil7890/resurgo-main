import json
import logging
import subprocess
from pathlib import Path

import pytest

from resurgo.core.configs.params.workspace_params import WorkspaceParams
from resurgo.utils.workspace import (
    Workspace,
    WorkspaceError,
    is_valid_identifier,
    validate_identifier,
)


def _git_repo(path: Path, ignore: str = "") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    if ignore:
        (path / ".gitignore").write_text(ignore)
    return path


@pytest.mark.parametrize("value", ["proj", "a.b-c_1", "A1", "x" * 128])
def test_valid_identifiers(value):
    assert is_valid_identifier(value)


@pytest.mark.parametrize(
    "value", ["", "../x", "a/b", "-start", ".hidden", "a..b", "with space", "x" * 129]
)
def test_invalid_identifiers(value):
    assert not is_valid_identifier(value)
    with pytest.raises(WorkspaceError):
        validate_identifier(value, "thing")


def test_layout_and_project_file(tmp_path: Path):
    workspace = Workspace(tmp_path / "ws", "proj")
    root = (tmp_path / "ws" / "proj").absolute()
    assert workspace.root == root
    assert json.loads(workspace.project_file.read_text())["project"] == "proj"
    assert workspace.records_dir("spec") == root / "records" / "spec"
    assert workspace.record_profile_path("spec").name == "profile.json"
    assert workspace.import_log_path("spec").name == "imports.jsonl"
    assert workspace.exam_dir("e1") == root / "exams" / "e1"
    assert workspace.exam_tasks_path("e1", "open").name == "tasks_open.jsonl"
    assert workspace.exam_sealed_log_path("e1").parent == root / "exams/e1/usage"
    assert workspace.run_dir("r1") == root / "runs" / "r1"
    assert workspace.review_dir("b1").parent.name == "review"
    assert workspace.dataset_dir("d1").parent.name == "datasets"
    assert workspace.environment_dir("v1").parent.name == "environments"


def test_project_file_is_not_rewritten(tmp_path: Path):
    workspace = Workspace(tmp_path, "proj")
    workspace.project_file.write_text('{"project": "proj", "custom": true}')
    Workspace(tmp_path, "proj")
    assert json.loads(workspace.project_file.read_text())["custom"] is True


def test_paths_reject_unsafe_ids(tmp_path: Path):
    workspace = Workspace(tmp_path, "proj")
    with pytest.raises(WorkspaceError):
        workspace.exam_dir("../../etc")
    with pytest.raises(WorkspaceError):
        Workspace(tmp_path, "../proj")


def test_refuses_unignored_location_in_git_repo(tmp_path: Path):
    repo = _git_repo(tmp_path / "repo")
    with pytest.raises(WorkspaceError, match="not ignored by git"):
        Workspace(repo / "data", "proj")
    assert not (repo / "data").exists()


def test_allows_ignored_location_in_git_repo(tmp_path: Path):
    repo = _git_repo(tmp_path / "repo", ignore="output/\n")
    workspace = Workspace(repo / "output" / "workspace", "proj")
    assert workspace.project_file.exists()


def test_override_allows_unignored_location_with_warning(tmp_path: Path, caplog):
    repo = _git_repo(tmp_path / "repo")
    with caplog.at_level(logging.WARNING):
        Workspace(repo / "data", "proj", allow_unignored_git_path=True)
    assert "not ignored by git" in caplog.text


def test_create_false_does_not_touch_disk(tmp_path: Path):
    workspace = Workspace(tmp_path / "ws", "proj", create=False)
    assert not workspace.root.exists()


def test_from_params_uses_default_project(tmp_path: Path):
    params = WorkspaceParams(workspace_dir=str(tmp_path))
    assert Workspace.from_params(params, default_project="spec").project == "spec"
    params.project = "named"
    assert Workspace.from_params(params, default_project="spec").project == "named"
