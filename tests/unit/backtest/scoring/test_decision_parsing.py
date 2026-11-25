import pytest

from resurgo.backtest.scoring.decision_parsing import (
    final_assistant_text,
    guided_decoding_for,
    parse_decision,
    strip_reasoning,
)
from resurgo.core.configs.params.work_spec_params import DecisionParams
from resurgo.core.types import Conversation, Message, Role

CHOICE = DecisionParams(type="choice", choices=["approve", "deny", "escalate"])
SCHEMA = {
    "type": "object",
    "properties": {"label": {"type": "string"}, "amount": {"type": "number"}},
    "required": ["label"],
}
JSON = DecisionParams(type="json", json_schema=SCHEMA)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("approve", "approve"),
        ("  **Deny**.  ", "deny"),
        ("`escalate`", "escalate"),
        ('{"decision": "Approve"}', "approve"),
        ('```json\n{"answer": "deny"}\n```', "deny"),
        ("The claim is covered.\nDecision: approve", "approve"),
        ("**Final answer:** escalate", "escalate"),
        ("Reasoning here.\n\napprove", "approve"),
        ("I recommend that we deny this claim.", "deny"),
        ("<think>approve? deny?</think>escalate", "escalate"),
    ],
)
def test_choice_parsing(text, expected):
    parsed = parse_decision(text, CHOICE)
    assert parsed.ok and parsed.value == expected


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("Approve or deny, hard to say.", "several labels"),
        ("Needs more information.", "none of the labels"),
        ("disapprove", "none of the labels"),
        ("", "empty"),
        (None, "empty"),
        ("<think>still thinking", "only reasoning"),
    ],
)
def test_choice_parse_failures(text, error):
    parsed = parse_decision(text, CHOICE)
    assert not parsed.ok and parsed.value is None and error in (parsed.error or "")


def test_case_sensitive_choices():
    decision = DecisionParams(
        type="choice", choices=["Yes", "yes"], case_sensitive=True
    )
    assert parse_decision("Yes", decision).value == "Yes"


@pytest.mark.parametrize(
    "text",
    [
        '{"label": "ok", "amount": 3}',
        'Here you go:\n```json\n{"label": "ok", "amount": 3}\n```',
        'Result: {"label": "ok", "amount": 3} as requested',
    ],
)
def test_json_parsing(text):
    parsed = parse_decision(text, JSON)
    assert parsed.ok and parsed.value == {"label": "ok", "amount": 3}


def test_json_schema_and_missing_json():
    bad = parse_decision('{"amount": 3}', JSON)
    assert not bad.ok and "schema" in (bad.error or "")
    assert not parse_decision("no json here", JSON).ok
    any_json = parse_decision("[1, 2]", DecisionParams(type="json"))
    assert any_json.ok and any_json.value == [1, 2]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("```sql\nSELECT 1;\n```", "SELECT 1;"),
        ("Try:\n```\nSELECT a FROM t\n```", "SELECT a FROM t"),
        ("I will query.\nSELECT a\nFROM t", "SELECT a\nFROM t"),
        (
            "WITH x AS (SELECT 1) SELECT * FROM x",
            "WITH x AS (SELECT 1) SELECT * FROM x",
        ),
    ],
)
def test_sql_parsing(text, expected):
    parsed = parse_decision(text, DecisionParams(type="sql"))
    assert parsed.ok and parsed.value == expected


def test_text_parsing():
    parsed = parse_decision(
        "<think>hmm</think>  Dear customer, sorry. ", DecisionParams(type="text")
    )
    assert parsed.value == "Dear customer, sorry."


def test_strip_reasoning():
    assert strip_reasoning("<THINKING>a</THINKING>b<reasoning>c</reasoning>d") == "bd"


def test_final_assistant_text():
    conversation = Conversation(
        messages=[
            Message(role=Role.USER, content="q"),
            Message(role=Role.ASSISTANT, content="answer"),
        ]
    )
    assert final_assistant_text(conversation) == "answer"
    assert final_assistant_text(Conversation(messages=[])) is None
    assert final_assistant_text(None) is None


def test_guided_decoding():
    assert guided_decoding_for(CHOICE).choice == ["approve", "deny", "escalate"]  # type: ignore[union-attr]
    assert guided_decoding_for(JSON).json == SCHEMA  # type: ignore[union-attr]
    assert guided_decoding_for(DecisionParams(type="json")) is None
    assert guided_decoding_for(DecisionParams(type="text")) is None
