# gpt-oss

## Summary

Configs for OpenAI's gpt-oss model family. See the [blog post](https://huggingface.co/blog/welcome-openai-gpt-oss) for more information. The models in this family, both of which are MoE architectures, are:

- [openai/gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b): 21B total/3.6B active parameters
- [openai/gpt-oss-120b](https://huggingface.co/openai/gpt-oss-120b): 117B total/5.1B active parameters

## Quickstart

> **Note**: It is recommended to run these models on Hopper-family GPUs. We have tested on H100s with CUDA 12.8. The models can still run on other hardware, but you may need to deviate from our instructions below. See the blog above for more details.

1. Follow our [quickstart](https://tanzil7890.github.io/resurgo-main/get_started/quickstart.html) for installation.
2. As mentioned in the blog above, gpt-oss models require some of the latest versions of packages to run. Run the following command:

   ```bash
   uv pip install -U accelerate transformers kernels torchvision git+https://github.com/triton-lang/triton.git@main#subdirectory=python/triton_kernels
   ```

3. Run your desired resurgo command (examples below)!
   - Note that installing the Resurgo repository is **not required** to run the commands. We fetch the latest Resurgo config remotely from GitHub thanks to the `resurgo://` prefix.

## Example Commands

### Training

To fine-tune gpt-oss-20b with LoRA (multi-GPU):

```shell
resurgo distributed torchrun -m resurgo train -c resurgo://configs/recipes/gpt_oss/sft/20b_lora_multi_gpu_train.yaml
```

To fine-tune gpt-oss-120b with LoRA using FSDP (multi-GPU):

```shell
# Single node with multiple GPUs (e.g., 8x H100)
resurgo distributed torchrun -m resurgo train -c resurgo://configs/recipes/gpt_oss/sft/120b_lora_multi_gpu_train.yaml
```

### Inference

To run interactive inference on gpt-oss-120b locally:

```shell
resurgo infer -i -c resurgo://configs/recipes/gpt_oss/inference/120b_infer.yaml
```

To run interactive remote inference on gpt-oss-120b on Together AI:

```shell
resurgo infer -i -c resurgo://configs/recipes/gpt_oss/inference/120b_together_infer.yaml
```
