<div class="resurgo-hero-stats">
  <h1 class="resurgo-hero-title">Resurgo</h1>
  <p class="resurgo-hero-tagline">Train, evaluate and deploy AI models, end to end. Then prove they can do the work.</p>
  <div class="resurgo-stats-bar">
    <a href="about/license.html" class="resurgo-stat">
      <span class="resurgo-stat-value">Apache 2.0</span>
      <span class="resurgo-stat-label">License</span>
    </a>
    <span class="resurgo-stat-divider"></span>
    <a href="resources/recipes.html" class="resurgo-stat">
      <span class="resurgo-stat-value">350+</span>
      <span class="resurgo-stat-label">Recipes</span>
    </a>
    <span class="resurgo-stat-divider"></span>
    <a href="user_guides/infer/inference_engines.html" class="resurgo-stat">
      <span class="resurgo-stat-value">20</span>
      <span class="resurgo-stat-label">Inference engines</span>
    </a>
  </div>
  <a href="get_started/quickstart.html" class="resurgo-hero-cta">Get Started →</a>
</div>

## What is Resurgo?

Resurgo is an open-source platform for the whole life of a foundation model: preparing data, training, evaluating, serving and deploying it. Whether you fine-tune a small model on one GPU or train a 405B model across a cluster, every workflow is a YAML config that runs the same on a laptop, a cluster or a cloud.

**What you can do with it**

- **Train**: SFT, LoRA, QLoRA, DPO, GRPO, pre-training and distillation, with FSDP, DeepSpeed and DDP; tool-using agents trained with reinforcement learning over executable tool environments
- **Evaluate**: standard benchmarks, custom evaluations and multi-criteria LLM judges
- **Create data**: synthesize and curate training data, including multi-turn tool-use conversations
- **Serve**: inference on 20 engines and APIs, from vLLM and llama.cpp locally to OpenAI and Anthropic remotely
- **Run anywhere**: launch jobs on your machine, Slurm, Kubernetes or major clouds, deploy models to dedicated endpoints, and drive it all from an MCP client

**Who is it for?**

- **ML engineers** who need reliable training pipelines and deployment options
- **Researchers** experimenting with training methods, architectures or datasets
- **Teams** who want one workflow from local development to cloud-scale training

**New and experimental: backtesting.** Resurgo is adding a way to check, with evidence, whether a model can do a specific job as well as the people who do it today. It turns work a team has already finished into a frozen exam and grades a model's answers against the human decisions and the real outcomes. Importing records, building exams and grading are built; running models on an exam and the report come next. See {doc}`user_guides/backtest`.

**Why "Resurgo"?** The mathematician Jacob Bernoulli asked for a logarithmic spiral on his tombstone, with the words *Eadem mutata resurgo*: "Though changed, I rise again the same." A logarithmic spiral grows without changing its shape. That is the long-term goal for models built with Resurgo: learn new work and keep old skills. The logo is that spiral, drawn as a nautilus shell; the newest chamber, in orange, is the task being learned.

```{toctree}
:maxdepth: 2
:hidden:
:caption: Getting Started

Home <self>
get_started/quickstart
get_started/installation
get_started/core_concepts
get_started/tutorials
```

```{toctree}
:maxdepth: 2
:hidden:
:caption: User Guides

user_guides/train/train
user_guides/infer/infer
user_guides/deploy
user_guides/evaluate/evaluate
user_guides/analyze/analyze
user_guides/judge/judge
user_guides/backtest
user_guides/launch/launch
user_guides/synth
user_guides/tune
user_guides/quantization
user_guides/customization
user_guides/mcp
```

```{toctree}
:maxdepth: 2
:hidden:
:caption: Resources

resources/models/models
resources/datasets/datasets
resources/recipes

```

```{toctree}
:maxdepth: 2
:hidden:
:caption: Reference

API Reference <api/resurgo>
CLI Reference <cli/commands>
```

```{toctree}
:maxdepth: 1
:hidden:
:caption: FAQ

faq/troubleshooting
faq/oom
```

```{toctree}
:maxdepth: 1
:hidden:
:caption: Development

development/dev_setup
development/contributing
development/code_of_conduct
development/style_guide
development/docs_guide
```

```{toctree}
:maxdepth: 1
:hidden:
:caption: About

about/acknowledgements
about/license
about/citations
about/telemetry
```

## Quick Start

