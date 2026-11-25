# Copyright 2025 - Oumi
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

"""Builders module for the Resurgo library.

This module provides builder functions to construct and configure
different components of the Resurgo framework, including datasets, models,
optimizers, and trainers.

The builder functions encapsulate the complexity of creating these components,
allowing for easier setup and configuration of machine learning experiments.
"""

from resurgo.builders.callbacks import build_training_callbacks
from resurgo.builders.collators import (
    build_collator_from_config,
    build_data_collator,
    resolve_collator_templates,
)
from resurgo.builders.data import (
    build_dataset,
    build_dataset_mixture,
)
from resurgo.builders.environments import build_environment
from resurgo.builders.graders import build_grader
from resurgo.builders.metrics import build_metrics_function
from resurgo.builders.models import (
    build_chat_template,
    build_model,
    build_peft_model,
    build_tokenizer,
    is_image_text_llm,
)
from resurgo.builders.optimizers import build_optimizer
from resurgo.builders.processors import build_processor
from resurgo.builders.quantizers import build_quantizer
from resurgo.builders.rewards import build_reward_functions
from resurgo.builders.rollouts import build_rollout_function
from resurgo.builders.training import build_trainer
from resurgo.builders.tuning import build_tuner

__all__ = [
    "build_chat_template",
    "build_dataset_mixture",
    "build_dataset",
    "build_data_collator",
    "build_environment",
    "build_grader",
    "build_metrics_function",
    "build_model",
    "build_optimizer",
    "build_peft_model",
    "build_processor",
    "build_quantizer",
    "build_reward_functions",
    "build_rollout_function",
    "build_tokenizer",
    "build_trainer",
    "build_tuner",
    "build_training_callbacks",
    "is_image_text_llm",
    "build_collator_from_config",
    "resolve_collator_templates",
]
