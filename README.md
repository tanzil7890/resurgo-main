<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/_static/logo/header_readme_dark.svg">
    <img alt="Resurgo" src="docs/_static/logo/header_readme.svg" width="420">
  </picture>
</p>

<p align="center">
  <b>Prove an AI can do the work before it does the work.<br>Then keep it learning without forgetting.</b>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: Apache 2.0" src="https://img.shields.io/badge/license-Apache%202.0-101828.svg"></a>
  <img alt="Python 3.10 to 3.14" src="https://img.shields.io/badge/python-3.10%20%E2%80%93%203.14-101828.svg">
  <img alt="Status: beta" src="https://img.shields.io/badge/status-beta-FF5A1F.svg">
  <a href="https://github.com/astral-sh/ruff"><img alt="Ruff" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json"></a>
  <a href="https://github.com/pre-commit/pre-commit"><img alt="pre-commit" src="https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit"></a>
</p>

<p align="center">
  <a href="#-what-is-resurgo">What it is</a> ·
  <a href="#-install">Install</a> ·
  <a href="#-quick-start">Quick start</a> ·
  <a href="docs/user_guides/backtest.md">Backtesting guide</a> ·
  <a href="docs/index.md">Documentation</a> ·
  <a href="#-roadmap">Roadmap</a>
</p>

## 🐚 What is Resurgo?

Before a team hands work to an AI, it needs to know one thing: **can the AI do this job as well as the people who do it today?** Resurgo answers that with evidence, and then helps you build a model that passes.

Resurgo has two parts.

**1. Backtesting (experimental).** Resurgo turns work your team has already finished, such as insurance claims, support tickets or code reviews, into a frozen exam. Each task holds what the person saw, what they decided and, where it is known, what happened afterwards. Candidate models answer the same tasks, and graders compare their answers with the human decisions and the real outcomes. The exam is built so the score can be trusted:

- the model only sees what the person could see when they decided; later information is dropped;
- the exam is split by time, so models are tested on cases newer than anything they learned from;
- a sealed split is scored only for the final verdict, and every use of it is logged;
- duplicates of training cases and prompts that leak the answer are removed;
- identities are replaced by keyed pseudonyms, and e-mail addresses, card numbers and keys are redacted;
- exam files are read-only and hashed, so a changed exam fails to load.

**2. The model platform.** Everything needed to make a model pass that exam, in one consistent set of YAML configs and CLI commands:

- 🚀 Fine-tune models from 10M to 400B+ parameters: SFT, LoRA, QLoRA, DPO, GRPO and more
- 🛠️ Train tool-using agents: tool-calling SFT, executable tool environments (database, HTTP endpoint, lookup, simulated) and reinforcement learning over them with verl GRPO
- 🤖 Work with text and multimodal models (Llama, Gemma, Qwen, DeepSeek, GLM, Phi, OLMo and others)
- 🔄 Synthesize and curate training data, including multi-turn tool-use conversations, with LLM judges
- 📊 Evaluate on standard benchmarks and with multi-criteria rubric judges
- ⚡️ Run inference on 20 engines and APIs: vLLM, SGLang, llama.cpp, OpenAI, Anthropic, Gemini, Bedrock, Together, Fireworks and more
- 🌎 Launch the same job on your laptop, a Slurm or Kubernetes cluster, or AWS, Azure, GCP, Lambda, RunPod and Modal
- 🔌 Deploy models to dedicated endpoints with `resurgo deploy`, and drive Resurgo from Claude or Cursor with the `resurgo-mcp` MCP server

### Why "Resurgo"?

The mathematician Jacob Bernoulli asked for a logarithmic spiral on his tombstone, with the words *Eadem mutata resurgo*: "Though changed, I rise again the same." A logarithmic spiral grows without changing its shape. That is the goal for the models built here: learn new work and keep old skills.

The logo is that spiral, drawn as a nautilus shell. Each chamber is an exact scaled copy of the one before; the dark chambers are what the model already knows, and the newest chamber, in orange, is the task it is learning now.

## 🧭 Roadmap

