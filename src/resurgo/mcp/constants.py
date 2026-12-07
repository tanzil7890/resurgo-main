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

"""Constants and type definitions for Resurgo MCP server."""

from pathlib import Path
from typing import Literal

from resurgo.utils.system_info import get_package_version

# Task types supported by Resurgo
TaskType = Literal[
    "grpo",
    "gkd",
    "gold",
    "dpo",
    "kto",
    "sft",
    "evaluation",
    "inference",
    "pretraining",
    "synthesis",
    "quantization",
]

# Accelerator types
AcceleratorType = Literal["cuda", "mps", "none"]

# PEFT types
PeftType = Literal["lora", "qlora"]

# Validator task types (for validate_config tool)
ValidatorTaskType = Literal[
    "analyze",
    "async_evaluation",
    "evaluation",
    "inference",
    "job",
    "judge",
    "quantization",
    "synthesis",
    "training",
    "tuning",
]

# Data split names
DATA_SPLITS = ("train", "validation", "test")

# Comment prefixes to skip when extracting description
COMMENT_PREFIXES_TO_SKIP = (
    "Usage:",
    "See Also:",
    "Requirements:",
)

# Config categories
MODEL_FAMILIES_DIR = "recipes"
API_PROVIDERS_DIR = "apis"

# Special file names
TRAIN_YAML = "train.yaml"

# Cache sizes
YAML_CACHE_SIZE = 500
CONFIGS_CACHE_SIZE = 1

# Default search limit
DEFAULT_SEARCH_LIMIT = 20

# Config sync settings
CONFIGS_SYNC_MARKER = ".last_sync"
CONFIGS_VERSION_MARKER = ".version"
GITHUB_API_URL = "https://api.github.com/repos/tanzil7890/resurgo-main"
GITHUB_RAW_URL = "https://raw.githubusercontent.com/tanzil7890/resurgo-main"

# The resurgo release version that the bundled configs/ directory corresponds to.
# Derived from the installed package so it stays in sync automatically.
BUNDLED_RESURGO_VERSION = get_package_version("resurgo", fallback="0.0.0")

# HuggingFace API timeout (seconds) for pre-flight checks
HF_API_TIMEOUT_SECONDS = 10

# Timeout (seconds) for the config sync HTTP download.
CONFIG_SYNC_TIMEOUT_SECONDS: float = 15.0

# Hardware check constants
MIN_CC_BF16 = 8.0  # Ampere+ required for native bf16
MIN_CC_FLASH_ATTN = 8.0  # Ampere+ required for flash attention 2
MIN_TORCH_VERSION_SDPA = "2.0"  # SDPA requires torch >= 2.0
MIN_TORCH_VERSION_COMPILE = "2.0"  # torch.compile requires torch >= 2.0

# Packages to check for hardware compatibility
HARDWARE_PACKAGES = frozenset(["torch", "flash-attn", "bitsandbytes", "deepspeed"])

VALID_RESURGO_COMMANDS = frozenset(
    ["train", "analyze", "synth", "evaluate", "eval", "infer", "tune", "quantize"]
)

# Base data directory for MCP job state (not cache – must survive reboots).
_MCP_DATA_DIR: Path = Path.home() / ".resurgo" / "mcp"

# Default path for the single-file JSON job registry.
DEFAULT_JOBS_FILE: Path = _MCP_DATA_DIR / "resurgo-jobs.json"

# Directory for job log files (set as RESURGO_LOGGING_DIR for local jobs).
# The resurgo.launcher LocalClient writes subprocess stdout/stderr here.
JOB_LOGS_DIR: Path = _MCP_DATA_DIR / "job-logs"

# Directory for per-job cloud launch staging files.
JOB_RUNS_DIR: Path = _MCP_DATA_DIR / "job-runs"

# How often to poll launcher status while streaming logs (seconds).
LOG_POLL_INTERVAL_SECONDS: float = 2.0

# How often to check for new log lines when tailing a file (seconds).
LOG_TAIL_INTERVAL_SECONDS: float = 1.0

