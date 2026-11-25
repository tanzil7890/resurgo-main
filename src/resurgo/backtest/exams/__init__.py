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

"""Building frozen exams from work records and loading them back."""

from resurgo.backtest.exams.builder import ExamBuildResult, build_exam, default_exam_id
from resurgo.backtest.exams.exam_store import (
    Exam,
    ExamIntegrityError,
    exam_exists,
    list_exams,
    load_exam,
)
from resurgo.backtest.exams.prompt_renderer import PromptRenderer, load_instructions
from resurgo.backtest.exams.references import ReferenceResolver
from resurgo.backtest.exams.splitter import assign_splits

__all__ = [
    "Exam",
    "ExamBuildResult",
    "ExamIntegrityError",
    "PromptRenderer",
    "ReferenceResolver",
    "assign_splits",
    "build_exam",
    "default_exam_id",
    "exam_exists",
    "list_exams",
    "load_exam",
    "load_instructions",
]
