from resurgo.core.types import (
    Conversation,
    FunctionCall,
    Message,
    Role,
    ToolCall,
)
from resurgo.graders.trajectory_rendering import (
    final_response,
    first_user_message,
    render_trajectory,
    system_prompt,
)


def _conversation(middle: int = 0) -> Conversation:
    messages = [
        Message(role=Role.SYSTEM, content="Rules"),
        Message(role=Role.USER, content="Find order 7"),
        Message(
            role=Role.ASSISTANT,
            tool_calls=[
                ToolCall(
                    id="c1",
                    function=FunctionCall(name="lookup", arguments='{"id": 7}'),
                )
            ],
        ),
        Message(role=Role.TOOL, tool_call_id="c1", content='{"status": "shipped"}'),
    ]
    for i in range(middle):
        messages.append(Message(role=Role.USER, content=f"filler {i} " + "x" * 200))
    messages.append(Message(role=Role.ASSISTANT, content="It shipped."))
    return Conversation(messages=messages)


def test_parts():
    conversation = _conversation()
    assert first_user_message(conversation) == "Find order 7"
    assert system_prompt(conversation) == "Rules"
    assert final_response(conversation) == "It shipped."
    assert first_user_message(None) == "" and final_response(None) == ""


def test_render_includes_tool_calls_and_results():
    text = render_trajectory(_conversation())
    assert '[ASSISTANT TOOL CALL c1] lookup({"id": 7})' in text
    assert '[TOOL RESULT c1]\n{"status": "shipped"}' in text
    assert text.startswith("[SYSTEM]\nRules") and text.endswith(
        "[ASSISTANT]\nIt shipped."
    )


def test_long_transcripts_keep_request_and_answer():
    text = render_trajectory(_conversation(middle=50), max_chars=2_000)
    assert len(text) <= 2_000
    assert "Find order 7" in text and "It shipped." in text
    assert "messages left out" in text


def test_very_long_blocks_are_shortened():
    conversation = Conversation(
        messages=[
            Message(role=Role.USER, content="Q" * 5_000),
            Message(role=Role.ASSISTANT, content="A" * 5_000),
        ]
    )
    text = render_trajectory(conversation, max_chars=1_000)
    assert len(text) <= 1_000 and "shortened" in text


def test_empty():
    assert render_trajectory(None) == ""