# Default maximum number of log lines to stream to the client per
# get_job_status call.  After the cap, only progress updates are sent.
DEFAULT_STREAM_LINES: int = 200

# Curated human-readable descriptions for key modules. Auto-discovered modules
# not listed here will derive a description from their module docstring.
DOCS_MODULE_DESCRIPTIONS: dict[str, str] = {
    "resurgo.core.configs": "TrainingConfig and all top-level config dataclasses",
    "resurgo.core.configs.analyze_config": "AnalyzeConfig and analysis settings",
    "resurgo.core.configs.job_config": "JobConfig and job settings",
    "resurgo.core.configs.synthesis_config": "SynthesisConfig and synthesis settings",
    "resurgo.core.configs.params.model_params": "ModelParams and model settings",
    "resurgo.core.configs.params.training_params": "TrainingParams and settings",
    "resurgo.core.configs.params.data_params": (
        "DataParams, DatasetParams, DatasetSplitParams"
    ),
    "resurgo.core.configs.params.peft_params": "PeftParams for LoRA/QLoRA",
    "resurgo.core.configs.params.fsdp_params": "FSDPParams for FSDP",
    "resurgo.core.configs.params.generation_params": "GenerationParams for inference",
    "resurgo.core.configs.params.grpo_params": "GrpoParams for GRPO training",
    "resurgo.core.configs.params.evaluation_params": "Evaluation parameters",
    "resurgo.core.configs.params.deepspeed_params": "DeepSpeed parameters",
    "resurgo.core.configs.params.synthesis_params": "Synthesis parameters",
    "resurgo.core.distributed": "Distributed training utilities",
    "resurgo.core.evaluation.metrics": "Evaluation metrics",
    "resurgo.core.launcher.base_cluster": "Launcher base cluster APIs",
    "resurgo.core.registry.registry": "Registry utilities",
    "resurgo.core.tokenizers.utils": "Tokenizer helpers",
    "resurgo.core.trainers.resurgo_trainer": "Core training loop",
    "resurgo.core.types.conversation": "Conversation data types",
    "resurgo.core.datasets.base_dpo_dataset": "Base DPO dataset",
    "resurgo.core.datasets.base_rubric_dataset": "Base rubric dataset",
    "resurgo.core.feature_generators.base_feature_generator": "Feature generator base",
    "resurgo.evaluate_async": "Asynchronous evaluation entrypoint",
    "resurgo.infer": "Inference entrypoint",
    "resurgo.inference": "Inference engine classes",
    "resurgo.inference.adaptive_semaphore": "Adaptive inference concurrency",
    "resurgo.inference.remote_inference_engine": "Remote inference engine",
    "resurgo.judge": "Judging entrypoint",
    "resurgo.datasets": "Dataset implementations",
    "resurgo.builders": "Builder factory functions",
    "resurgo.launcher": "Job launching infrastructure",
    "resurgo.launcher.clouds.sky_cloud": "Sky cloud launcher",
    "resurgo.launcher.clouds.local_cloud": "Local cloud launcher",
    "resurgo.launcher.clouds.slurm_cloud": "Slurm cloud launcher",
    "resurgo.quantize.base": "Quantization base",
    "resurgo.quantize.utils": "Quantization utilities",
    "resurgo.judges": "Judge implementations",
    "resurgo.judges.base_judge": "Base judge interfaces",
}

# Module prefixes to skip during auto-discovery. Modules under these prefixes
# are either expensive to import, internal plumbing, or not useful for API
# documentation purposes.
DOCS_MODULE_DENYLIST_PREFIXES: tuple[str, ...] = (
    "resurgo.cli.",
    "resurgo.mcp.",
    "resurgo.telemetry",
    "resurgo.utils.",
    "resurgo.performance",
)

# Individual modules to skip (exact match).
DOCS_MODULE_DENYLIST: frozenset[str] = frozenset(
    {
        "resurgo.__main__",
        "resurgo.mcp",
    }
)
DOCS_MAX_RESULTS: int = 10
DOCS_MAX_METHODS_PER_CLASS: int = 10
