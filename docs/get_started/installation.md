# Installation

This guide will help you install Resurgo and its dependencies.

## Requirements

❗NOTE: Since PyTorch dropped support for Intel Macs, you cannot install Resurgo on those machines. Consider running Resurgo on free Colab GPU instances, using our {doc}`notebook tutorials </get_started/tutorials>`!

Before installing Resurgo, ensure you have the following:

- Python 3.10 to 3.14
- [uv](https://docs.astral.sh/uv/getting-started/installation/) or pip
- Git
- 10-20GB of disk space

We recommend using a virtual environment to install Resurgo. You can find instructions for setting up a Conda environment in the {doc}`/development/dev_setup` guide.

```{note}
Resurgo is not published on PyPI yet. Install it from the GitHub repository with one of the methods below. The repository is private for now, so you need read access to it; `git` and `uv` use your usual GitHub credentials (SSH key or credential helper).
```

## Installation Methods

To prevent dependency conflicts, start by creating a virtual environment. We use `venv` below, but you are welcome to use the environment manager of your choice ([conda](/development/dev_setup), [uv](https://docs.astral.sh/uv/), etc):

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

Don't have uv? [Install it](https://docs.astral.sh/uv/getting-started/installation/) or use `pip` instead of `uv pip` in the commands below.

### 1. Clone and Install (Recommended)

Cloning gives you the package, the ready-to-use recipes in `configs/`, the example data and the notebooks:

::::{tab-set}
:::{tab-item} SSH

```{code-block} shell
git clone git@github.com:tanzil7890/resurgo-main.git
cd resurgo-main
uv pip install -e .
```

:::

:::{tab-item} HTTPS

```{code-block} shell
git clone https://github.com/tanzil7890/resurgo-main.git
cd resurgo-main
uv pip install -e .
```

:::
::::

The `-e` flag installs the project in "editable" mode: changes to the source code take effect without reinstalling. To contribute, install the development extras with `uv pip install -e ".[dev]"` and follow the [dev setup guide](../development/dev_setup.md).

### 2. Install Directly from GitHub

To install the package without keeping a copy of the repository:

::::{tab-set}
:::{tab-item} SSH

```{code-block} shell
uv pip install git+ssh://git@github.com/tanzil7890/resurgo-main.git
```

:::

:::{tab-item} HTTPS

```{code-block} shell
uv pip install git+https://github.com/tanzil7890/resurgo-main.git
```

:::
::::

Recipes are fetched on demand with `resurgo fetch`, or referenced as `resurgo://configs/...`, which needs access to the repository.

## Optional Dependencies

Resurgo has several optional features that require additional dependencies. From a clone, add them in brackets after the path:

- For GPU support:

  ```bash
  uv pip install -e ".[gpu]"  # Only if you have an NVIDIA or AMD GPU
  ```

- For development and testing:

  ```bash
  uv pip install -e ".[dev]"
  ```

- For specific cloud providers:

  ```bash
  uv pip install -e ".[aws]"     # For Amazon Web Services
  uv pip install -e ".[azure]"   # For Microsoft Azure
  uv pip install -e ".[gcp]"     # For Google Cloud Platform
  uv pip install -e ".[lambda]"  # For Lambda Cloud
  uv pip install -e ".[runpod]"  # For RunPod
  ```

  You can combine several extras, e.g. `uv pip install -e ".[gpu,aws,gcp]"`.

When installing directly from GitHub, name the extras before the URL:

```bash
uv pip install "resurgo[gpu] @ git+https://github.com/tanzil7890/resurgo-main.git"
```

## Verifying the Installation

After installation, you can verify that Resurgo is installed correctly by running:

```bash
resurgo --help
```

This should print the help message for Resurgo.

### Using Docker

No Resurgo container image is published yet. The repository's `Dockerfile` and the `release_docker.yaml` workflow will publish images to `ghcr.io/tanzil7890/resurgo-main` once Resurgo is released on PyPI. Until then, install from source as described above. The {doc}`Docker guide </user_guides/train/environments/docker>` describes how the images will be used.

## Troubleshooting

If you encounter any issues during installation, please check the [troubleshooting guide](/faq/troubleshooting.md).

If you're still having problems, please [open an issue](https://github.com/tanzil7890/resurgo-main/issues) on our GitHub repository.

## Next Steps

Now that you have Resurgo installed, you can proceed to the [Quickstart Guide](quickstart.md) to begin using the library.
