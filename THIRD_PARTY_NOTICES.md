# Third-party notices

This file points to the third-party sources that this repository builds on. It sets no terms for
any file. [`LICENSING.md`](LICENSING.md) gives the terms for each path of this repository.

## PMC-Patients

The pipeline reads a PMC-Patients table supplied through `paths.pmc_patients`.
Obtain the table and its construction code separately from the sources below.

Upstream sources:

- Code: <https://github.com/zhao-zy15/PMC-Patients>.
- Dataset: <https://huggingface.co/datasets/zhengyun21/PMC-Patients> and
  <https://doi.org/10.6084/m9.figshare.c.6723465>
- Article: Zhao et al. A large-scale dataset of patient summaries for retrieval-based clinical
  decision support systems. *Scientific Data* 10, 909 (2023).
  <https://doi.org/10.1038/s41597-023-02814-8>

Each of these sources states its own terms. This repository makes no statement about which of
them applies to any use of PMC-Patients.

## Articles, images and captions

The articles that a pipeline run downloads come from the U.S. National Library of Medicine (NLM):
NIH NLM NCBI PubMed Central (PMC) Article Datasets - Full-Text Biomedical and Life Sciences Journal
Articles on AWS, <https://registry.opendata.aws/ncbi-pmc>. The
[bucket README](https://pmc-oa-opendata.s3.amazonaws.com/README.txt) states the terms of use of
these data. The revised collection uses CC BY-NC-SA 4.0. Consult `attribution.csv`, `attribution_articles.csv`, `contribution_credits.csv` and `descriptor_credits.csv` for the applicable component terms, required source information and notices.

## Python packages

The packages in `requirements.txt` are not in this repository. They are installed separately, and
each has its own license.

## Historical prompt and measurement records

The [historical guide](docs/HISTORY.md) distinguishes the production API formats and aliases from the reusable CHIPA prompts. Provider names identify the services used. The model software and original clinical inputs are not redistributed. The optional controlled bootstrap uses [NumPy](https://numpy.org/) under its [BSD licence](https://numpy.org/doc/stable/license.html). The archived counts were measured with [tiktoken](https://github.com/openai/tiktoken) under its MIT licence. Neither dependency is bundled.