| Area | Status |
|---|---|
| Model platform: train, evaluate, infer, judge, synthesize, tune, launch, deploy, MCP | ✅ Available (beta) |
| Backtesting: import and profile work records | ✅ Available (experimental) |
| Backtesting: build and inspect exams | ✅ Available (experimental) |
| Backtesting: graders (exact match, field match, reward function, judge, composite) and grader calibration | ✅ Available (experimental) |
| Backtesting: run candidates on an exam, and the backtest report | 🔜 Next |
| Backtesting: human baseline, tasks with tools, train-to-pass, forward test | 🗺️ Planned |
| Continual learning: learn from new work without forgetting | 🗺️ Planned |

The plans are in [BACKTEST_GUIDE.md](BACKTEST_GUIDE.md), [CONTINUAL_LEARNING_GUIDE.md](CONTINUAL_LEARNING_GUIDE.md) and [TWO_SPEED_LEARNING_GUIDE.md](TWO_SPEED_LEARNING_GUIDE.md).

## 📦 Install

Resurgo is not published on PyPI yet. Install it from this repository (Python 3.10 to 3.14):

```bash
git clone https://github.com/tanzil7890/resurgo-main.git
cd resurgo-main
uv pip install -e .            # CPU, or Apple Silicon
uv pip install -e ".[gpu]"     # with an NVIDIA or AMD GPU
```

Don't have uv? [Install it](https://docs.astral.sh/uv/getting-started/installation/) or use `pip`. To install without cloning, run `uv pip install git+https://github.com/tanzil7890/resurgo-main.git`. The repository is private for now, so both need read access to it. More options are in the [installation guide](docs/get_started/installation.md).

## 🚀 Quick start

### Train, evaluate and chat with a model

Every command takes a YAML config; [configs/recipes](configs/recipes) has ready-to-use ones.

```shell
# Fine-tune SmolLM-135M (runs on a laptop)
resurgo train -c configs/recipes/smollm/sft/135m/quickstart_train.yaml

# Evaluate it
resurgo evaluate -c configs/recipes/smollm/evaluation/135m/quickstart_eval.yaml

# Chat with it
resurgo infer -c configs/recipes/smollm/inference/135m_infer.yaml --interactive
```

See the guides for [training](docs/user_guides/train/train.md), [evaluation](docs/user_guides/evaluate/evaluate.md), [inference](docs/user_guides/infer/infer.md) and [LLM judges](docs/user_guides/judge/judge.md).

### Backtest on past work (experimental)

The repository includes a synthetic insurance-claims example: [a work spec](configs/examples/backtest_claims/work_spec.yaml), [the claims procedure](configs/examples/backtest_claims/claims_procedure.md) and [36 finished claims](data/dataset_examples/work_records_example.csv) with three planted data problems.

```shell
export RESURGO_ENABLE_EXPERIMENTAL_FEATURES=1
export RESURGO_PSEUDONYM_KEY="$(openssl rand -hex 32)"   # keep it the same for every import

# Import the records: timestamps to UTC, identities pseudonymized, sensitive text redacted
resurgo backtest records import -c configs/examples/backtest_claims/work_spec.yaml

# Check data quality; this finds the three planted problems
resurgo backtest records profile -c configs/examples/backtest_claims/work_spec.yaml

# Build a frozen exam and look at it
resurgo backtest exam build -c configs/examples/backtest_claims/work_spec.yaml --exam-id claims-2025
resurgo backtest exam show  -c configs/examples/backtest_claims/work_spec.yaml --exam-id claims-2025
```

Records and exams are written under `output/workspace/`, which git ignores. The [backtesting guide](docs/user_guides/backtest.md) explains work specs, exams and graders.

### Run jobs on a cloud

`resurgo launch` starts the same job on a cloud or cluster:

```shell
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml                          # GCP
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml --resources.cloud aws     # AWS
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml --resources.cloud azure   # Azure
resurgo launch up -c configs/recipes/smollm/sft/135m/quickstart_gcp_job.yaml --resources.cloud lambda  # Lambda
```

The job configs install Resurgo on the remote machine with `pip install resurgo`, which needs the PyPI release. Until then, run `export RESURGO_FORCE_EDITABLE_INSTALL=true` before `resurgo launch up`: the job then installs your local clone, which `working_dir: .` copies to the machine. See the [launch guide](docs/user_guides/launch/launch.md).

## 📓 Notebooks

