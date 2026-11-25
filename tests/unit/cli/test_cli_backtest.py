from pathlib import Path

import pytest
from typer.testing import CliRunner

from resurgo.cli.backtest import backtest_app
from resurgo.cli.main import get_app

REPO_ROOT = Path(__file__).resolve().parents[3]
EXAMPLE = "configs/examples/backtest_claims/work_spec.yaml"

runner = CliRunner()


@pytest.fixture
def example_env(monkeypatch, tmp_path):
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setenv("RESURGO_PSEUDONYM_KEY", "cli" * 8)
    return ["--workspace.workspace_dir", str(tmp_path / "ws")]


def test_backtest_is_hidden_without_the_experimental_flag(monkeypatch):
    monkeypatch.delenv("RESURGO_ENABLE_EXPERIMENTAL_FEATURES", raising=False)
    result = runner.invoke(get_app(), ["--help"])
    assert "backtest" not in result.output


def test_backtest_is_registered_with_the_experimental_flag(monkeypatch):
    monkeypatch.setenv("RESURGO_ENABLE_EXPERIMENTAL_FEATURES", "1")
    result = runner.invoke(get_app(), ["backtest", "records", "--help"])
    assert result.exit_code == 0, result.output
    assert "import" in result.output and "profile" in result.output


def test_records_import_and_profile(example_env, tmp_path):
    imported = runner.invoke(
        backtest_app, ["records", "import", "-c", EXAMPLE, *example_env]
    )
    assert imported.exit_code == 0, imported.output
    assert "missing_decision_time" in imported.output
    records = tmp_path / "ws/claims_triage_example/records/claims_triage_example"
    assert (records / "part-0001.jsonl").is_file()

    again = runner.invoke(
        backtest_app, ["records", "import", "-c", EXAMPLE, *example_env]
    )
    assert again.exit_code == 0, again.output

    profiled = runner.invoke(
        backtest_app, ["records", "profile", "-c", EXAMPLE, *example_env]
    )
    assert profiled.exit_code == 0, profiled.output
    assert "35" in profiled.output and "escalate" in profiled.output
    assert (records / "profile.json").is_file()


def test_records_import_limit(example_env):
    result = runner.invoke(
        backtest_app,
        ["records", "import", "-c", EXAMPLE, "--limit", "5", *example_env],
    )
    assert result.exit_code == 0, result.output


def test_invalid_override_fails(example_env):
    result = runner.invoke(
        backtest_app,
        ["records", "import", "-c", EXAMPLE, "--decision.type", "vote", *example_env],
    )
    assert result.exit_code != 0


def test_exam_build_and_show(example_env):
    assert (
        runner.invoke(
            backtest_app, ["records", "import", "-c", EXAMPLE, *example_env]
        ).exit_code
        == 0
    )
    built = runner.invoke(
        backtest_app,
        ["exam", "build", "-c", EXAMPLE, "--exam-id", "cli-exam", *example_env],
    )
    assert built.exit_code == 0, built.output
    assert "Content hash" in built.output

    shown = runner.invoke(
        backtest_app,
        ["exam", "show", "-c", EXAMPLE, "--exam-id", "cli-exam", *example_env],
    )
    assert shown.exit_code == 0, shown.output
    assert (
        "reference:" in shown.output and "Sealed split scored 0 times" in shown.output
    )

    sealed = runner.invoke(
        backtest_app,
        [
            "exam",
            "show",
            "-c",
            EXAMPLE,
            "--exam-id",
            "cli-exam",
            "--split",
            "sealed",
            *example_env,
        ],
    )
    assert sealed.exit_code != 0
    assert "--allow-sealed" in sealed.output

    again = runner.invoke(
        backtest_app,
        ["exam", "build", "-c", EXAMPLE, "--exam-id", "cli-exam", *example_env],
    )
    assert again.exit_code != 0
