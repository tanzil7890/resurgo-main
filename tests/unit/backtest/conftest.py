"""Shared fixtures for backtest tests."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from resurgo.core.configs.params.work_spec_params import (
    DecisionParams,
    FieldMappingParams,
    OutcomeParams,
    PromptParams,
    RecordSourceParams,
)
from resurgo.core.configs.params.workspace_params import WorkspaceParams
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.utils.workspace import Workspace

REPO_ROOT = Path(__file__).resolve().parents[3]
EXAMPLE_WORK_SPEC = REPO_ROOT / "configs/examples/backtest_claims/work_spec.yaml"
PSEUDONYM_KEY = "fake" * 8  # Not a secret: a test-only value.


@pytest.fixture(autouse=True)
def pseudonym_key(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv("RESURGO_PSEUDONYM_KEY", PSEUDONYM_KEY)
    return PSEUDONYM_KEY


@pytest.fixture
def workspace(tmp_path: Path) -> Workspace:
    return Workspace(tmp_path / "ws", "proj")


def make_work_spec(
    *,
    decision: DecisionParams | None = None,
    fields: dict[str, str] | None = None,
    available_at: dict[str, str] | None = None,
    outcome: OutcomeParams | None = None,
    user_template: str = "Claim: {text}\nAmount: {amount}",
    system_template: str = "",
    workspace_dir: str = "",
) -> WorkSpecConfig:
    """Builds a small claims work spec. ``fields`` maps column -> role."""
    roles = fields or {
        "id": "id",
        "at": "time",
        "text": "input",
        "amount": "input",
        "worker": "worker",
        "case": "case",
        "region": "stratum",
        "decision": "decision",
        "appeal": "outcome",
        "corrected": "outcome",
        "appeal_at": "outcome_time",
    }
    mappings = {
        name: FieldMappingParams(
            role=role, available_at_field=(available_at or {}).get(name)
        )
        for name, role in roles.items()
    }
    return WorkSpecConfig(
        work_spec_id="claims",
        records=RecordSourceParams(path="unused.csv", fields=mappings),
        decision=decision
        or DecisionParams(type="choice", choices=["approve", "deny", "escalate"]),
        outcome=outcome
        or OutcomeParams(
            confirms_when={"appeal": ["none", "upheld"]},
            overturns_when={"appeal": ["overturned"]},
            corrected_decision_field="corrected",
        ),
        prompt=PromptParams(
            system_template=system_template, user_template=user_template
        ),
        workspace=WorkspaceParams(workspace_dir=workspace_dir or "output/workspace"),
    )


def make_row(index: int, **overrides) -> dict:
    """Builds one source row for :func:`make_work_spec`."""
    row = {
        "id": f"R{index:04d}",
        "at": (datetime(2025, 1, 1, 10) + timedelta(days=index)).isoformat(),
        "text": f"Claim number {index}",
        "amount": str(100 + index),
        "worker": f"worker-{index % 3}",
        "case": f"case-{index}",
        "region": ["north", "south"][index % 2],
        "decision": ["approve", "deny", "escalate"][index % 3],
        "appeal": "none",
        "corrected": None,
        "appeal_at": None,
    }
    row.update(overrides)
    return row
