# Copyright 2026 - Resurgo
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Renders a conversation, tool calls included, as text for a judge prompt.

Judges see one string per placeholder. A multi-turn conversation becomes a
transcript with one labelled block per message; tool calls and tool results are
shown with their names and ids. Long transcripts are shortened in the middle:
the first user turn and the final assistant turn are always kept, because they
hold the request and the answer.
"""

from __future__ import annotations

import json

from resurgo.core.types.conversation import Conversation, Message, Role

# Default length limit of a rendered transcript, in characters.
DEFAULT_MAX_CHARS = 24_000


def message_text(message: Message) -> str:
    """Returns the text of a message, flattening multi-part content."""
    if message.content is None:
        return ""
    if isinstance(message.content, str):
        return message.content
    return message.compute_flattened_text_content()


def first_user_message(conversation: Conversation | None) -> str:
    """Returns the text of the first user message, or an empty string."""
    if conversation is None:
        return ""
    message = conversation.first_message(Role.USER)
    return message_text(message) if message is not None else ""


def system_prompt(conversation: Conversation | None) -> str:
    """Returns the text of the first system message, or an empty string."""
    if conversation is None:
        return ""
    message = conversation.first_message(Role.SYSTEM)
    return message_text(message) if message is not None else ""


def final_response(conversation: Conversation | None) -> str:
    """Returns the text of the last assistant message, or an empty string."""
    if conversation is None:
        return ""
    message = conversation.last_message(Role.ASSISTANT)
    return message_text(message) if message is not None else ""


def _render_message(message: Message) -> str:
    role = message.role.value.upper()
    parts = []
    text = message_text(message)
    if message.role == Role.TOOL:
        label = (
            f"[TOOL RESULT {message.tool_call_id}]"
            if message.tool_call_id
            else "[TOOL RESULT]"
        )
        parts.append(f"{label}\n{text}")
    elif text:
        parts.append(f"[{role}]\n{text}")
    for call in message.tool_calls or []:
        try:
            arguments = json.dumps(call.function.get_arguments_dict(), sort_keys=True)
        except ValueError:
            arguments = call.function.arguments
        parts.append(f"[{role} TOOL CALL {call.id}] {call.function.name}({arguments})")
    return "\n".join(parts)


def _shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    marker = "\n[... shortened ...]\n"
    keep = max(limit - len(marker), 0)
    head = keep // 2
    return text[:head] + marker + text[len(text) - (keep - head) :]


def render_trajectory(
    conversation: Conversation | None, *, max_chars: int = DEFAULT_MAX_CHARS
) -> str:
    """Returns the conversation as a transcript of at most ``max_chars`` characters.

    When the full transcript is too long, messages between the first user turn
    and the final assistant turn are replaced by a marker saying how many were
    left out, and if that is still too long, the kept blocks are shortened in
    their middles.
    """
    if conversation is None or not conversation.messages:
        return ""
    blocks = [_render_message(m) for m in conversation.messages]
    blocks = [b for b in blocks if b]
    full = "\n\n".join(blocks)
    if len(full) <= max_chars:
        return full

    messages = conversation.messages
    first_user = next((i for i, m in enumerate(messages) if m.role == Role.USER), 0)
    last_assistant = next(
        (
            i
            for i in range(len(messages) - 1, -1, -1)
            if messages[i].role == Role.ASSISTANT
        ),
        len(messages) - 1,
    )
    head = [_render_message(m) for m in messages[: first_user + 1]]
    tail = [_render_message(m) for m in messages[max(last_assistant, first_user + 1) :]]
    omitted = len(messages) - len(head) - len(tail)
    kept = [b for b in head if b]
    if omitted > 0:
        kept.append(f"[... {omitted} messages left out ...]")
    kept.extend(b for b in tail if b)
    text = "\n\n".join(kept)
    if len(text) <= max_chars:
        return text
    share = max(max_chars // max(len(kept), 1) - 2, 1)
    return _shorten("\n\n".join(_shorten(b, share) for b in kept), max_chars)
