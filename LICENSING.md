# Software and dataset rights

Courtesy of the U.S. National Library of Medicine. This fixed research snapshot does not reflect the most current or accurate NLM data. NLM, NIH and HHS do not endorse this dataset. See the [NLM terms and conditions](https://www.nlm.nih.gov/databases/download/terms_and_conditions.html).

The [MIT licence](LICENSE) covers the code, documentation, configurations, prompts, examples and tests. Quoted material retains its source terms. The bundled `image_splits.json` and `label_taxonomy.json` are dataset files. The retained assignments and taxonomy are identical in [2.0.1](https://doi.org/10.5281/zenodo.25866593) and [2.0.0](https://doi.org/10.5281/zenodo.25449144). The collection terms cover these files.

The complete PMC-PaIR collection of images, captions, image pairs and annotations is licensed under the Creative Commons Attribution–NonCommercial–ShareAlike 4.0 International licence (CC BY-NC-SA 4.0). Credit each image and caption as specified in `attribution.csv`.

Use [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) and the matching deposit’s `LICENSE.md`. Preserve all source credits and separate notices. Include `attribution_text`, `article_credit_note` and `additional_source_credit` where supplied. The collection licence does not confer privacy, publicity or trademark rights.

For an image and its caption, join `file_manifest.csv` to `attribution.csv` by `image_id`. Use `pmcid` to find the full parent publication in `attribution_articles.csv`. Check `contribution_credits.csv` for separately credited publications and panels. The numerical image index does not assert a panel letter. The `panel_basis` field flags inferred mappings. For a descriptor use the two image IDs in their original order joined by `|` and the field name in `descriptor_credits.csv`.

When sharing, credit Guy Shmueli and Tom Hope, cite the dataset version, link to the licence and mark changes. Use the bylines, copyright and credit notices, source and licence links and modification records for the material used. A CC BY-NC notice with no version number is identified by its linked statement. Consult the [legal code](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en) for noncommercial use and ShareAlike obligations.

See [third-party notices](THIRD_PARTY_NOTICES.md) for external resources.

## Historical data

The [v1 download](https://doi.org/10.5281/zenodo.23439169) has a different inventory. Its `licenses.csv` omitted noncommercial conditions for 38 image and caption sets in `images_captions_001.zip`. Do not rely on the old commercial-use or display flags to determine reuse rights. Consult the original source and contribution notices. The [curation account](docs/CURATION.md#file-eligibility-and-credits) describes the corrections and exclusions in version 2.0.0. The new collection licence does not change earlier grants.

## Historical records and validation

The MIT grant covers original scripts, explanatory material, prompt wording and synthetic request wrappers in `historical/` and `validation/`. The aggregate measurements in `historical/counts.csv`, `historical/stage_tokens.csv`, `historical/requests.json`, `validation/review.py` and `validation/repeated_runs.json` report factual observations and calculated summaries. They contain no rights grant over any underlying article, individual assessment or provider output. Cite the software and the measured dataset version when using them. The collection and source terms described above continue to apply to the split and taxonomy.