**Prerequisites:** Python 3.10 to 3.14 and [uv](https://docs.astral.sh/uv/getting-started/installation/) (or pip). A GPU is recommended for larger models; small models such as SmolLM-135M run on a CPU.

Resurgo is not published on PyPI yet, so install it from the repository:

```bash
git clone https://github.com/tanzil7890/resurgo-main.git
cd resurgo-main
uv pip install -e .          # add [gpu] on a machine with an NVIDIA GPU

# Train a small model
resurgo train -c configs/recipes/smollm/sft/135m/quickstart_train.yaml

# Chat with it
resurgo infer -c configs/recipes/smollm/inference/135m_infer.yaml --interactive
```

To try the experimental backtesting on the synthetic insurance-claims example:

```bash
export RESURGO_ENABLE_EXPERIMENTAL_FEATURES=1
export RESURGO_PSEUDONYM_KEY="$(openssl rand -hex 32)"
resurgo backtest records import -c configs/examples/backtest_claims/work_spec.yaml
resurgo backtest records profile -c configs/examples/backtest_claims/work_spec.yaml
resurgo backtest exam build -c configs/examples/backtest_claims/work_spec.yaml --exam-id claims-2025
```

For virtual environments, extras and cloud setup, see the {doc}`installation guide <get_started/installation>`.

## What will you build?

The workflows below cover training, evaluation, inference, data synthesis, hyperparameter tuning, cloud jobs and the experimental backtesting. All of them are driven by YAML configs that work the same on your laptop or a multi-node cluster.

::::{grid} 1 2 3 3
:gutter: 2


:::{grid-item-card} Fine-tune a model on my data
:link: user_guides/train/train
:link-type: doc

Start with a pre-trained model and customize it for your task using SFT, LoRA, DPO, GRPO, and more.
:::

:::{grid-item-card} Evaluate my model's performance
:link: user_guides/evaluate/evaluate
:link-type: doc

Run benchmarks and compare against baselines using standard evaluation suites and LLM judges.
:::

:::{grid-item-card} Deploy a model for inference
:link: user_guides/infer/infer
:link-type: doc

Run inference anywhere—vLLM and llama.cpp locally, or OpenAI and Anthropic remotely—with a unified interface.
:::

:::{grid-item-card} Generate synthetic training data
:link: user_guides/synth
:link-type: doc

Create high-quality training data with LLM-powered synthesis pipelines.
:::

:::{grid-item-card} Optimize my hyperparameters
:link: user_guides/tune
:link-type: doc

Find the best learning rate, batch size, and other settings automatically using bayesian optimization.
:::

:::{grid-item-card} Run training on cloud GPUs
:link: user_guides/launch/launch
:link-type: doc

Launch jobs on AWS, GCP, Azure, or Lambda Labs with a single command.
:::

:::{grid-item-card} Backtest a model on past work (experimental)
:link: user_guides/backtest
:link-type: doc

Turn finished cases into a frozen exam and grade models against the human decisions and the real outcomes.
:::

::::

## Hands-on Notebooks

Explore the most common Resurgo workflows hands-on. These notebooks open in Google Colab; while the repository is private, Colab asks you to authorize GitHub access first. Try "A Tour" for a high-level overview, or dive straight into a specific topic.

::::{grid} 1 2 3 3
:gutter: 2
:class-container: notebooks-grid

:::{grid-item-card} Getting Started: A Tour
:link: https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo%20-%20A%20Tour.ipynb
:link-type: url

Quick tour of core features: training, evaluation, inference, and job management
:::

:::{grid-item-card} Model Finetuning Guide
:link: https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo%20-%20Finetuning%20Tutorial.ipynb
:link-type: url

End-to-end guide to LoRA tuning with data prep, training, and evaluation
:::

:::{grid-item-card} Model Distillation
:link: https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo%20-%20Distill%20a%20Large%20Model.ipynb
:link-type: url

Guide to distilling large models into smaller, efficient ones
:::

:::{grid-item-card} Model Evaluation
:link: https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo%20-%20Evaluation%20with%20Resurgo.ipynb
:link-type: url

Comprehensive model evaluation using Resurgo's evaluation framework
:::

:::{grid-item-card} Remote Training
:link: https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo%20-%20Running%20Jobs%20Remotely.ipynb
:link-type: url

Launch and monitor training jobs on cloud platforms (AWS, Azure, GCP, Lambda)
:::

:::{grid-item-card} LLM-as-a-Judge
:link: https://colab.research.google.com/github/tanzil7890/resurgo-main/blob/main/notebooks/Resurgo%20-%20Simple%20Judge.ipynb
:link-type: url

Filter and curate training data with built-in judges
:::

::::

## Support and contributing

- Check the {doc}`FAQ <faq/troubleshooting>` for common questions and troubleshooting.
- Open an issue on [GitHub](https://github.com/tanzil7890/resurgo-main/issues) for bug reports or feature requests.
- Read [`CONTRIBUTING.md`](https://github.com/tanzil7890/resurgo-main/blob/main/CONTRIBUTING.md) before sending a change.

Resurgo is licensed under Apache 2.0. See {doc}`about/acknowledgements` for the open-source projects it builds on.

```{raw} html
<script>
document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('.notebooks-grid a').forEach(function(link) {
    link.setAttribute('target', '_blank');
    link.setAttribute('rel', 'noopener noreferrer');
  });
});
</script>
```
