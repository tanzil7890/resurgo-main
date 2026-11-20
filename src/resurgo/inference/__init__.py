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

"""Inference module for the Resurgo library.

This module provides various implementations for running model inference.
"""

from resurgo.inference.anthropic_inference_engine import AnthropicInferenceEngine
from resurgo.inference.bedrock_inference_engine import BedrockInferenceEngine
from resurgo.inference.cerebras_inference_engine import CerebrasInferenceEngine
from resurgo.inference.deepseek_inference_engine import DeepSeekInferenceEngine
from resurgo.inference.fireworks_inference_engine import FireworksInferenceEngine
from resurgo.inference.gcp_inference_engine import GoogleVertexInferenceEngine
from resurgo.inference.gemini_inference_engine import GoogleGeminiInferenceEngine
from resurgo.inference.huggingface_inference_engine import (
    HuggingFaceRouterInferenceEngine,
)
from resurgo.inference.litellm_inference_engine import LiteLLMInferenceEngine
from resurgo.inference.llama_cpp_inference_engine import LlamaCppInferenceEngine
from resurgo.inference.native_text_inference_engine import NativeTextInferenceEngine
from resurgo.inference.openai_inference_engine import OpenAIInferenceEngine
from resurgo.inference.openrouter_inference_engine import OpenRouterInferenceEngine
from resurgo.inference.parasail_inference_engine import ParasailInferenceEngine
from resurgo.inference.remote_inference_engine import RemoteInferenceEngine
from resurgo.inference.remote_vllm_inference_engine import RemoteVLLMInferenceEngine
from resurgo.inference.sambanova_inference_engine import SambanovaInferenceEngine
from resurgo.inference.sglang_inference_engine import SGLangInferenceEngine
from resurgo.inference.together_inference_engine import TogetherInferenceEngine
from resurgo.inference.vllm_inference_engine import VLLMInferenceEngine

__all__ = [
    "AnthropicInferenceEngine",
    "BedrockInferenceEngine",
    "CerebrasInferenceEngine",
    "DeepSeekInferenceEngine",
    "FireworksInferenceEngine",
    "GoogleGeminiInferenceEngine",
    "GoogleVertexInferenceEngine",
    "HuggingFaceRouterInferenceEngine",
    "LiteLLMInferenceEngine",
    "LlamaCppInferenceEngine",
    "NativeTextInferenceEngine",
    "OpenAIInferenceEngine",
    "OpenRouterInferenceEngine",
    "ParasailInferenceEngine",
    "RemoteInferenceEngine",
    "RemoteVLLMInferenceEngine",
    "SambanovaInferenceEngine",
    "SGLangInferenceEngine",
    "TogetherInferenceEngine",
    "VLLMInferenceEngine",
]
