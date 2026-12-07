<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/tanzil7890/resurgo-main/raw/main/docs/_static/logo/header_readme_dark.svg">
  <img alt="Resurgo Logo" src="https://github.com/tanzil7890/resurgo-main/raw/main/docs/_static/logo/header_readme.svg" width="420">
</picture>

[![Documentation](https://img.shields.io/badge/Documentation-resurgo-blue.svg)](https://tanzil7890.github.io/resurgo-main/index.html)
[![PyPI version](https://badge.fury.io/py/resurgo.svg)](https://badge.fury.io/py/resurgo)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Tests](https://github.com/tanzil7890/resurgo-main/actions/workflows/pretest.yaml/badge.svg?branch=main)](https://github.com/tanzil7890/resurgo-main/actions/workflows/pretest.yaml)
[![GitHub Repo stars](https://img.shields.io/github/stars/tanzil7890/resurgo-main)](https://github.com/tanzil7890/resurgo-main/stargazers)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit)
[![About](https://img.shields.io/badge/About-resurgo-blue.svg)](https://github.com/tanzil7890/resurgo-main)

### Everything you need to build state-of-the-art foundation models, end-to-end

## 🔎 About

Resurgo is a fully open-source platform that streamlines the entire lifecycle of foundation models - from data preparation and training to evaluation and deployment. Whether you're developing on a laptop, launching large scale experiments on a cluster, or deploying models in production, Resurgo provides the tools and workflows you need.

With Resurgo, you can:

- 🚀 Train and fine-tune models from 10M to 400B+ parameters using state-of-the-art techniques (SFT, LoRA, QLoRA, DPO, GRPO, and more)
- 🛠️ Train agentic, tool-using models: tool-calling SFT, executable tool environments (database, HTTP endpoint, lookup, simulated), and reinforcement learning over those environments with verl GRPO
- 🤖 Work with both text and multimodal models (Llama, Gemma, Qwen, DeepSeek, GLM, Phi, and others)
- 🔄 Synthesize and curate training data, including multi-turn tool-use conversations, with LLM judges
- ⚡️ Serve models efficiently with popular inference engines (vLLM, SGLang), or deploy to dedicated endpoints with `resurgo deploy`
- 📊 Evaluate models across standard benchmarks and with multi-criteria rubric judges
- 🌎 Run anywhere - from laptops to clusters to clouds (AWS, Azure, GCP, Lambda, Modal, Slurm, and more)
- 🔌 Integrate with both open models and commercial APIs (OpenAI, Anthropic, Vertex AI, Together, Fireworks, Parasail, ...), and drive Resurgo from Claude or Cursor with the `resurgo-mcp` MCP server

All with one consistent API, production-grade reliability, and all the flexibility you need for research.

Learn more in the [documentation](https://tanzil7890.github.io/resurgo-main/), or jump right in with the [quickstart guide](https://tanzil7890.github.io/resurgo-main/get_started/quickstart.html).

## 🚀 Getting Started

| **Notebook** | **Try in Colab** | **Goal** |
|----------|--------------|-------------|
| **🎯 Getting Started: A Tour** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - A Tour.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Quick tour of core features: training, evaluation, inference, and job management |
| **🔧 Model Finetuning Guide** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Finetuning Tutorial.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | End-to-end guide to LoRA tuning with data prep, training, and evaluation |
| **📚 Model Distillation** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Distill a Large Model.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Guide to distilling large models into smaller, efficient ones |
| **📋 Model Evaluation** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Evaluation with Resurgo.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Comprehensive model evaluation using Resurgo's evaluation framework |
| **☁️ Remote Training** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Running Jobs Remotely.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Launch and monitor training jobs on cloud (AWS, Azure, GCP, Lambda, etc.) platforms |
| **📈 LLM-as-a-Judge** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Simple Judge.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Filter and curate training data with built-in judges |
| **🎯 GRPO Reinforcement Learning** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - OpenEnv GRPO with trl.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Train a model with GRPO in an OpenEnv reinforcement learning environment |
| **🖼️ Vision Language Models** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Vision Language Models.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Fine-tune and run inference with vision-language models |
| **⚡️ vLLM Inference** | <a target="_blank" href="https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo - Using vLLM Engine for Inference.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> | Run fast local inference with the vLLM engine |

## 🔧 Usage

### Installation

Choose the installation method that works best for you:

<details open>
<summary><b>Using pip (Recommended)</b></summary>

```bash
# Basic installation
uv pip install resurgo

# With GPU support
uv pip install 'resurgo[gpu]'

# Latest development version
uv pip install git+https://github.com/tanzil7890/resurgo-main.git
```

Don't have uv? [Install it](https://docs.astral.sh/uv/getting-started/installation/) or use `pip` instead.

</details>

<details>
<summary><b>Using Docker</b></summary>

```bash
# Pull the latest image
docker pull ghcr.io/tanzil7890/resurgo-main:latest

# Run resurgo commands
docker run --gpus all -it ghcr.io/tanzil7890/resurgo-main:latest resurgo --help

# Train with a mounted config
docker run --gpus all -v $(pwd):/workspace -it ghcr.io/tanzil7890/resurgo-main:latest \
    resurgo train --config /workspace/my_config.yaml
```

</details>

<details>
<summary><b>Quick Install Script (Experimental)</b></summary>

Try Resurgo without setting up a Python environment. This installs Resurgo in an isolated environment:

```bash
curl -LsSf https://raw.githubusercontent.com/tanzil7890/resurgo-main/main/install.sh | bash
```

</details>

For more advanced installation options, see the [installation guide](https://tanzil7890.github.io/resurgo-main/get_started/installation.html).

### Resurgo CLI

You can quickly use the `resurgo` command to train, evaluate, and infer models using one of the existing [recipes](/configs/recipes):

```shell
# Training
resurgo train -c configs/recipes/smollm/sft/135m/quickstart_train.yaml

# Evaluation
resurgo evaluate -c configs/recipes/smollm/evaluation/135m/quickstart_eval.yaml

# Inference
resurgo infer -c configs/recipes/smollm/inference/135m_infer.yaml --interactive
```

For more advanced options, see the [training](https://tanzil7890.github.io/resurgo-main/user_guides/train/train.html), [evaluation](https://tanzil7890.github.io/resurgo-main/user_guides/evaluate/evaluate.html), [inference](https://tanzil7890.github.io/resurgo-main/user_guides/infer/infer.html), and [llm-as-a-judge](https://tanzil7890.github.io/resurgo-main/user_guides/judge/judge.html) guides.

### Running Jobs Remotely

You can run jobs remotely on cloud platforms (AWS, Azure, GCP, Lambda, etc.) using the `resurgo launch` command:

```shell
# GCP
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml

# AWS
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml --resources.cloud aws

# Azure
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml --resources.cloud azure

# Lambda
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml --resources.cloud lambda
```

**Note:** Resurgo is in <ins>beta</ins> and under active development. The core features are stable, but some advanced features might change as the platform improves.

## 💻 Why use Resurgo?

If you need a comprehensive platform for training, evaluating, or deploying models, Resurgo is a great choice.

Here are some of the key features that make Resurgo stand out:

- 🔧 **Zero Boilerplate**: Get started in minutes with ready-to-use recipes for popular models and workflows. No need to write training loops or data pipelines.
- 🏢 **Enterprise-Grade**: Built and validated by teams training models at scale
- 🎯 **Research Ready**: Perfect for ML research with easily reproducible experiments, and flexible interfaces for customizing each component.
- 🌐 **Broad Model Support**: Works with most popular model architectures - from tiny models to the largest ones, text-only to multimodal.
- 🚀 **SOTA Performance**: Native support for distributed training techniques (FSDP, DeepSpeed, DDP) and optimized inference engines (vLLM, SGLang).
- 🤝 **Community First**: 100% open source with an active community. No vendor lock-in, no strings attached.

## 📚 Examples &  Recipes

Explore the growing collection of ready-to-use configurations for state-of-the-art models and training workflows:

**Note:** These configurations are not an exhaustive list of what's supported, simply examples to get you started. You can find a more exhaustive list of supported [models](https://tanzil7890.github.io/resurgo-main/resources/models/supported_models.html), and datasets ([supervised fine-tuning](https://tanzil7890.github.io/resurgo-main/resources/datasets/sft_datasets.html), [pre-training](https://tanzil7890.github.io/resurgo-main/resources/datasets/pretraining_datasets.html), [preference tuning](https://tanzil7890.github.io/resurgo-main/resources/datasets/preference_datasets.html), and [vision-language finetuning](https://tanzil7890.github.io/resurgo-main/resources/datasets/vl_sft_datasets.html)) in the resurgo documentation.

### Qwen Family

| Model | Example Configurations |
|-------|------------------------|
| Qwen3-Next 80B A3B | [LoRA](/configs/recipes/qwen3_next/sft/80b_a3b_lora/train.yaml) • [Inference](/configs/recipes/qwen3_next/inference/80b_a3b_infer.yaml) • [Inference (Instruct)](/configs/recipes/qwen3_next/inference/80b_a3b_instruct_infer.yaml) • [Evaluation](/configs/recipes/qwen3_next/evaluation/80b_a3b_eval.yaml) |
| Qwen3.5 0.8B | [FFT](/configs/recipes/qwen3_5/sft/0.8b_full/train.yaml) • [LoRA](/configs/recipes/qwen3_5/sft/0.8b_lora/train.yaml) • [Inference (vLLM)](/configs/recipes/qwen3_5/inference/0.8b_vllm_infer.yaml) • [Inference](/configs/recipes/qwen3_5/inference/0.8b_infer.yaml) |
| Qwen3 30B A3B | [LoRA](/configs/recipes/qwen3/sft/30b_a3b_lora/train.yaml) • [Inference](/configs/recipes/qwen3/inference/30b_a3b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/30b_a3b_eval.yaml) |
| Qwen3 32B | [LoRA](/configs/recipes/qwen3/sft/32b_lora/train.yaml) • [Inference](/configs/recipes/qwen3/inference/32b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/32b_eval.yaml) |
| Qwen3 14B | [LoRA](/configs/recipes/qwen3/sft/14b_lora/train.yaml) • [Inference](/configs/recipes/qwen3/inference/14b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/14b_eval.yaml) |
| Qwen3 8B | [FFT](/configs/recipes/qwen3/sft/8b_full/train.yaml) • [Inference](/configs/recipes/qwen3/inference/8b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/8b_eval.yaml) |
| Qwen3 4B | [FFT](/configs/recipes/qwen3/sft/4b_full/train.yaml) • [Inference](/configs/recipes/qwen3/inference/4b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/4b_eval.yaml) |
| Qwen3 1.7B | [FFT](/configs/recipes/qwen3/sft/1.7b_full/train.yaml) • [Inference](/configs/recipes/qwen3/inference/1.7b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/1.7b_eval.yaml) |
| Qwen3 0.6B | [FFT](/configs/recipes/qwen3/sft/0.6b_full/train.yaml) • [Inference](/configs/recipes/qwen3/inference/0.6b_infer.yaml) • [Evaluation](/configs/recipes/qwen3/evaluation/0.6b_eval.yaml) |
| Qwen3-Coder 30B A3B Instruct | [Inference (vLLM)](/configs/recipes/qwen3_coder/inference/30b_a3b_instruct_vllm_infer.yaml) • [Inference (vLLM, tool calling)](/configs/recipes/qwen3_coder/inference/30b_a3b_instruct_vllm_tool_calling_infer.yaml) • [Inference (GGUF)](/configs/recipes/qwen3_coder/inference/30b_a3b_instruct_gguf_infer.yaml) • [Inference (GGUF, macOS)](/configs/recipes/qwen3_coder/inference/30b_a3b_instruct_gguf_macos_infer.yaml) |
| QwQ 32B | [FFT](/configs/recipes/qwq/sft/full_train.yaml) • [LoRA](/configs/recipes/qwq/sft/lora_train.yaml) • [QLoRA](/configs/recipes/qwq/sft/qlora_train.yaml) • [Inference](/configs/recipes/qwq/inference/infer.yaml) • [Evaluation](/configs/recipes/qwq/evaluation/eval.yaml) |
| Qwen2.5-VL 3B | [SFT](/configs/recipes/vision/qwen2_5_vl_3b/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/qwen2_5_vl_3b/sft/lora/train.yaml) • [Inference (vLLM)](configs/recipes/vision/qwen2_5_vl_3b/inference/vllm_infer.yaml) • [Inference](configs/recipes/vision/qwen2_5_vl_3b/inference/infer.yaml) |
| Qwen2-VL 2B | [SFT](/configs/recipes/vision/qwen2_vl_2b/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/qwen2_vl_2b/sft/lora/train.yaml) • [Inference (vLLM)](configs/recipes/vision/qwen2_vl_2b/inference/vllm_infer.yaml) • [Inference (SGLang)](configs/recipes/vision/qwen2_vl_2b/inference/sglang_infer.yaml) • [Inference](configs/recipes/vision/qwen2_vl_2b/inference/infer.yaml) • [Evaluation](configs/recipes/vision/qwen2_vl_2b/evaluation/eval.yaml) |

### 💎 Gemma Family

| Model | Example Configurations |
|-------|------------------------|
| Gemma 4 E2B Instruct | [FFT](/configs/recipes/gemma4/sft/e2b_full/train.yaml) • [LoRA](/configs/recipes/gemma4/sft/e2b_lora/train.yaml) |
| Gemma 4 E4B Instruct | [FFT](/configs/recipes/gemma4/sft/e4b_full/train.yaml) • [LoRA](/configs/recipes/gemma4/sft/e4b_lora/train.yaml) |
| Gemma 4 12B Instruct | [FFT](/configs/recipes/gemma4/sft/12b_full/train.yaml) • [LoRA](/configs/recipes/gemma4/sft/12b_lora/train.yaml) |
| Gemma 4 26B A4B Instruct | [LoRA](/configs/recipes/gemma4/sft/26b_lora/train.yaml) |
| Gemma 4 31B Instruct | [LoRA](/configs/recipes/gemma4/sft/31b_lora/train.yaml) |
| Gemma 3 4B Instruct | [FFT](/configs/recipes/gemma3/sft/4b_full/train.yaml) • [Inference](/configs/recipes/gemma3/inference/4b_instruct_infer.yaml) • [Evaluation](/configs/recipes/gemma3/evaluation/4b/eval.yaml) |
| Gemma 3 12B Instruct | [LoRA](/configs/recipes/gemma3/sft/12b_lora/train.yaml) • [Inference](/configs/recipes/gemma3/inference/12b_instruct_infer.yaml) • [Evaluation](/configs/recipes/gemma3/evaluation/12b/eval.yaml) |
| Gemma 3 27B Instruct | [LoRA](/configs/recipes/gemma3/sft/27b_lora/train.yaml) • [Inference](/configs/recipes/gemma3/inference/27b_instruct_infer.yaml) • [Evaluation](/configs/recipes/gemma3/evaluation/27b/eval.yaml) |

### 🐋 DeepSeek R1 Family

| Model | Example Configurations |
|-------|------------------------|
| DeepSeek R1 671B | [Inference (Together AI)](configs/recipes/deepseek_r1/inference/671b_together/infer.yaml) |
| Distilled Llama 8B | [FFT](/configs/recipes/deepseek_r1/sft/distill_llama_8b/full_train.yaml) • [LoRA](/configs/recipes/deepseek_r1/sft/distill_llama_8b/lora_train.yaml) • [QLoRA](/configs/recipes/deepseek_r1/sft/distill_llama_8b/qlora_train.yaml) • [Inference](configs/recipes/deepseek_r1/inference/distill_llama_8b/infer.yaml) • [Evaluation](/configs/recipes/deepseek_r1/evaluation/distill_llama_8b/eval.yaml) |
| Distilled Llama 70B | [FFT](/configs/recipes/deepseek_r1/sft/distill_llama_70b/full_train.yaml) • [LoRA](/configs/recipes/deepseek_r1/sft/distill_llama_70b/lora_train.yaml) • [QLoRA](/configs/recipes/deepseek_r1/sft/distill_llama_70b/qlora_train.yaml) • [Inference](configs/recipes/deepseek_r1/inference/distill_llama_70b/infer.yaml) • [Evaluation](/configs/recipes/deepseek_r1/evaluation/distill_llama_70b/eval.yaml) |
| Distilled Qwen 1.5B | [FFT](/configs/recipes/deepseek_r1/sft/distill_qwen_1_5b/full_train.yaml) • [LoRA](/configs/recipes/deepseek_r1/sft/distill_qwen_1_5b/lora_train.yaml) • [Inference](configs/recipes/deepseek_r1/inference/distill_qwen_1_5b/infer.yaml) • [Evaluation](/configs/recipes/deepseek_r1/evaluation/distill_qwen_1_5b/eval.yaml) |
| Distilled Qwen 32B | [LoRA](/configs/recipes/deepseek_r1/sft/distill_qwen_32b/lora_train.yaml) • [Inference](configs/recipes/deepseek_r1/inference/distill_qwen_32b/infer.yaml) • [Evaluation](/configs/recipes/deepseek_r1/evaluation/distill_qwen_32b/eval.yaml) |

### 🦙 Llama Family

| Model | Example Configurations |
|-------|------------------------|
| Llama 4 Scout Instruct 17B | [FFT](/configs/recipes/llama4/sft/scout_instruct_full/train.yaml) • [LoRA](/configs/recipes/llama4/sft/scout_instruct_lora/train.yaml) • [QLoRA](/configs/recipes/llama4/sft/scout_instruct_qlora/train.yaml) • [Inference (vLLM)](/configs/recipes/llama4/inference/scout_instruct_vllm_infer.yaml) • [Inference](/configs/recipes/llama4/inference/scout_instruct_infer.yaml) • [Inference (Together.ai)](/configs/recipes/llama4/inference/scout_instruct_together_infer.yaml) |
| Llama 4 Scout 17B | [FFT](/configs/recipes/llama4/sft/scout_base_full/train.yaml)  |
| Llama 3.1 8B | [FFT](/configs/recipes/llama3_1/sft/8b_full/train.yaml) • [LoRA](/configs/recipes/llama3_1/sft/8b_lora/train.yaml) • [QLoRA](/configs/recipes/llama3_1/sft/8b_qlora/train.yaml) • [Pre-training](/configs/recipes/llama3_1/pretraining/8b/train.yaml) • [Inference (vLLM)](configs/recipes/llama3_1/inference/8b_rvllm_infer.yaml) • [Inference](/configs/recipes/llama3_1/inference/8b_infer.yaml) • [Evaluation](/configs/recipes/llama3_1/evaluation/8b_eval.yaml) |
| Llama 3.1 70B | [FFT](/configs/recipes/llama3_1/sft/70b_full/train.yaml) • [LoRA](/configs/recipes/llama3_1/sft/70b_lora/train.yaml) • [QLoRA](/configs/recipes/llama3_1/sft/70b_qlora/train.yaml) • [Inference](/configs/recipes/llama3_1/inference/70b_infer.yaml) • [Evaluation](/configs/recipes/llama3_1/evaluation/70b_eval.yaml) |
| Llama 3.1 405B | [FFT](/configs/recipes/llama3_1/sft/405b_full/train.yaml) • [LoRA](/configs/recipes/llama3_1/sft/405b_lora/train.yaml) • [QLoRA](/configs/recipes/llama3_1/sft/405b_qlora/train.yaml) |
| Llama 3.2 1B | [FFT](/configs/recipes/llama3_2/sft/1b_full/train.yaml) • [Inference (vLLM)](/configs/recipes/llama3_2/inference/1b_vllm_infer.yaml) • [Inference (SGLang)](/configs/recipes/llama3_2/inference/1b_sglang_infer.yaml) • [Inference](/configs/recipes/llama3_2/inference/1b_infer.yaml) • [Evaluation](/configs/recipes/llama3_2/evaluation/1b_eval.yaml) |
| Llama 3.2 3B | [FFT](/configs/recipes/llama3_2/sft/3b_full/train.yaml) • [LoRA](/configs/recipes/llama3_2/sft/3b_lora/train.yaml) • [QLoRA](/configs/recipes/llama3_2/sft/3b_qlora/train.yaml) • [Inference (vLLM)](/configs/recipes/llama3_2/inference/3b_vllm_infer.yaml) • [Inference (SGLang)](/configs/recipes/llama3_2/inference/3b_sglang_infer.yaml) • [Inference](/configs/recipes/llama3_2/inference/3b_infer.yaml) • [Evaluation](/configs/recipes/llama3_2/evaluation/3b_eval.yaml) |
| Llama 3.3 70B | [FFT](/configs/recipes/llama3_3/sft/70b_full/train.yaml) • [LoRA](/configs/recipes/llama3_3/sft/70b_lora/train.yaml) • [QLoRA](/configs/recipes/llama3_3/sft/70b_qlora/train.yaml) • [Inference (vLLM)](/configs/recipes/llama3_3/inference/70b_vllm_infer.yaml) • [Inference](/configs/recipes/llama3_3/inference/70b_infer.yaml) • [Evaluation](/configs/recipes/llama3_3/evaluation/70b_eval.yaml) |
| Llama 3.2 Vision 11B | [SFT](/configs/recipes/vision/llama3_2_vision/sft/11b_full/train.yaml) • [Inference (vLLM)](/configs/recipes/vision/llama3_2_vision/inference/11b_rvllm_infer.yaml) • [Inference (SGLang)](/configs/recipes/vision/llama3_2_vision/inference/11b_sglang_infer.yaml) • [Evaluation](/configs/recipes/vision/llama3_2_vision/evaluation/11b_eval.yaml) |

### 🦅 Falcon family

| Model | Example Configurations |
|-------|------------------------|
| [Falcon-H1](https://huggingface.co/collections/tiiuae/falcon-h1-6819f2795bc406da60fab8df) | [FFT](/configs/recipes/falcon_h1/sft/) • [Inference](/configs/recipes/falcon_h1/inference/) • [Evaluation](/configs/recipes/falcon_h1/evaluation/) |
| [Falcon-E (BitNet)](https://huggingface.co/collections/tiiuae/falcon-edge-series-6804fd13344d6d8a8fa71130) | [FFT](/configs/recipes/falcon_e/sft/) • [DPO](/configs/recipes/falcon_e/dpo/) • [Evaluation](/configs/recipes/falcon_e/evaluation/) |

### 🧠 gpt-oss Family

| Model | Example Configurations |
|-------|------------------------|
| gpt-oss 20B | [LoRA (single GPU)](/configs/recipes/gpt_oss/sft/20b_lora_single_gpu_train.yaml) • [LoRA (multi-GPU)](/configs/recipes/gpt_oss/sft/20b_lora_multi_gpu_train.yaml) • [Inference (vLLM)](/configs/recipes/gpt_oss/inference/20b_vllm_infer.yaml) • [Inference](/configs/recipes/gpt_oss/inference/20b_infer.yaml) |
| gpt-oss 120B | [LoRA (multi-GPU)](/configs/recipes/gpt_oss/sft/120b_lora_multi_gpu_train.yaml) • [Inference (vLLM)](/configs/recipes/gpt_oss/inference/120b_vllm_infer.yaml) • [Inference (Together AI)](/configs/recipes/gpt_oss/inference/120b_together_infer.yaml) • [Inference](/configs/recipes/gpt_oss/inference/120b_infer.yaml) |

### 🧩 GLM Family

| Model | Example Configurations |
|-------|------------------------|
| GLM-4.7 | [Inference (Fireworks)](/configs/recipes/glm4/inference/4p7_fireworks_infer.yaml) |
| GLM-4.5-Air | [Inference (GGUF)](/configs/recipes/glm4/inference/air_gguf_infer.yaml) • [Inference (GGUF, macOS)](/configs/recipes/glm4/inference/air_gguf_macos_infer.yaml) |
| GLM-4 9B Chat | [Inference (vLLM)](/configs/recipes/glm4/inference/9b_chat_vllm_infer.yaml) |

### 🦉 OLMo 3 Family

| Model | Example Configurations |
|-------|------------------------|
| OLMo 3 7B Instruct | [FFT](/configs/recipes/olmo3/sft/7b_full/train.yaml) • [Inference](/configs/recipes/olmo3/inference/7b_infer.yaml) • [Evaluation](/configs/recipes/olmo3/evaluation/7b/eval.yaml) |
| OLMo 3 32B Instruct | [LoRA](/configs/recipes/olmo3/sft/32b_lora/train.yaml) • [Inference](/configs/recipes/olmo3/inference/32b_infer.yaml) • [Evaluation](/configs/recipes/olmo3/evaluation/32b/eval.yaml) |

### 🎨 Vision Models

| Model | Example Configurations |
|-------|------------------------|
| Llama 3.2 Vision 11B | [SFT](/configs/recipes/vision/llama3_2_vision/sft/11b_full/train.yaml) • [LoRA](/configs/recipes/vision/llama3_2_vision/sft/11b_lora/train.yaml) • [Inference (vLLM)](/configs/recipes/vision/llama3_2_vision/inference/11b_rvllm_infer.yaml) • [Inference (SGLang)](/configs/recipes/vision/llama3_2_vision/inference/11b_sglang_infer.yaml) • [Evaluation](/configs/recipes/vision/llama3_2_vision/evaluation/11b_eval.yaml) |
| LLaVA 7B | [SFT](/configs/recipes/vision/llava_7b/sft/train.yaml) • [Inference (vLLM)](configs/recipes/vision/llava_7b/inference/vllm_infer.yaml) • [Inference](/configs/recipes/vision/llava_7b/inference/infer.yaml) |
| Phi3 Vision 4.2B | [SFT](/configs/recipes/vision/phi3/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/phi3/sft/lora/train.yaml) • [Inference (vLLM)](configs/recipes/vision/phi3/inference/vllm_infer.yaml) |
| Phi4 Vision 5.6B | [SFT](/configs/recipes/vision/phi4/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/phi4/sft/lora/train.yaml) • [Inference (vLLM)](configs/recipes/vision/phi4/inference/vllm_infer.yaml) • [Inference](/configs/recipes/vision/phi4/inference/infer.yaml) |
| Qwen2-VL 2B | [SFT](/configs/recipes/vision/qwen2_vl_2b/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/qwen2_vl_2b/sft/lora/train.yaml) • [Inference (vLLM)](configs/recipes/vision/qwen2_vl_2b/inference/vllm_infer.yaml) • [Inference (SGLang)](configs/recipes/vision/qwen2_vl_2b/inference/sglang_infer.yaml) • [Inference](configs/recipes/vision/qwen2_vl_2b/inference/infer.yaml) • [Evaluation](configs/recipes/vision/qwen2_vl_2b/evaluation/eval.yaml) |
| InternVL3 1B | [SFT](/configs/recipes/vision/internvl3/sft/full/train.yaml) |
| Molmo 7B-D | [SFT](/configs/recipes/vision/molmo/sft/molmo_d_full/train.yaml) |
| Molmo 7B-O | [SFT](/configs/recipes/vision/molmo/sft/molmo_o_full/train.yaml) • [GRPO](/configs/recipes/vision/molmo/grpo/train.yaml) |
| Qwen3-VL 2B | [Inference](/configs/recipes/vision/qwen3_vl_2b/inference/infer.yaml) |
| Qwen3-VL 4B | [Inference](/configs/recipes/vision/qwen3_vl_4b/inference/infer.yaml) |
| Qwen3-VL 8B | [Inference](/configs/recipes/vision/qwen3_vl_8b/inference/infer.yaml) |
| Qwen3-VL 30B A3B Instruct | [FFT](/configs/recipes/vision/qwen3_vl_30b_a3b/sft/30b_a3b_instruct_fft_train.yaml) • [LoRA](/configs/recipes/vision/qwen3_vl_30b_a3b/sft/30b_a3b_instruct_lora_train.yaml) |
| Qwen2.5-VL 3B | [SFT](/configs/recipes/vision/qwen2_5_vl_3b/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/qwen2_5_vl_3b/sft/lora/train.yaml) • [Inference (vLLM)](configs/recipes/vision/qwen2_5_vl_3b/inference/vllm_infer.yaml) • [Inference](configs/recipes/vision/qwen2_5_vl_3b/inference/infer.yaml) |
| SmolVLM-Instruct 2B | [SFT](/configs/recipes/vision/smolvlm/sft/full/train.yaml) • [LoRA](/configs/recipes/vision/smolvlm/sft/lora/train.yaml) |

### 🔍 Even more options

This section lists all the language models that can be used with Resurgo. Thanks to the integration with the [🤗 Transformers](https://github.com/huggingface/transformers) library, you can easily use any of these models for training, evaluation, or inference.

Models prefixed with a checkmark (✅) have been thoroughly tested and validated by the Resurgo community, with ready-to-use recipes available in the [configs/recipes](configs/recipes) directory.

<details>
<summary>📋 Click to see more supported models</summary>

#### Instruct Models

| Model | Size | Paper | HF Hub  | License  | Open [^1] |
|-------|------|-------|---------|----------|------|
| ✅ SmolLM-Instruct | 135M/360M/1.7B | [Blog](https://huggingface.co/blog/smollm) | [Hub](https://huggingface.co/HuggingFaceTB/SmolLM-135M-Instruct) | Apache 2.0 | ✅ |
| ✅ DeepSeek R1 Family | 1.5B/8B/32B/70B/671B | [Blog](https://api-docs.deepseek.com/news/news250120) | [Hub](https://huggingface.co/deepseek-ai/DeepSeek-R1) | MIT | ❌ |
| ✅ Llama 3.1 Instruct | 8B/70B/405B | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-3.1-70b-instruct) | [License](https://llama.meta.com/llama3/license/) | ❌  |
| ✅ Llama 3.2 Instruct | 1B/3B | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-3.2-3b-instruct) | [License](https://llama.meta.com/llama3/license/) | ❌  |
| ✅ Llama 3.3 Instruct | 70B | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-3.3-70b-instruct) | [License](https://llama.meta.com/llama3/license/) | ❌  |
| ✅ Phi-3.5-Instruct | 4B/14B | [Paper](https://arxiv.org/abs/2404.14219) | [Hub](https://huggingface.co/microsoft/Phi-3.5-mini-instruct) | [License](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct/blob/main/LICENSE) | ❌  |
| ✅ Qwen3 | 0.6B-32B | [Paper](https://arxiv.org/abs/2505.09388) | [Hub](https://huggingface.co/Qwen/Qwen3-32B) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| Qwen2.5-Instruct | 0.5B-70B | [Paper](https://arxiv.org/abs/2412.15115) | [Hub](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| OLMo 2 Instruct | 7B | [Paper](https://arxiv.org/abs/2501.00656) | [Hub](https://huggingface.co/allenai/OLMo-2-1124-7B) | Apache 2.0 | ✅ |
| ✅ OLMo 3 Instruct | 7B/32B | [Paper](https://arxiv.org/abs/2402.00838) | [Hub](https://huggingface.co/allenai/OLMo-3-7B-Instruct) | Apache 2.0 | ✅ |
| MPT-Instruct | 7B | [Blog](https://www.mosaicml.com/blog/mpt-7b) | [Hub](https://huggingface.co/mosaicml/mpt-7b-instruct) | Apache 2.0 | ✅ |
| Command R | 35B/104B | [Blog](https://cohere.com/blog/command-r7b) | [Hub](https://huggingface.co/CohereForAI/c4ai-command-r-plus) | [License](https://cohere.com/c4ai-cc-by-nc-license) | ❌ |
| Granite-3.1-Instruct | 2B/8B | [Paper](https://github.com/ibm-granite/granite-3.0-language-models/blob/main/paper.pdf) | [Hub](https://huggingface.co/ibm-granite/granite-3.1-8b-instruct) | Apache 2.0 | ❌ |
| Gemma 2 Instruct | 2B/9B | [Blog](https://ai.google.dev/gemma) | [Hub](https://huggingface.co/google/gemma-2-2b-it) | [License](https://ai.google.dev/gemma/terms) | ❌ |
| ✅ Gemma 4 Instruct | E2B/E4B/12B/26B A4B/31B | [Blog](https://ai.google.dev/gemma) | [Hub](https://huggingface.co/google/gemma-4-31B-it) | [License](https://ai.google.dev/gemma/terms) | ❌ |
| ✅ Qwen3.5 | 0.8B | [Blog](https://qwen.ai/research) | [Hub](https://huggingface.co/Qwen/Qwen3.5-0.8B) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌ |
| GLM-4.5-Air | 106B (Total) | [Blog](https://z.ai/blog/glm-4.5) | [Hub](https://huggingface.co/zai-org/GLM-4.5-Air) | MIT | ❌ |
| ✅ Gemma 3 Instruct | 4B/12B/27B | [Blog](https://ai.google.dev/gemma) | [Hub](https://huggingface.co/google/gemma-3-27b-it) | [License](https://ai.google.dev/gemma/terms) | ❌ |
| DBRX-Instruct | 130B MoE | [Blog](https://www.databricks.com/blog/introducing-dbrx-new-state-art-open-llm) | [Hub](https://huggingface.co/databricks/dbrx-instruct) | Apache 2.0 | ❌ |
| Falcon-Instruct | 7B/40B | [Paper](https://arxiv.org/abs/2306.01116) | [Hub](https://huggingface.co/tiiuae/falcon-7b-instruct) | Apache 2.0 | ❌  |
| ✅ Llama 4 Scout Instruct | 17B (Activated) 109B (Total) | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-4-Scout-17B-16E-Instruct) | [License](https://llama.meta.com/llama4/license/) | ❌  |
| ✅ Llama 4 Maverick Instruct | 17B (Activated) 400B (Total) | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-4-Maverick-17B-128E-Instruct) | [License](https://llama.meta.com/llama4/license/) | ❌  |

#### Vision-Language Models

| Model | Size | Paper | HF Hub | License | Open |
|-------|------|-------|---------|----------|------|
| ✅ Llama 3.2 Vision | 11B | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-3.2-11b-vision) | [License](https://llama.meta.com/llama3/license/) | ❌  |
| ✅ LLaVA-1.5 | 7B | [Paper](https://arxiv.org/abs/2310.03744) | [Hub](https://huggingface.co/llava-hf/llava-1.5-7b-hf) | [License](https://ai.meta.com/llama/license) | ❌ |
| ✅ Phi-3 Vision | 4.2B | [Paper](https://arxiv.org/abs/2404.14219) | [Hub](https://huggingface.co/microsoft/Phi-3-vision-128k-instruct) | [License](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct/blob/main/LICENSE) | ❌ |
| ✅ BLIP-2 | 3.6B | [Paper](https://arxiv.org/abs/2301.12597) | [Hub](https://huggingface.co/Salesforce/blip2-opt-2.7b) | MIT | ❌ |
| ✅ Qwen2-VL | 2B | [Blog](https://qwenlm.github.io/blog/qwen2-vl/) | [Hub](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| ✅ Qwen3-VL | 2B/4B/8B | [Blog](https://qwen.ai/blog?id=99f0335c4ad9ff6153e517418d48535ab6d8afef) | [Hub](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| ✅ SmolVLM-Instruct | 2B | [Blog](https://huggingface.co/blog/smolvlm) | [Hub](https://huggingface.co/HuggingFaceTB/SmolVLM-Instruct) | Apache 2.0 | ✅  |

#### Base Models

| Model | Size | Paper | HF Hub | License | Open |
|-------|------|-------|---------|----------|------|
| ✅ SmolLM2 | 135M/360M/1.7B | [Blog](https://huggingface.co/blog/smollm) | [Hub](https://huggingface.co/HuggingFaceTB/SmolLM2-135M) | Apache 2.0 | ✅ |
| ✅ Llama 3.2 | 1B/3B | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-3.2-3b) | [License](https://llama.meta.com/llama3/license/) | ❌  |
| ✅ Llama 3.1 | 8B/70B/405B | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-3.1-70b) | [License](https://llama.meta.com/llama3/license/) | ❌  |
| ✅ GPT-2 | 124M-1.5B | [Paper](https://arxiv.org/abs/2005.14165) | [Hub](https://huggingface.co/gpt2) | MIT | ✅ |
| DeepSeek V2 | 7B/13B | [Paper](https://arxiv.org/abs/2405.04434) | [Hub](https://huggingface.co/deepseek-ai/deepseek-llm-7b-v2) | [License](https://github.com/deepseek-ai/DeepSeek-LLM/blob/main/LICENSE-MODEL) | ❌ |
| Gemma2 | 2B/9B | [Blog](https://ai.google.dev/gemma) | [Hub](https://huggingface.co/google/gemma2-7b) | [License](https://ai.google.dev/gemma/terms) | ❌ |
| GPT-J | 6B | [Blog](https://www.eleuther.ai/artifacts/gpt-j) | [Hub](https://huggingface.co/EleutherAI/gpt-j-6b) | Apache 2.0 | ✅ |
| GPT-NeoX | 20B | [Paper](https://arxiv.org/abs/2204.06745) | [Hub](https://huggingface.co/EleutherAI/gpt-neox-20b) | Apache 2.0 | ✅ |
| Mistral | 7B | [Paper](https://arxiv.org/abs/2310.06825) | [Hub](https://huggingface.co/mistralai/Mistral-7B-v0.1) | Apache 2.0 | ❌  |
| Mixtral | 8x7B/8x22B | [Blog](https://mistral.ai/news/mixtral-of-experts/) | [Hub](https://huggingface.co/mistralai/Mixtral-8x7B-v0.1) | Apache 2.0 | ❌  |
| MPT | 7B | [Blog](https://www.mosaicml.com/blog/mpt-7b) | [Hub](https://huggingface.co/mosaicml/mpt-7b) | Apache 2.0 | ✅ |
| OLMo | 1B/7B | [Paper](https://arxiv.org/abs/2402.00838) | [Hub](https://huggingface.co/allenai/OLMo-7B-hf) | Apache 2.0 | ✅ |
| ✅ Llama 4 Scout | 17B (Activated) 109B (Total) | [Paper](https://arxiv.org/abs/2407.21783) | [Hub](https://huggingface.co/meta-llama/Llama-4-Scout-17B-16E) | [License](https://llama.meta.com/llama4/license/) | ❌  |

#### Reasoning Models

| Model | Size | Paper | HF Hub | License | Open |
|-------|------|-------|---------|----------|------|
| ✅ gpt-oss | 20B/120B | [Paper](https://arxiv.org/abs/2508.10925) | [Hub](https://huggingface.co/openai/gpt-oss-120b) | Apache 2.0 | ❌  |
| ✅ Qwen3 | 0.6B-32B | [Paper](https://arxiv.org/abs/2505.09388) | [Hub](https://huggingface.co/Qwen/Qwen3-32B) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| ✅ Qwen3-Next | 80B-A3B | [Blog](https://qwenlm.github.io/blog/qwen3/) | [Hub](https://huggingface.co/Qwen/Qwen3-Next-80B-A3B) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| Qwen QwQ | 32B | [Blog](https://qwenlm.github.io/blog/qwq-32b-preview/) | [Hub](https://huggingface.co/Qwen/QwQ-32B-Preview) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌ |

#### Code Models

| Model | Size | Paper | HF Hub | License | Open |
|-------|------|-------|---------|----------|------|
| ✅ Qwen2.5 Coder | 0.5B-32B | [Blog](https://qwenlm.github.io/blog/qwen2.5/) | [Hub](https://huggingface.co/Qwen/Qwen2.5-Coder-32B-Instruct) | [License](https://github.com/QwenLM/Qwen/blob/main/LICENSE) | ❌  |
| DeepSeek Coder | 1.3B-33B | [Paper](https://arxiv.org/abs/2401.02954) | [Hub](https://huggingface.co/deepseek-ai/deepseek-coder-7b-instruct) | [License](https://github.com/deepseek-ai/DeepSeek-LLM/blob/main/LICENSE-MODEL) | ❌  |
| StarCoder 2 | 3B/7B/15B | [Paper](https://arxiv.org/abs/2402.19173) | [Hub](https://huggingface.co/bigcode/starcoder2-15b) | [License](https://huggingface.co/spaces/bigcode/bigcode-model-license-agreement) | ✅ |

#### Math Models

| Model | Size | Paper | HF Hub | License | Open |
|-------|------|-------|---------|----------|------|
| DeepSeek Math | 7B | [Paper](https://arxiv.org/abs/2401.02954) | [Hub](https://huggingface.co/deepseek-ai/deepseek-math-7b-instruct) | [License](https://github.com/deepseek-ai/DeepSeek-LLM/blob/main/LICENSE-MODEL) | ❌  | |

</details>

## 📖 Documentation

To learn more about all the platform's capabilities, see the [Resurgo documentation](https://tanzil7890.github.io/resurgo-main/).

## 🤝 Join the Community

Resurgo is a community-first effort. Whether you are a developer, a researcher, or a non-technical user, all contributions are very welcome!

- To contribute to the `resurgo` repository, please check the [`CONTRIBUTING.md`](https://github.com/tanzil7890/resurgo-main/blob/main/CONTRIBUTING.md) for guidance on how to contribute to send your first Pull Request.

## 🙏 Acknowledgements

Resurgo makes use of [several libraries](https://tanzil7890.github.io/resurgo-main/about/acknowledgements.html) and tools from the open-source community. We would like to acknowledge and deeply thank the contributors of these projects! ✨ 🌟 💫

## 📝 Citation

If you find Resurgo useful in your research, please consider citing it:

```bibtex
@software{resurgo2026,
  author = {Resurgo Contributors},
  title = {Resurgo: an Open, End-to-end Platform for Building Large Foundation Models},
  year = {2026},
  url = {https://github.com/tanzil7890/resurgo-main}
}
```

## 📜 License

This project is licensed under the Apache License 2.0. See the [LICENSE](LICENSE) file for details.

[^1]: Open models are defined as models with fully open weights, training code, and data, and a permissive license. See [Open Source Definitions](https://opensource.org/ai) for more information.
