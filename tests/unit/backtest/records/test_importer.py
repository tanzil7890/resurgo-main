from datetime import datetime, timezone

import pytest

from resurgo.backtest.records.importer import (
    import_records,
    read_import_reports,
)
from resurgo.backtest.records.record_store import RecordStore
from resurgo.core.configs.params.work_spec_params import DecisionParams, OutcomeParams
from resurgo.exceptions import ResurgoConfigError
from tests.unit.backtest.conftest import PSEUDONYM_KEY, make_row, make_work_spec


def _stored(workspace):
    return {r.record_id: r for r in RecordStore(workspace, "claims").iter_records()}


def test_imports_rows_into_records(workspace):
    rows = [
        make_row(
            1,
            appeal="overturned",
            corrected="deny",
            appeal_at="2025-02-20",
            region=None,
        )
    ]
    report = import_records(make_work_spec(), workspace, rows=rows)
    assert (report.rows_read, report.records_written, report.rows_rejected) == (1, 1, 0)
    record = _stored(workspace)["R0001"]
    assert record.occurred_at == datetime(2025, 1, 2, 10, tzinfo=timezone.utc)
    assert record.inputs == {"text": "Claim number 1", "amount": "101"}
    assert record.decision == "deny"
    assert record.outcome == {"appeal": "overturned", "corrected": "deny"}
    assert record.outcome_at == datetime(2025, 2, 20, tzinfo=timezone.utc)
    assert record.strata == {"region": "(missing)"}
    assert record.worker_id is not None and record.case_id is not None
    assert record.worker_id.startswith("w_") and "worker" not in record.worker_id
    assert record.case_id.startswith("c_")


def test_reimport_adds_nothing(workspace):
    rows = [make_row(i) for i in range(5)]
    import_records(make_work_spec(), workspace, rows=rows)
    report = import_records(make_work_spec(), workspace, rows=rows)
    assert (report.records_written, report.records_already_present) == (0, 5)
    assert len(read_import_reports(workspace, "claims")) == 2


def test_changed_source_rows_are_reported(workspace):
    import_records(make_work_spec(), workspace, rows=[make_row(1)])
    report = import_records(
        make_work_spec(), workspace, rows=[make_row(1, decision="approve")]
    )
    assert report.records_changed_not_updated == 1
    assert report.changed_record_ids_sample == ["R0001"]
    assert _stored(workspace)["R0001"].decision == "deny"


def test_every_rejection_is_counted(workspace):
    rows = [
        make_row(1),
        make_row(1),
        make_row(2, id=" "),
        make_row(3, at=None),
        make_row(4, at="someday"),
        make_row(5, decision=None),
        make_row(6),
    ]
    report = import_records(make_work_spec(), workspace, rows=rows)
    assert report.rows_read == 7 and report.records_written == 2
    assert report.rejected == {
        "duplicate_id_in_source": 1,
        "missing_id": 1,
        "missing_decision_time": 1,
        "unparsable_decision_time": 1,
        "missing_decision": 1,
    }


def test_late_inputs_are_dropped_and_listed(workspace):
    config = make_work_spec(available_at={"text": "text_at"})
    rows = [
        make_row(1, text="known in time", text_at="2025-01-02T09:00:00"),
        make_row(2, text="appeal upheld later", text_at="2025-02-01T00:00:00"),
    ]
    report = import_records(config, workspace, rows=rows)
    assert report.dropped_inputs == {"text:known_after_decision": 1}
    stored = _stored(workspace)
    assert stored["R0001"].inputs["text"] == "known in time"
    assert stored["R0002"].inputs["text"] is None
    assert stored["R0002"].metadata == {"dropped_inputs": ["text"]}


def test_secrets_never_reach_the_workspace(workspace):
    rows = [make_row(1, text="Write to jane.doe@example.com", worker="A. Rivera")]
    report = import_records(make_work_spec(), workspace, rows=rows)
    assert report.redactions == {"email": 1}
    contents = "".join(p.read_text() for p in workspace.root.rglob("*") if p.is_file())
    for secret in ("jane.doe@example.com", "A. Rivera", PSEUDONYM_KEY):
        assert secret not in contents


def test_pseudonyms_depend_on_the_key(workspace, monkeypatch, tmp_path):
    from resurgo.utils.workspace import Workspace

    import_records(make_work_spec(), workspace, rows=[make_row(1)])
    monkeypatch.setenv("RESURGO_PSEUDONYM_KEY", "other" * 8)
    other = Workspace(tmp_path / "other", "proj")
    import_records(make_work_spec(), other, rows=[make_row(1)])
    assert _stored(workspace)["R0001"].worker_id != _stored(other)["R0001"].worker_id


def test_key_is_required_when_identities_are_present(workspace, monkeypatch):
    monkeypatch.delenv("RESURGO_PSEUDONYM_KEY")
    with pytest.raises(ResurgoConfigError, match="RESURGO_PSEUDONYM_KEY is not set"):
        import_records(make_work_spec(), workspace, rows=[make_row(1)])


def test_key_is_not_needed_without_identities(workspace, monkeypatch):
    monkeypatch.delenv("RESURGO_PSEUDONYM_KEY")
    fields = {"id": "id", "at": "time", "text": "input", "decision": "decision"}
    config = make_work_spec(
        fields=fields, user_template="{text}", outcome=OutcomeParams()
    )
    assert import_records(config, workspace, rows=[make_row(1)]).records_written == 1


def test_record_ids_can_be_pseudonymized(workspace):
    config = make_work_spec()
    config.privacy.pseudonymize_record_ids = True
    import_records(config, workspace, rows=[make_row(1)])
    (record_id,) = _stored(workspace)
    assert record_id.startswith("r_") and "R0001" not in record_id


def test_json_decisions_are_parsed(workspace):
    config = make_work_spec(decision=DecisionParams(type="json"))
    rows = [
        make_row(1, decision='{"label": "ok", "score": 2}'),
        make_row(2, decision="{"),
    ]
    report = import_records(config, workspace, rows=rows)
    assert report.warnings == {"decision_not_valid_json": 1}
    stored = _stored(workspace)
    assert stored["R0001"].decision == {"label": "ok", "score": 2}
    assert stored["R0002"].decision == "{"


def test_outcome_time_warnings(workspace):
    rows = [
        make_row(1, appeal="upheld", appeal_at="2024-12-01"),
        make_row(2, appeal="upheld", appeal_at="soon"),
    ]
    report = import_records(make_work_spec(), workspace, rows=rows)
    assert report.warnings == {
        "outcome_before_decision": 1,
        "unparsable_outcome_time": 1,
    }


def test_limit(workspace):
    rows = [make_row(i) for i in range(10)]
    assert (
        import_records(make_work_spec(), workspace, rows=rows, limit=3).rows_read == 3
    )


def test_reads_the_configured_file(tmp_path, workspace):
    path = tmp_path / "claims.csv"
    path.write_text(
        "id,at,text,amount,worker,case,region,decision,appeal,corrected,appeal_at\n"
        "007,2025-01-02 10:00,Hail,500,w1,c1,north,approve,none,,\n"
    )
    config = make_work_spec()
    config.records.path = str(path)
    report = import_records(config, workspace)
    assert report.records_written == 1
    assert _stored(workspace)["007"].inputs == {"text": "Hail", "amount": "500"}
