# PMC-PaIR dataset construction pipeline

[PMC-PaIR 2.0.1](https://doi.org/10.5281/zenodo.25866593) contains **85,828 clinically similar image pairs** linking **86,623 images and their captions** from 55,862 PubMed Central articles. It includes 316,978 image-level label assignments. Both retrieval tasks use the same [article-disjoint partitions](#benchmark-split).

Version 2.0.1 clarifies the collection licence and attribution instructions. The images, captions, annotations, credit tables and benchmark partitions are identical to [version 2.0.0](https://doi.org/10.5281/zenodo.25449144), used for the revised retrieval experiment.

In version 2.0.0, we updated licensing and attribution information, corrected citation links and addressed cross-partition image duplication while preserving the original partition assignments of retained images.

* **Using the dataset** — [Download and extract the files](#download-and-extraction), [verify the release or rebuild its archives](docs/DEPOSIT.md) and [check the source credits](LICENSING.md). These steps run offline once the files and dependencies are available. They require no model calls or API key.
* **Understanding the revision** — [Post-annotation curation](docs/CURATION.md) explains how we selected the final pairs, checked image reuse, updated labels and replaced citation passages with references. The [original dataset](https://doi.org/10.5281/zenodo.23439169) and its retrieval measurements refer to a different population. See the [v1 licensing note](LICENSING.md#historical-data) before reusing earlier files.
* **Constructing a new dataset** — [CHIPA](docs/METHOD.md) uses citation links, case descriptions and figure captions to propose image pairs. A new annotation run will have its own outputs. The curation and source review that produced version 2.0.0 are separate steps.

* **Checking the reported annotation runs** — [Production settings and prompt provenance](docs/HISTORY.md) separates the historical templates, primary requests and retries from the reusable code. [Validation](validation/README.md) covers selected aggregate analyses.

## Version compatibility

| Dataset | Construction software | Retrieval software | Use |
|---|---|---|---|
| [v1](https://doi.org/10.5281/zenodo.23439169) | [1.0.2](https://doi.org/10.5281/zenodo.24401132) or 1.1.1 legacy verifier | [1.0.3](https://doi.org/10.5281/zenodo.24305019) or 1.1.0 root | 86,144 annotated pairs and 8,096 historical test queries |
| [2.0.0](https://doi.org/10.5281/zenodo.25449144) | 1.1.0 or 1.1.1 | 1.1.0 in `revised/` | 85,828 pairs and 8,078 test queries |
| [2.0.1](https://doi.org/10.5281/zenodo.25866593) | 1.1.1 | 1.1.0 in `revised/` | Same scientific inputs, distinct release checksums |

The software and data have independent versions. For reproducibility, cite each version used. Use `--expect-version 1` for legacy verification and the original v1 split if supplying one. The split in this checkout belongs to the revised dataset.

## Download and extraction

Courtesy of the U.S. National Library of Medicine. This fixed research snapshot does not reflect the most current or accurate NLM data. NLM, NIH and HHS do not endorse this dataset. See the [NLM terms and conditions](https://www.nlm.nih.gov/databases/download/terms_and_conditions.html).

Download all 19 files from [Zenodo 2.0.1](https://doi.org/10.5281/zenodo.25866593) into an empty directory. Keep `SHA256SUMS.txt` with the 18 files it lists, including `README.txt` and `LICENSE.md`. For the earlier [2.0.0 edition](https://doi.org/10.5281/zenodo.25449144) the [pinned Hugging Face revision](https://huggingface.co/datasets/dhtandguy21/PMC-PaIR/tree/c490063430e6841d58ae0c4c5a5bf68e164035e7) is another source. Keep the model card, Git metadata and caches outside the download directory. Use the [checksum and command for that edition](docs/DEPOSIT.md#edition-checks).

Set `DATA` to the download directory. This example uses GNU `sha256sum` to check the published checksum list, then every payload file, before extracting all four archives. Allow about 18 GB for the download and extracted files together.

```bash
export DATA=/absolute/path/to/pmc-pair-2.0.1
(
    set -eu
    cd "$DATA"
    echo "1f4f27e32e0a204877221315b4a42069c45704a8430f1d0e8a8f352311858b1d  SHA256SUMS.txt" | sha256sum -c -
    sha256sum -c SHA256SUMS.txt
    test ! -e images && test ! -L images || exit 1
    test ! -e captions && test ! -L captions || exit 1
    for shard in 001 002 003 004
    do
        python -m zipfile -e "images_captions_${shard}.zip" .
    done
)
```

Keep the metadata at the same level as `images/` and `captions/`. Each ID has one JPEG and one UTF-8 caption. The revised format requires no historical files, withheld lists or extra eligibility filters. The case references identify citing and cited publications. They contain no citation passages. The order of `pair_id` is independent of citation direction.

Use a revision of the [retrieval repository](https://github.com/GuyShmueli/pmc-pair-retrieval) that explicitly supports this dataset version. Earlier loaders, model weights and reported scores refer to the historical release.

## Installation

Use Python 3.10 or newer. The image filtering stage of CHIPA also needs [Tesseract OCR](https://github.com/tesseract-ocr/tesseract). You can verify the dataset and repackage the files without running OCR.

Run the following commands in the repository folder.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                         # pinned dependency versions
pip install -e . --no-deps                              # editable: default paths point into the repository
# Tesseract: apt install tesseract-ocr | brew install tesseract | conda install -c conda-forge tesseract
```

Alternatively `conda env create -f environment.yml` (includes Tesseract), then
`conda activate pmc-pair` and `pip install -e . --no-deps`.

## Checking or repackaging a deposit

From this repository, run the CPU verifier on the complete download.

```bash
python -m pmc_pair verify-deposit --data-dir "$DATA" --expect-version 2.0.1 --split-file image_splits.json
```

This reads the embedded assignments and archived bytes, checks all references, recomputes labels and compares the provided split. See [the packaging and verification guide](docs/DEPOSIT.md) for the offline repacking command. A separate compatibility path supports the historical v1 layout.

## Quick start: synthetic example (offline, under a minute, no API key)

```bash
python examples/run_example.py      # builds examples/data/, runs every step, checks the release
python -m pytest                    # test suite; optional released-pairs check described below
```

The example uses invented articles (fake ids `PMC990000xx`), a local folder in the layout
of the PMC Cloud Service, the PMC-PaIR label taxonomy and ready-made model responses. It passes
through every filter: 11 candidate case pairs → 7 with a confirmed citation → 5
annotation-ready (model stages) → 5 image pairs.

## Running CHIPA on new inputs

We obtained the original annotations in separate production steps. This implementation automates the [CHIPA construction workflow](docs/METHOD.md) (Citation-guided Hierarchical Image-Pair Annotation). Starting from PMC-Patients citation links, language models use case descriptions, citation evidence and captions as text inputs. They propose pairs sharing a modality, anatomical region and pathology family.

```
select-cases → download → extract-figures → filter-images → prepare-pairs
  → llm (annotation-ready pairs): citation-analysis → question-generation
       → answer-generation → pair-selection
  → finalize-pairs → label-images → split → export (+ checks)
```

The resulting [construction export](docs/OUTPUTS.md) precedes [post-annotation review](docs/CURATION.md). To check the published data directly, use [the release utilities](#checking-or-repackaging-a-deposit).

Copy the configuration and set `paths.pmc_patients` ([locations](#inputs-and-outputs)). For a
run on your own data, also set `paths.existing_split: null`: the default names the benchmark
split, which fits only the released pairs.

```bash
cp config.example.yaml config.yaml          # then edit config.yaml as described above
python -m pmc_pair select-cases    --config config.yaml
python -m pmc_pair download        --config config.yaml   # resumable; reads the PMC Cloud Service
python -m pmc_pair extract-figures --config config.yaml
python -m pmc_pair filter-images   --config config.yaml   # resumable; CPU-heavy (scripts/slurm_job.sh)
python -m pmc_pair prepare-pairs   --config config.yaml
python -m pmc_pair status          --config config.yaml   # counts of the steps through split
```

**Language-model stages** (OpenAI Responses API; models and reasoning efforts in
`config.yaml`, prompts in [`prompts/`](prompts/)). They are paid, so nothing is sent unless
`--allow-api-calls` is given and `OPENAI_API_KEY` is set.

```bash
# Supply credentials securely only for an explicitly authorized annotation run.
python -m pmc_pair llm citation-analysis --config config.yaml          # dry run: writes request files, sends nothing
python -m pmc_pair llm citation-analysis --config config.yaml --limit 20 --sync --allow-api-calls   # small trial
python -m pmc_pair llm citation-analysis --config config.yaml --submit-batch --allow-api-calls     # Batch API
python -m pmc_pair llm citation-analysis --config config.yaml --collect-batch --allow-api-calls    # later; repeat until done
# then the same for question-generation, answer-generation and pair-selection
python -m pmc_pair run-all --config config.yaml --from finalize-pairs      # validation, labels, split, export
```

- **Alignment.** Each request has a stable id `<stage>:<case_pair_id>`, used as the Batch
  `custom_id`; responses are matched by id, never by line order.
- **Cache and resume.** Responses are stored in `<work_dir>/llm/<stage>/responses.jsonl` with a
  hash of the full request. A response is reused only for an identical request, so
  re-running is free and changing a prompt, model or input invalidates exactly the
  affected requests; `finalize-pairs` and `export` refuse outputs that no longer match.
  Downloads and image screening also resume after interruption.
- **Re-using outputs.** `--import-batch-output FILE --request-file FILE` imports a
  downloaded Batch output of this pipeline. `--import-responses FILE` attaches
  `{"request_id", "output_text"}` lines to the current requests *without* checking how they
  were produced (the example uses it); such responses are counted as "import" in
  `MANIFEST.json`.
- **Repeat runs can differ.** Model outputs are not deterministic and model snapshots
  change, so a repeat run can produce different annotations. Rebuilding a run exactly requires
  its archived response cache or Batch files and the matching pipeline version, dependencies,
  inputs and configuration.
- `run-all` runs every step from cached responses only and stops, with instructions, when
  responses are missing. It never calls the API. Exit codes: 0 done, 3 model responses
  still missing (`run-all` and `llm`), 1 error.

## Repairing pair-selection responses

`finalize-pairs` first uses the standard JSON parser. If parsing fails, the code extracts
one array from surrounding text and attempts local syntax repair with the pinned
`json-repair==0.64.0` dependency in strict mode. Valid JSON of the wrong structure, competing
arrays and ambiguous malformed input are rejected. Repair does not call an API or supply
missing clinical content. Repaired responses pass the same proposal checks as responses
parsed directly. Raw cached responses stay unchanged, and every attempt is recorded in
`<work_dir>/image_pairs/response_repairs.jsonl`. See [`docs/METHOD.md`](docs/METHOD.md) and
[`docs/OUTPUTS.md`](docs/OUTPUTS.md) for the rules and the recorded evidence.

## Inputs and outputs

Inputs: a PMC-Patients table regenerated with the PMC-Patients code (locations at the end of
this section), the PMC Open Access articles (downloaded), the label taxonomy
(`label_taxonomy.json` in this repository, also released with the dataset) and the benchmark
split (`image_splits.json` in this code repository, see Benchmark split). A pipeline run writes
per-step files to `paths.work_dir` and a release to `paths.release_dir` (defaults `data/work`
and `data/release`; file names in `release.file_names`):

| Intermediate construction export | Content |
|---|---|
| `image_pairs.json` | image pairs with shared modality, anatomy, diagnosis and both captions |
| `image_labels.jsonl` | modality / anatomy / diagnosis labels per image |
| `label_taxonomy.json` | vocabulary and mapping rules (the file of this repository) |
| `case_pair_citations.json` | citation passages and citation analyses of the annotation-ready case pairs |
| `image_splits.json` | train / val / test per image (article-disjoint; see Benchmark split) |
| `images_part_NNN.zip` | the image files |
| `MANIFEST.json`, `CHECKS.json` | checksums, settings and statistics; check results |

Formats: [`docs/OUTPUTS.md`](docs/OUTPUTS.md). Label taxonomy and mapping: [`docs/LABEL_RULES.md`](docs/LABEL_RULES.md).
The unified deposit has four-field pairs, separate archived captions and images, image labels, the fixed split, attribution and reference tables. The deposit omits historical citation passages and intermediate annotation text. The construction export is a separate intermediate format. Apply the documented selection, rights and attribution decisions before distributing any output.

The PMC Open Access Subset is described by the [National Library of Medicine](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/). Cite [Zhao et al. (2023)](https://doi.org/10.1038/s41597-023-02814-8) and [the PMC-Patients collection](https://doi.org/10.6084/m9.figshare.c.6723465) when using this workflow.

PMC-Patients is published at the locations below. Each states its own terms (read on 5 November
2026), and this repository makes no statement about which of them applies to any use of
PMC-Patients.

| Content | Location | What the location states |
|---|---|---|
| Article | [Zhao et al., *Scientific Data* 10, 909, 2023](https://doi.org/10.1038/s41597-023-02814-8) | Article page: CC BY 4.0 |
| Construction code | [zhao-zy15/PMC-Patients](https://github.com/zhao-zy15/PMC-Patients), `code/PMC-Patients_collection/` | `LICENSE` file: CC BY-NC-SA 4.0. README: "PMC-Patients dataset is released under CC BY-NC-SA 4.0 License." |
| Data | [Hugging Face](https://huggingface.co/datasets/zhengyun21/PMC-Patients): `PMC-Patients.csv`, `PMC-Patients-V2.json` | Dataset card: CC BY-NC-SA 4.0 |
| Data | [Figshare](https://figshare.com/collections/PMC-Patients/6723465) | Record metadata: CC BY 4.0 |

`PMC-Patients.csv` has the two columns that this pipeline reads. The README of the construction
code starts from PMC Open Access bulk files on the PMC FTP site, which NCBI removed in August 2026
([`docs/METHOD.md`](docs/METHOD.md#references), R3).

## Benchmark split

`image_splits.json` is the subset of the historical map for the retained IDs. Its SHA-256 is `921c3ec57fc5f1ab550d896c6f700fb96447b91f585eb8b7b44965114992e629`. It is byte-identical to `article_disjoint_split.json` in the 2.0.0 and 2.0.1 downloads. Article and pair boundaries are preserved. The current graph yields 13,312 article groups if reconstructed. Repeating the original seed on this smaller graph would change assignments.

| Partition | Images | Positive pairs | Parent articles |
|---|---:|---:|---:|
| Train | 70,312 | 69,981 | 45,199 |
| Validation | 8,233 | 8,020 | 5,418 |
| Test | 8,078 | 7,827 | 5,245 |
| Total | 86,623 | 85,828 | 55,862 |

Run `python scripts/generate_splits.py --pairs "$DATA/image_pairs.json"` to verify the packaged map. This standard-library check compares ordered pair IDs and the frozen map, verifies image coverage and tests article and pair boundaries. For a separate custom split use `--expected none` with your chosen seed and fractions.

## Checks

For files downloaded from Zenodo, use `verify-deposit` as described above and in
[`docs/DEPOSIT.md`](docs/DEPOSIT.md). The following checks apply to the output of a pipeline
run.

`export` writes the release to `<release_dir>.incomplete` and moves it into place only if
all checks pass; `python -m pmc_pair check --config config.yaml` repeats them. They cover
misaligned records (captions vs. `pair_id`, citation record for every pair), invalid or
duplicate pairs, labels outside the vocabulary or different from labels recomputed from pairs,
captions and taxonomy, splits that miss images, separate the images of a pair or of a source article, or
differ from the pinned assignments or the applicable custom split, missing image files, and files that
differ from the SHA-256 recorded in `MANIFEST.json`.

The tests cover the example run, the scope of each model stage, batch handling with a fake
client, cache and stale-output rules, the repair of malformed responses, the label examples
in `tests/label_examples.json`, the article-disjoint split, the deposit checks and
repackaging, and that the checks detect deliberately corrupted releases. An optional test
checks released pairs against retained assignments. It runs only when
`PMC_PAIR_RELEASE_PAIRS` is set to a release's `image_pairs.json`.

## Checks specific to the unified population

The verifier checks all 173,246 ZIP members, all labels and all endpoints. It requires the published checksum list, complete credit tables and reference-only citations. It rejects unsupported item terms, missing captions and source articles that cross partitions. These technical checks cannot establish clinical validity or ownership. See [the credit and licensing guide](LICENSING.md).

## Repository layout

```
pmc_pair/        pipeline code (one module per step; cli.py lists the steps)
prompts/         prompts of the four model stages of this pipeline
historical/      production templates, redacted examples and aggregate run records
validation/      analysis scripts and aggregate validation results
label_taxonomy.json   label vocabulary and mapping rules
image_splits.json     article-disjoint benchmark split (checksums in SHA256SUMS)
config.example.yaml
examples/        synthetic example (generator, config, runner)
tests/           tests for consequential errors
scripts/         split validation (generate_splits.py) and SLURM template for CPU-bound steps
docs/            construction, curation, label rules, release checks and repackaging
LICENSE          MIT license (LICENSING.md lists the paths it covers)
LICENSING.md     the terms for each path of the repository
THIRD_PARTY_NOTICES.md   pointers to the sources of the articles and of PMC-Patients
```

## Citation and licence

Guy Shmueli and Tom Hope. *PMC-PaIR: Clinically similar medical image pairs from PubMed Central case reports*. Version 2.0.1. Zenodo, 2027. [10.5281/zenodo.25866593](https://doi.org/10.5281/zenodo.25866593).

Please cite the dataset version used, the [accompanying preprint](https://doi.org/10.48550/arXiv.2611.31465), this software and the data sources in [CITATION.cff](CITATION.cff). The [MIT licence](LICENSE) covers the software. [LICENSING.md](LICENSING.md) describes the terms for the bundled partition and taxonomy files.

The complete PMC-PaIR collection of images, captions, image pairs and annotations is licensed under the Creative Commons Attribution–NonCommercial–ShareAlike 4.0 International licence (CC BY-NC-SA 4.0). Credit each image and caption as specified in `attribution.csv`.

See the [collection licence](https://creativecommons.org/licenses/by-nc-sa/4.0/) and the edition’s `LICENSE.md`. Retain any separate source notices and modification records. Software and weights have their own terms.