| Notebook | What it covers |
|---|---|
| [A Tour](notebooks/Resurgo%20-%20A%20Tour.ipynb) | Training, evaluation, inference and job management in one pass |
| [Finetuning Tutorial](notebooks/Resurgo%20-%20Finetuning%20Tutorial.ipynb) | LoRA tuning end to end: data, training and evaluation |
| [Distill a Large Model](notebooks/Resurgo%20-%20Distill%20a%20Large%20Model.ipynb) | Distilling a large model into a smaller one |
| [Evaluation with Resurgo](notebooks/Resurgo%20-%20Evaluation%20with%20Resurgo.ipynb) | Evaluating models with the evaluation framework |
| [Running Jobs Remotely](notebooks/Resurgo%20-%20Running%20Jobs%20Remotely.ipynb) | Launching and monitoring jobs on AWS, Azure, GCP, Lambda and others |
| [Simple Judge](notebooks/Resurgo%20-%20Simple%20Judge.ipynb) | Filtering and curating training data with built-in judges |
| [OpenEnv GRPO with trl](notebooks/Resurgo%20-%20OpenEnv%20GRPO%20with%20trl.ipynb) | GRPO in an OpenEnv reinforcement-learning environment |
| [Vision Language Models](notebooks/Resurgo%20-%20Vision%20Language%20Models.ipynb) | Fine-tuning and inference with vision-language models |
| [Using vLLM Engine for Inference](notebooks/Resurgo%20-%20Using%20vLLM%20Engine%20for%20Inference.ipynb) | Fast local inference with vLLM |

All 18 notebooks are in [notebooks/](notebooks). They also open in Google Colab once you authorize Colab to read this private repository.

## 📚 Examples & Recipes

Ready-to-use configurations for popular models and training workflows. They are starting points, not a complete list of what works: see the supported [models](docs/resources/models/supported_models.md) and datasets for [supervised fine-tuning](docs/resources/datasets/sft_datasets.md), [pre-training](docs/resources/datasets/pretraining_datasets.md), [preference tuning](docs/resources/datasets/preference_datasets.md) and [vision-language fine-tuning](docs/resources/datasets/vl_sft_datasets.md).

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

Resurgo builds on [🤗 Transformers](https://github.com/huggingface/transformers), so the language models below, and most others on the Hugging Face Hub, can be used for training, evaluation or inference.

Models marked with a checkmark (✅) have ready-to-use recipes in the [configs/recipes](configs/recipes) directory.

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

The documentation lives in [docs/](docs) and is built with Sphinx:

```shell
uv pip install -e ".[docs]"
sphinx-build -M html docs docs/_build
python -m http.server 8000 --directory docs/_build/html   # then open http://localhost:8000
```

Good places to start: [quickstart](docs/get_started/quickstart.md), [core concepts](docs/get_started/core_concepts.md), [backtesting](docs/user_guides/backtest.md) and the [CLI reference](docs/cli/commands.md). Links in the docs and the CLI point to `tanzil7890.github.io/resurgo-main`, where the site is published once GitHub Pages is turned on for this repository.

## 🤝 Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before sending a change, and [AGENTS.md](AGENTS.md) if you work with a coding agent. Bugs and feature requests go to [GitHub issues](https://github.com/tanzil7890/resurgo-main/issues).

## 🙏 Acknowledgements

Resurgo began as a fork of [Oumi](https://github.com/oumi-ai/oumi), an open platform for building foundation models, and builds on its training, evaluation and inference stack. Files that came from Oumi keep their original copyright headers; [NOTICE](NOTICE) lists what changed. Resurgo also relies on [many other open-source libraries](docs/about/acknowledgements.md). Thank you to everyone who builds them.

## 📝 Citation

If you use Resurgo in your research, please cite it:

```bibtex
@software{resurgo2026,
  author = {{Resurgo contributors}},
  title = {Resurgo: Backtesting AI Workers on Past Work, and a Platform for Training Them},
  year = {2026},
  url = {https://github.com/tanzil7890/resurgo-main}
}
```

## 📜 License

Resurgo is licensed under the Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

[^1]: Open models are defined as models with fully open weights, training code, and data, and a permissive license. See [Open Source Definitions](https://opensource.org/ai) for more information.
