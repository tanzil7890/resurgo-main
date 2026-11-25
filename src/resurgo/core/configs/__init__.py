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

"""Configuration module for the Resurgo library.

This module provides various configuration classes and parameters used throughout
the Resurgo framework for tasks such as training, evaluation, inference,
and job management.

The configurations are organized into different categories:

- Evaluation:
    - :class:`~resurgo.core.configs.async_evaluation_config.AsyncEvaluationConfig`
    - :class:`~resurgo.core.configs.evaluation_config.EvaluationConfig`
    - :class:`~resurgo.core.configs.evaluation_config.EvaluationFramework`
- Generation and Inference:
    - :class:`~resurgo.core.configs.params.generation_params.GenerationParams`
    - :class:`~resurgo.core.configs.inference_config.InferenceConfig`
    - :class:`~resurgo.core.configs.inference_engine_type.InferenceEngineType`
- Job Management:
    - :class:`~resurgo.core.configs.job_config.JobConfig`
    - :class:`~resurgo.core.configs.job_config.JobResources`
    - :class:`~resurgo.core.configs.job_config.StorageMount`
- Data:
    - :class:`~resurgo.core.configs.params.data_params.DataParams`
    - :class:`~resurgo.core.configs.params.data_params.DatasetParams`
    - :class:`~resurgo.core.configs.params.data_params.DatasetSplit`
    - :class:`~resurgo.core.configs.params.data_params.DatasetSplitParams`
    - :class:`~resurgo.core.configs.params.data_params.MixtureStrategy`
- Model:
    - :class:`~resurgo.core.configs.params.model_params.ModelParams`
    - :class:`~resurgo.core.configs.params.peft_params.PeftParams`
    - :class:`~resurgo.core.configs.params.fsdp_params.FSDPParams`
- Training:
    - :class:`~resurgo.core.configs.training_config.TrainingConfig`
    - :class:`~resurgo.core.configs.params.training_params.TrainingParams`
    - :class:`~resurgo.core.configs.params.training_params.MixedPrecisionDtype`
    - :class:`~resurgo.core.configs.params.training_params.SchedulerType`
    - :class:`~resurgo.core.configs.params.training_params.TrainerType`
    - :class:`~resurgo.core.configs.params.peft_params.LoraWeightInitialization`
    - :class:`~resurgo.core.configs.params.peft_params.PeftSaveMode`
    - :class:`~resurgo.core.configs.params.grpo_params.GrpoParams`
- Profiling:
    - :class:`~resurgo.core.configs.params.profiler_params.ProfilerParams`
- Telemetry:
    - :class:`~resurgo.core.configs.params.telemetry_params.TelemetryParams`
- Judge:
    - :class:`~resurgo.core.configs.judge_config.JudgeConfig`
    - :class:`~resurgo.core.configs.params.judge_params.JudgeOutputType`
    - :class:`~resurgo.core.configs.params.judge_params.JudgeResponseFormat`
    - :class:`~resurgo.core.configs.params.rubric_judge_params.JudgeAggregation`
    - :class:`~resurgo.core.configs.params.rubric_judge_params.JudgeCriterion`
    - :class:`~resurgo.core.configs.params.rubric_judge_params.RubricJudgeParams`

Example:
    >>> from resurgo.core.configs import ModelParams, TrainingConfig, TrainingParams
    >>> model_params = ModelParams(model_name="gpt2")
    >>> training_params = TrainingParams(num_train_epochs=3)
    >>> training_config = TrainingConfig(
    ...     model=model_params,
    ...     training=training_params,
    ... )
    >>> # Use the training_config in your training pipeline

Note:
    All configuration classes inherit from
        :class:`~resurgo.core.configs.base_config.BaseConfig`,
        which provides common functionality such as serialization and validation.
"""

