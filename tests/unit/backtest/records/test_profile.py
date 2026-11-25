import json

from resurgo.backtest.records.importer import import_records
from resurgo.backtest.records.profile import build_profile
from resurgo.core.configs import WorkSpecConfig
from tests.unit.backtest.conftest import (
    EXAMPLE_WORK_SPEC,
    REPO_ROOT,
    make_row,
    make_work_spec,
)


def test_example_data_reports_the_planted_problems(workspace, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    config = WorkSpecConfig.from_yaml(EXAMPLE_WORK_SPEC)
    import_records(config, workspace)
    profile = build_profile(config, workspace)
    assert profile.record_count == 35
    assert profile.unobservable_decisions == ["escalate"]
    assert profile.dropped_input_records == {"adjuster_notes": 1}
    assert profile.last_import is not None
    assert profile.last_import.rejected == {"missing_decision_time": 1}
    assert profile.repeat_cases == 3
    flags = "\n".join(profile.flags)
    assert "'escalate'" in flags and "adjuster_notes" in flags
    assert "missing_decision_time" in flags
    saved = json.loads(workspace.record_profile_path(config.work_spec_id).read_text())
    assert saved["record_count"] == 35


def test_profile_statistics(workspace):
    rows = [
        make_row(1, decision="approve", appeal="upheld", case="c1", worker="w1"),
        make_row(2, decision="deny", appeal=None, case="c1", worker="w2"),
        make_row(3, decision="Approve", appeal="none", case="c3", worker="w1"),
        make_row(4, decision="maybe", appeal=None, text="same", amount="1"),
        make_row(5, decision="deny", appeal=None, text="same", amount="1"),
    ]
    config = make_work_spec()
    import_records(config, workspace, rows=rows)
    profile = build_profile(config, workspace)
    assert profile.record_count == 5
    assert profile.decision_counts == {"approve": 2, "deny": 2, "maybe": 1}
    assert profile.decisions_outside_choices == 1
    assert profile.outcome_known_share == 0.4
    assert profile.outcome_known_share_by_decision["approve"] == 1.0
    assert sorted(profile.unobservable_decisions) == ["deny", "maybe"]
    assert (profile.repeat_cases, profile.records_in_repeat_cases) == (1, 2)
    assert profile.worker_summary.workers == 4
    assert profile.duplicate_inputs_with_different_decisions == 1
    assert profile.strata_counts["region"] == {"south": 3, "north": 2}
    assert profile.records_per_month == {"2025-01": 5}
    assert profile.missing_input_rate == {"text": 0.0, "amount": 0.0}


def test_empty_profile(workspace):
    profile = build_profile(make_work_spec(), workspace)
    assert profile.record_count == 0
    assert profile.flags == ["No records are stored. Run the import first."]
