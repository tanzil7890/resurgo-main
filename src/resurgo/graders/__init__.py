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

"""Graders: one interface that scores answers in [0, 1].

Importing this package registers the built-in graders: ``exact_match``,
``field_match``, ``reward_function``, ``judge`` and ``composite``. Build one from
config with :func:`resurgo.builders.graders.build_grader`.
"""

from resurgo.graders.base_grader import (
    BaseGrader,
    GraderError,
    ItemGrader,
    Score,
    clip_score,
)
from resurgo.graders.calibration import CalibrationResult, calibrate, cohen_kappa
from resurgo.graders.composite_grader import CompositeGrader
from resurgo.graders.judge_grader import JudgeGrader
from resurgo.graders.match_graders import ExactMatchGrader, FieldMatchGrader
from resurgo.graders.reward_function_grader import RewardFunctionGrader

__all__ = [
    "BaseGrader",
    "CalibrationResult",
    "CompositeGrader",
    "ExactMatchGrader",
    "FieldMatchGrader",
    "GraderError",
    "ItemGrader",
    "JudgeGrader",
    "RewardFunctionGrader",
    "Score",
    "calibrate",
    "clip_score",
    "cohen_kappa",
]