from resurgo.core.configs.analyze_config import (
    AnalyzeConfig,
    DatasetSource,
    SampleAnalyzerParams,
)
from resurgo.core.configs.async_evaluation_config import AsyncEvaluationConfig
from resurgo.core.configs.base_config import BaseConfig
from resurgo.core.configs.environment_config import EnvironmentConfig
from resurgo.core.configs.evaluation_config import EvaluationConfig
from resurgo.core.configs.grader_config import GraderConfig
from resurgo.core.configs.inference_config import InferenceConfig
from resurgo.core.configs.inference_engine_type import InferenceEngineType
from resurgo.core.configs.job_config import JobConfig, JobResources, StorageMount
from resurgo.core.configs.judge_config import JudgeConfig
from resurgo.core.configs.params.data_params import (
    DataParams,
    DatasetParams,
    DatasetSplit,
    DatasetSplitParams,
    MixtureStrategy,
    TrainTarget,
)
from resurgo.core.configs.params.evaluation_params import (
    EvaluationBackend,
    EvaluationTaskParams,
    LMHarnessTaskParams,
)
from resurgo.core.configs.params.fsdp_params import (
    AutoWrapPolicy,
    BackwardPrefetch,
    FSDPParams,
    ShardingStrategy,
    StateDictType,
)
from resurgo.core.configs.params.generation_params import GenerationParams
from resurgo.core.configs.params.grpo_params import GrpoParams
from resurgo.core.configs.params.guided_decoding_params import GuidedDecodingParams
from resurgo.core.configs.params.judge_params import (
    JudgeOutputType,
    JudgeResponseFormat,
)
from resurgo.core.configs.params.model_params import ModelParams
from resurgo.core.configs.params.peft_params import (
    LoraWeightInitialization,
    PeftParams,
    PeftSaveMode,
)
from resurgo.core.configs.params.profiler_params import ProfilerParams
from resurgo.core.configs.params.remote_params import RemoteParams
from resurgo.core.configs.params.rubric_judge_params import (
    JudgeAggregation,
    JudgeCriterion,
    RubricJudgeParams,
)
from resurgo.core.configs.params.synthesis_params import (
    DatasetSource as DatasetSourceParam,
)
from resurgo.core.configs.params.synthesis_params import (
    DocumentSegmentationParams,
    DocumentSource,
    ExampleSource,
    GeneralSynthesisParams,
    GeneratedAttribute,
    GeneratedAttributePostprocessingParams,
    MultiTurnAttribute,
    SampledAttribute,
    SampledAttributeValue,
    SegmentationStrategy,
    TextConversation,
    TextMessage,
    TransformationStrategy,
    TransformationType,
    TransformedAttribute,
)
from resurgo.core.configs.params.telemetry_params import TelemetryParams
from resurgo.core.configs.params.training_params import (
    MixedPrecisionDtype,
    SchedulerType,
    TrainerType,
    TrainingParams,
)
from resurgo.core.configs.params.tuning_params import (
    TunerType,
    TuningParams,
)
from resurgo.core.configs.quantization_config import QuantizationConfig
from resurgo.core.configs.synthesis_config import SynthesisConfig
from resurgo.core.configs.training_config import TrainingConfig
from resurgo.core.configs.tuning_config import TuningConfig
from resurgo.core.configs.work_spec_config import WorkSpecConfig
from resurgo.exceptions import ResurgoConfigError

__all__ = [
    "AsyncEvaluationConfig",
    "AutoWrapPolicy",
    "BackwardPrefetch",
    "BaseConfig",
    "DataParams",
    "DatasetParams",
    "DatasetSplit",
    "DatasetSplitParams",
    "AnalyzeConfig",
    "DatasetSource",
    "SampleAnalyzerParams",
    "EvaluationTaskParams",
    "EvaluationConfig",
    "EvaluationBackend",
    "EvaluationConfig",
    "EnvironmentConfig",
    "EvaluationTaskParams",
    "FSDPParams",
    "GenerationParams",
    "GraderConfig",
    "GrpoParams",
    "GuidedDecodingParams",
    "InferenceConfig",
    "InferenceEngineType",
    "JobConfig",
    "JobResources",
    "JudgeAggregation",
    "JudgeConfig",
    "JudgeCriterion",
    "JudgeOutputType",
    "JudgeResponseFormat",
    "LMHarnessTaskParams",
    "LoraWeightInitialization",
    "MixedPrecisionDtype",
    "TrainTarget",
    "MixtureStrategy",
    "ModelParams",
    "ResurgoConfigError",
    "PeftParams",
    "PeftSaveMode",
    "ProfilerParams",
    "RubricJudgeParams",
    "QuantizationConfig",
    "RemoteParams",
    "SchedulerType",
    "ShardingStrategy",
    "StateDictType",
    "StorageMount",
    "SynthesisConfig",
    "TelemetryParams",
    "TrainerType",
    "TrainingConfig",
    "TrainingParams",
    "TunerType",
    "TuningConfig",
    "TuningParams",
    "WorkSpecConfig",
    "DatasetSourceParam",
    "DocumentSegmentationParams",
    "DocumentSource",
    "ExampleSource",
    "GeneratedAttributePostprocessingParams",
    "GeneralSynthesisParams",
    "GeneratedAttribute",
    "SampledAttribute",
    "SampledAttributeValue",
    "SegmentationStrategy",
    "TextConversation",
    "TextMessage",
    "TransformationStrategy",
    "TransformationType",
    "TransformedAttribute",
    "MultiTurnAttribute",
]
