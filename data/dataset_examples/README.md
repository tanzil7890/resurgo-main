## Supported Dataset Formats

1. **Resurgo Conversation Format**
   Resurgo natively supports the `conversation` format, used internally across SFT, Preference Tuning, and Vision-Language datasets. Each example consists of a JSON object with a list of messages, supporting both single and multi-turn conversations. Optionally, `metadata` can be included to provide additional details. The primary class for loading such datasets is `resurgo.datasets.TextSftJsonLinesDataset`.
   - A short example of a conversation-formatted dataset is shown [here](./resurgo_format.json), stored in a `json` file.
   - The same dataset can also be stored as a `jsonl` file – see [here](./resurgo_format.jsonl).

2. **Alpaca Format**
   The `alpaca instruction` format offers broader compatibility with existing libraries but lacks support for multi-turn conversations and per-example metadata.
   - A small dataset in `alpaca instruction` format is stored as a `json` file [here](./alpaca_format.json), and as a `jsonl` file [here](./alpaca_format.jsonl).

3. **Resurgo Conversation Format for Multi-modal (Vision-Language) Data**
   This is technically the same `conversation` format listed above. However for multi-modal applications we allow the underlying contained messages to include items (`ContentItem`) that correspond to images. The images can be in the form of an `Type.IMAGE_URL`, a local image file (`Type.IMAGE_PATH`), or raw image data (`Type.IMAGE_BINARY`).
   - A short example of a conversation-formatted dataset for vision-language data is shown [here](./vision_language_resurgo_format.jsonl), stored in a `jsonl` file.


## Example Usage

Below is an example of how to load and iterate over the supported dataset formats using `TextSftJsonLinesDataset` from the `resurgo.datasets` module.

```python
from pathlib import Path
from resurgo.datasets import TextSftJsonLinesDataset

# Iterate through different dataset formats and file types
for dataset_format in ["alpaca", "resurgo"]:
    for file_extension in ["json", "jsonl"]:
        example_dataset_path = Path(f"./{dataset_format}_format.{file_extension}")

        # Load the dataset
        dataset = TextSftJsonLinesDataset(dataset_path=example_dataset_path)

        # Iterate through the dataset and print conversations
        for i in range(len(dataset)):
            print(dataset.conversation(i))
```

## Example Usage for Multi-modal Data
```python
from resurgo.builders import build_processor, build_tokenizer
from resurgo.core.configs import ModelParams
from resurgo.datasets import VLJsonlinesDataset

model_name = "Qwen/Qwen2-VL-2B-Instruct"
tokenizer = build_tokenizer(ModelParams(model_name=model_name))
processor = build_processor(model_name, tokenizer, trust_remote_code=True)

# Load the dataset
dataset = VLJsonlinesDataset(dataset_path="./vision_language_resurgo_format.jsonl",
                             tokenizer=tokenizer,
                             processor=processor)

# Iterate through the dataset and print conversations
for i in range(len(dataset)):
   print(dataset.conversation(i))
```
