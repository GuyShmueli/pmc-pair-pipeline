# PMC-PaIR dataset construction pipeline

[Dataset v2.0.1](https://doi.org/10.5281/zenodo.25866593) · [Construction software v1.1.1](https://doi.org/10.5281/zenodo.25869201) · [Retrieval software v1.1.0](https://doi.org/10.5281/zenodo.25869637)

PMC-PaIR (PubMed Central Patient Image Retrieval) is a benchmark for retrieving clinically similar medical images. Each positive pair links two images from different, citation-linked case reports. The images share an imaging modality, anatomical region and type of abnormality.

Version 2.0.1 contains **85,828 positive pairs** linking **86,623 images** from 55,862 articles, with one caption per image and 316,978 image-level label assignments.

To use the [benchmark split](#benchmark-split), [download and verify the dataset](#download-and-extraction). To annotate new reports, [run CHIPA](#running-chipa-on-new-inputs).

## Installation

From the repository root, use Bash and Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
```

### Quick start

Image filtering requires [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) with English language data. Once installed, try CHIPA offline. The example builds and checks five pairs using synthetic reports and saved responses, without an API key.

```bash
python examples/run_example.py
```

## Download and extraction

Download all **19 files** from [Zenodo](https://zenodo.org/records/25866593) into an empty directory. Allow about 18 GB including extraction.

Set `DATA` to that directory. The offline verifier checks the published checksums, archived images and captions, annotations, credits and split. It requires neither OCR nor an API key.

```bash
export DATA="$HOME/data/pmc-pair-2.0.1"
python -m pmc_pair verify-deposit --data-dir "$DATA" --expect-version 2.0.1 --split-file image_splits.json
```

Once the verifier reports `"passed": true`, optionally extract the four archives into the download directory. Start with no existing `images/` or `captions/` folders.

```bash
(
    set -eu
    cd "$DATA"
    test ! -e images && test ! -L images || exit 1
    test ! -e captions && test ! -L captions || exit 1
    for part in 001 002 003 004
    do
        python -m zipfile -e "images_captions_${part}.zip" .
    done
)
```

Each `images/<id>.jpg` has a UTF-8 caption at `captions/<id>.txt`. See the [deposit guide](docs/DEPOSIT.md) for the file inventory, earlier editions and archive reconstruction.

## Benchmark split

Use the released `article_disjoint_split.json`, identical to [image_splits.json](image_splits.json). No article or positive pair spans partitions.

| Partition | Images | Positive pairs | Articles |
|---|---:|---:|---:|
| Training | 70,312 | 69,981 | 45,199 |
| Validation | 8,233 | 8,020 | 5,418 |
| Test | 8,078 | 7,827 | 5,245 |

For retrieval, count direct partners as positives. Exclude the query itself and images linked to it only indirectly. Unlisted pairs are unlabeled.

The original training and evaluation use [dataset v1](https://doi.org/10.5281/zenodo.23439169) (8,096 test images). The fine-tuned weights remain on [retrieval release v1.0.3](https://github.com/GuyShmueli/pmc-pair-retrieval/releases/tag/v1.0.3).

The revised Recall@10 results were measured on [v2.0.0](https://doi.org/10.5281/zenodo.25449144), whose scientific inputs are identical to v2.0.1. To recompute them from saved per-query counts, run this command from the root of the **[retrieval v1.1.0 repository](https://github.com/GuyShmueli/pmc-pair-retrieval/blob/v1.1.0/README.md#manuscript-analyses)** with NumPy installed.

```bash
python -m pmc_pair_retrieval.validation
```

## How CHIPA works

CHIPA (Citation-guided Hierarchical Image-Pair Annotation) uses the text of citation-linked reports in four stages.

1. **Citation-intent analysis** identifies why one report cites the other.
2. **Question generation** produces comparative questions about imaging, disease processes and specific findings.
3. **Question answering** uses both case descriptions and the citation analysis to answer those questions.
4. **Image-pair proposal** uses the questions, answers and figure captions to select matching images and describe their shared features.

The [method guide](docs/METHOD.md) explains the [pipeline code](pmc_pair/) and [prompts](prompts/).

## Running CHIPA on new inputs

In the construction repository, copy [config.example.yaml](config.example.yaml) to `config.yaml`. Set `paths.pmc_patients` to your [input table](#inputs-and-outputs). Under `paths`, add `existing_split: null` to generate a new split. Use fresh work and release directories.

```bash
python -m pmc_pair run-all --config config.yaml
```

`run-all` prepares cases and figures without calling a model. It stops with exit code 3 when responses are missing. Review pending requests under `data/work/llm/`.

**Model requests incur charges.** Set `OPENAI_API_KEY` securely to submit a batch.

```bash
python -m pmc_pair llm citation-analysis --config config.yaml --submit-batch --allow-api-calls
# Run the next command after the batch finishes.
python -m pmc_pair llm citation-analysis --config config.yaml --collect-batch --allow-api-calls
```

Replace `citation-analysis` successively with `question-generation`, `answer-generation` and `pair-selection`. Collect each stage before submitting the next. Then build and check the export.

```bash
python -m pmc_pair run-all --config config.yaml --from finalize-pairs
python -m pmc_pair check --config config.yaml
```

New runs can produce different annotations. See [Annotation history](docs/HISTORY.md) for historical model settings, prompts and production details, and [Validation](validation/README.md) for statistical analyses.

## Inputs and outputs

| Workflow | Files and formats |
|---|---|
| New inputs | Provide a [PMC-Patients](THIRD_PARTY_NOTICES.md#pmc-patients) table (CSV, JSON or JSONL) with `patient_uid` and `similar_patients`. Articles and figures come from the PMC Cloud Service or a local mirror. |
| Construction | `data/work/` holds intermediate files. `data/release/` contains pairs, labels, citation records, a split, image archives and checksums. See [output formats](docs/OUTPUTS.md) and [curation](docs/CURATION.md) before redistribution. |
| Published dataset | `image_pairs.json` stores `pair_id`, `modality`, `anatomy` and `diagnosis`. Pair order does not indicate citation direction. `image_labels.jsonl` stores labels per image using the [taxonomy](label_taxonomy.json). |

## Citation and licensing

Cite the dataset and software versions you use, the accompanying paper and the relevant sources listed in [CITATION.cff](CITATION.cff).

The [MIT license](LICENSE) covers the software. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) covers the v2.0.1 collection, including images, captions, the split and taxonomy. Credit Guy Shmueli and Tom Hope. Follow [licensing and attribution](LICENSING.md) and `attribution.csv` for image and caption credits, preserve source notices and identify changes.

Courtesy of the U.S. National Library of Medicine. This fixed research snapshot does not reflect the most current or accurate NLM data. NLM, NIH and HHS do not endorse this dataset.
