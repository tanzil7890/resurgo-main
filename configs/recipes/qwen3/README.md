# Qwen3

## Summary

Configs for Alibaba's Qwen3 model family. See the [blog post](https://qwenlm.github.io/blog/qwen3/) for more information. Models in this family include:

- Mixture of Experts
  - [Qwen/Qwen3-235B-A22B](https://huggingface.co/Qwen/Qwen3-235B-A22B)
  - [Qwen/Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B)
- Dense
  - [Qwen/Qwen3-32B](https://huggingface.co/Qwen/Qwen3-32B)
  - [Qwen/Qwen3-14B](https://huggingface.co/Qwen/Qwen3-14B)
  - [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B)
  - [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B)
  - [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B)
  - [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)

## Quickstart

1. Follow our [quickstart](https://tanzil7890.github.io/resurgo-main/get_started/quickstart.html) for installation.
2. (Optional) if you wish to kick off jobs on a remote cluster, follow our [job launcher setup guide](https://tanzil7890.github.io/resurgo-main/user_guides/launch/launch.html#setup).
3. Run your desired resurgo command (examples below)!
   - Note that installing the Resurgo repository is **not required** to run the commands. We fetch the latest Resurgo config remotely from GitHub thanks to the `resurgo://` prefix.
4. (Optional) If you with to do deeper experimentation, follow our [instructions](https://tanzil7890.github.io/resurgo-main/development/dev_setup.html) to clone the Resurgo repository locally.
   - Make sure to delete the `resurgo://` prefix when running Resurgo commands, to disable fetching the latest configs from GitHub!

## Example Commands

### Training

To launch Qwen3 30B A3B LoRA training locally:

```shell
resurgo train -c resurgo://configs/recipes/qwen3/sft/30b_a3b_lora/train.yaml
```

To launch Qwen3 30B A3B LoRA training on a remote GCP 4x A100 cluster:

```shell
resurgo launch up -c resurgo://configs/recipes/qwen3/sft/30b_a3b_lora/gcp_job.yaml --cluster qwen3-30b-a3b-lora
```

### Evaluation

To evaluate Qwen3 30B A3B locally:

```shell
resurgo evaluate -c resurgo://configs/recipes/qwen3/evaluation/30b_a3b_eval.yaml
```

To instead use the vLLM engine for inference during evaluation:

```shell
resurgo evaluate -c resurgo://configs/recipes/qwen3/evaluation/30b_a3b_eval.yaml --inference_engine VLLM
```

To evaluate Qwen3 30B A3B on a remote GCP 4x A100 cluster:

```shell
resurgo launch up -c resurgo://configs/recipes/qwen3/evaluation/30b_a3b_gcp_job.yaml --cluster qwen3-30b-a3b-eval
```

### Inference

To run interactive inference on Qwen3 30B A3B locally:

```shell
resurgo infer -i -c resurgo://configs/recipes/qwen3/inference/30b_a3b_infer.yaml
```

To instead use the vLLM engine for inference:

```shell
resurgo infer -i -c resurgo://configs/recipes/qwen3/inference/30b_a3b_infer.yaml --engine VLLM
```
