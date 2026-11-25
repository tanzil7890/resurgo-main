"""R16: nothing from after the decision, and no identity, reaches a prompt."""

from resurgo.backtest.exams import build_exam
from resurgo.backtest.records.importer import import_records
from resurgo.core.configs.params.work_spec_params import DecisionParams, OutcomeParams
from resurgo.core.types.exam import ExamSplit
from tests.unit.backtest.conftest import make_row, make_work_spec

SENTINEL = "SENTINEL"


def test_no_non_input_field_reaches_any_prompt(workspace):
    fields = {
        "id": "id",
        "at": "time",
        "text": "input",
        "amount": "input",
        "late_note": "input",
        "late_note_at": "ignore",
        "worker": "worker",
        "case": "case",
        "region": "stratum",
        "decision": "decision",
        "appeal": "outcome",
        "corrected": "outcome",
        "appeal_at": "outcome_time",
        "internal": "ignore",
    }
    config = make_work_spec(
        fields=fields,
        available_at={"late_note": "late_note_at"},
        decision=DecisionParams(type="text"),
        outcome=OutcomeParams(overturns_when={"appeal": ["never"]}),
        user_template="{text} | {amount} | {late_note}",
    )
    rows = [
        make_row(
            i,
            id=f"{SENTINEL}-ID-{i}",
            text=f"Ordinary claim {i}",
            late_note=f"{SENTINEL}-LATE-NOTE-{i}",
            late_note_at="2026-01-01T00:00:00",
            worker=f"{SENTINEL}-WORKER-{i}",
            case=f"{SENTINEL}-CASE-{i}",
            region=f"{SENTINEL}-STRATUM-{i}",
            decision=f"{SENTINEL}-DECISION-{i}",
            appeal=f"{SENTINEL}-OUTCOME-{i}",
            corrected=f"{SENTINEL}-CORRECTED-{i}",
            appeal_at="2025-12-01",
            internal=f"{SENTINEL}-IGNORED-{i}",
        )
        for i in range(40)
    ]
    import_records(config, workspace, rows=rows)
    exam = build_exam(config, workspace, exam_id="sentinel").exam
    prompts = [
        str(message.content)
        for split in ExamSplit
        for task in exam.tasks(split)
        for message in task.prompt.messages
    ]
    assert len(prompts) == 40
    assert not [p for p in prompts if SENTINEL in p]
