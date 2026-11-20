# Installation

This guide will help you install Resurgo OSS and its dependencies.

## Requirements

❗NOTE: Since PyTorch dropped support for Intel Macs, you cannot install Resurgo OSS on those machines. Consider running Resurgo OSS on free Colab GPU instances, using our {doc}`notebook tutorials </get_started/tutorials>`!

Before installing Resurgo, ensure you have the following:

- Python 3.9 or later
- pip (Python package installer)
- Git (if cloning the repository; required for steps 2 and 3)
- 10-20GB of disk space

We recommend using a virtual environment to install Resurgo OSS. You can find instructions for setting up a Conda environment in the {doc}`/development/dev_setup` guide.

## Installation Methods

You can install Resurgo OSS using one of the following methods:

### 1. Install from PyPI (Recommended)

To prevent dependency conflicts, let's start by creating a virtual environment. We'll use `venv` below, but you are welcome to use the environment manager of your choice ([conda](/development/dev_setup), [uvx](https://docs.astral.sh/uv/concepts/tools/), etc):

::::{tab-set}
:::{tab-item} Linux / MacOS

```{code-block} shell
python -m venv .env
source .env/bin/activate
```

:::

:::{tab-item} Windows

```{code-block} shell
python -m venv .env
.env/Scripts/activate
```

:::
::::

Once that's done, you're ready to install Resurgo OSS!

To install the latest stable version of Resurgo OSS, run:

```bash
uv pip install resurgo
```

Don't have uv? [Install it](https://docs.astral.sh/uv/getting-started/installation/) or use `pip` instead of `uv pip` in the commands below.

### 2. Install from Source

For the latest development version, you can install Resurgo OSS directly from the GitHub repository:

::::{tab-set}
:::{tab-item} SSH

```{code-block} shell
uv pip install git+ssh://git@github.com/tanzil7890/orbit-ai.git
```

:::

:::{tab-item} HTTPS

```{code-block} shell
uv pip install git+https://github.com/tanzil7890/orbit-ai.git
```

:::
::::

### 3. Clone and Install

If you want to contribute to Resurgo OSS or need the full source code, you can clone the repository and install it:

::::{tab-set}
:::{tab-item} SSH

```{code-block} shell
git clone git@github.com:tanzil7890/orbit-ai.git
cd orbit-ai
uv pip install -e ".[dev]"
```

:::

:::{tab-item} HTTPS

```{code-block} shell
git clone https://github.com/tanzil7890/orbit-ai.git
cd orbit-ai
uv pip install -e ".[dev]"
```

:::
::::

For more information on setting up your dev environment for contributing to Resurgo OSS , please
see our [dev setup guide](../development/dev_setup.md).

The `-e` flag installs the project in "editable" mode. This means that changes made to the source code will be immediately reflected in the installed package without needing to reinstall it. This is particularly helpful when you're actively developing features and want to test your changes quickly. It creates a link to the project's source code instead of copying the files, allowing you to modify the code and see the effects immediately in your Python environment.

### 4. Quick Install Script (Experimental)

Try Resurgo OSS without setting up a Python environment. This installs Resurgo OSS in an isolated environment:

```bash
curl -LsSf https://raw.githubusercontent.com/tanzil7890/orbit-ai/main/install.sh | bash
```

## Optional Dependencies

Resurgo OSS has several optional features that require additional dependencies:

- For GPU support:

  ```bash
  uv pip install "resurgo[gpu]"  # Only if you have an Nvidia or AMD GPU
  ```

- For development and testing:

  ```bash
  uv pip install "resurgo[dev]"
  ```

- For specific cloud providers:

  ```bash
  uv pip install "resurgo[aws]"     # For Amazon Web Services
  uv pip install "resurgo[azure]"   # For Microsoft Azure
  uv pip install "resurgo[gcp]"     # For Google Cloud Platform
  uv pip install "resurgo[lambda]"  # For Lambda Cloud
  uv pip install "resurgo[runpod]"  # For RunPod
  ```

  You can install multiple cloud dependencies by combining them, e.g.:

  ```bash
  uv pip install "resurgo[aws,azure,gcp]"
  ```

## Verifying the Installation

After installation, you can verify that Resurgo OSS is installed correctly by running:

```bash
resurgo --help
```

This should print the help message for Resurgo OSS.

### Using Docker

You can also use the resurgo docker images:

```bash
# Pull the latest image
docker pull ghcr.io/tanzil7890/orbit-ai:latest

# Run resurgo
docker run --gpus all -it --rm ghcr.io/tanzil7890/orbit-ai:latest resurgo --help
```

For comprehensive Docker usage, including volume mounting, training, evaluation, and inference examples, see the {doc}`Docker guide </user_guides/train/environments/docker>`.

## Troubleshooting

If you encounter any issues during installation, please check the [troubleshooting guide](/faq/troubleshooting.md).

If you're still having problems, please [open an issue](https://github.com/tanzil7890/orbit-ai/issues) on our GitHub repository.

## Next Steps

Now that you have Resurgo OSS installed, you can proceed to the [Quickstart Guide](quickstart.md) to begin using the library.
