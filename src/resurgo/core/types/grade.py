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

"""What a grader receives and what it returns.

One input shape serves exam attempts and recorded traces alike: an item id, the
conversation that ends with the answer being graded, the parsed decision when
there is one, and the reference to compare with. A result always has a score in
``[0, 1]``. A grader that could not grade an item returns ``failed=True``, which
is kept apart from a score of zero: a grader outage must never look like a bad
answer.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pydantic
from pydantic import ConfigDict, Field, JsonValue

from resurgo.core.types.conversation import Conversation, Role


class GradeInput(pydantic.BaseModel):
    """One answer to grade."""

    model_config = ConfigDict(extra="allow")

    item_id: str
    """Id of what is graded: an exam task id or a trace id."""

    conversation: Conversation | None = None
    """The prompt followed by the answer. The last assistant message is the
    answer unless ``response`` is set."""

    response: str | None = None
    """The answer's raw text. Taken from ``conversation`` when unset."""

    decision: JsonValue = None
    """The decision parsed from the answer, when the work has a decision shape."""

    parse_failed: bool = False
    """Whether the answer could not be parsed into a decision. A parse failure
    is the answer's fault and scores zero; it is not a grader failure."""

    reference: JsonValue = None
    """What the answer is compared with."""

    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    """Extra data some graders need, such as ``extra_info`` for reward
    functions."""

    def response_text(self) -> str:
        """Returns the answer's text: ``response``, or the last assistant message."""
        if self.response is not None:
            return self.response
        if self.conversation is not None:
            message = self.conversation.last_message(Role.ASSISTANT)
            if message is not None and message.content is not None:
                return (
                    message.content
                    if isinstance(message.content, str)
                    else message.compute_flattened_text_content()
                )
        return ""


class GradeResult(pydantic.BaseModel):
    """A grader's verdict on one answer."""

    model_config = ConfigDict(extra="allow")

    item_id: str
    """Id of the graded item."""

    grader_id: str
    """Id of the grader, from its config."""

    grader_version: str
    """Version of the grader's config; change it whenever grading changes."""

    score: float = 0.0
    """Score in ``[0, 1]``. Zero when ``failed``."""

    passed: bool | None = None
    """Whether the score reaches the grader's pass threshold. None when failed."""

    explanation: str | None = None
    """Why the grader gave this score, when it says."""

    details: dict[str, JsonValue] = Field(default_factory=dict)
    """Grader-specific details, such as per-field matches."""

    failed: bool = False
    """Whether the grader itself failed on this item."""

    error: str | None = None
    """What went wrong when ``failed``."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    """When the grade was made."""

    @pydantic.field_validator("score")
    @classmethod
    def _check_score(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"Grade scores must be in [0, 1]; got {value}.")
        return value
