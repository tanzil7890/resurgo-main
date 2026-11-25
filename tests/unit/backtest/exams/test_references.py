from datetime import datetime, timezone
from typing import Any

import pytest

from resurgo.backtest.exams.references import ReferenceResolver
from resurgo.core.configs.params.work_spec_params import DecisionParams, OutcomeParams
from resurgo.core.types import WorkRecord
from resurgo.core.types.exam import ReferenceQuality
from tests.unit.backtest.conftest import make_work_spec


def _record(decision: Any = "approve", outcome=None) -> WorkRecord:
    return WorkRecord(
        record_id="R1",
        work_spec_id="claims",
        occurred_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        decision=decision,
        outcome=outcome,
    )


@pytest.mark.parametrize(
    ("outcome", "quality", "reference"),
    [
        ({"appeal": "Upheld "}, ReferenceQuality.VALIDATED, "approve"),
        ({"appeal": "none"}, ReferenceQuality.VALIDATED, "approve"),
        (
            {"appeal": "overturned", "corrected": "DENY"},
            ReferenceQuality.CORRECTED,
            "deny",
        ),
        ({"appeal": "overturned"}, ReferenceQuality.OVERTURNED, None),
        ({"appeal": "pending"}, ReferenceQuality.UNVALIDATED, "approve"),
        (None, ReferenceQuality.UNVALIDATED, "approve"),
    ],
)
def test_outcome_rules(outcome, quality, reference):
    resolved = ReferenceResolver(make_work_spec()).resolve(_record(outcome=outcome))
    assert (resolved.quality, resolved.reference) == (quality, reference)
    assert resolved.human_decision == "approve"


def test_overturn_is_checked_before_confirm():
    outcome = OutcomeParams(
        confirms_when={"appeal": ["overturned"]},
        overturns_when={"appeal": ["overturned"]},
    )
    resolved = ReferenceResolver(make_work_spec(outcome=outcome)).resolve(
        _record(outcome={"appeal": "overturned"})
    )
    assert resolved.quality == ReferenceQuality.OVERTURNED


def test_null_rule_matches_a_missing_outcome():
    outcome = OutcomeParams(confirms_when={"appeal": [None]})
    resolved = ReferenceResolver(make_work_spec(outcome=outcome)).resolve(_record())
    assert resolved.quality == ReferenceQuality.VALIDATED


def test_invalid_corrected_decision_leaves_task_overturned():
    resolved = ReferenceResolver(make_work_spec()).resolve(
        _record(outcome={"appeal": "overturned", "corrected": "refund"})
    )
    assert resolved.quality == ReferenceQuality.OVERTURNED
    assert resolved.note == "corrected_decision_not_in_choices"


def test_choice_decisions_are_canonicalized_or_excluded():
    resolver = ReferenceResolver(make_work_spec())
    assert resolver.resolve(_record(decision=" Approve")).human_decision == "approve"
    assert resolver.resolve(_record(decision="maybe")).excluded == (
        "decision_not_in_choices"
    )


def test_json_decisions_are_checked_against_the_schema():
    schema = {
        "type": "object",
        "properties": {"label": {"type": "string"}},
        "required": ["label"],
    }
    config = make_work_spec(decision=DecisionParams(type="json", json_schema=schema))
    resolver = ReferenceResolver(config)
    assert resolver.resolve(_record(decision={"label": "x"})).excluded is None
    assert resolver.resolve(_record(decision={"other": 1})).excluded == (
        "decision_not_valid_json"
    )
    assert resolver.resolve(_record(decision="{")).excluded == "decision_not_valid_json"


def test_text_decisions_are_trimmed_and_must_not_be_empty():
    resolver = ReferenceResolver(make_work_spec(decision=DecisionParams(type="text")))
    assert resolver.resolve(_record(decision="  A reply. ")).human_decision == (
        "A reply."
    )
    assert resolver.resolve(_record(decision="   ")).excluded == "decision_empty"
