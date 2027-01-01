# Verify or reconstruct a PMC-PaIR deposit

Use [the 19 files from Zenodo 2.0.1](https://doi.org/10.5281/zenodo.25866593) together. See [download and extraction](../README.md#download-and-extraction) and [post-annotation curation](CURATION.md). Both verification and repackaging run locally on a CPU without CHIPA, OCR or model calls.

## Complete layout

Each of the 85,828 positive pairs connects two retained image IDs. The 86,623 images have matching UTF-8 captions and come from 55,862 articles. The 7,827 test pairs cover all 8,078 test queries. Build retrieval inputs from retained pairs only. The four training exclusions for negative sampling leave the evaluation set unchanged.

| File | Role in the download |
|---|---|
| `image_pairs.json` | Each record contains `pair_id`, `modality`, `anatomy` and `diagnosis`. The two IDs retain annotation order. Positive relationships are symmetric. |
| `image_labels.jsonl` | 316,978 image-level label assignments supported by the retained pairs and captions. |
| `label_taxonomy.json` | Categories, aliases and [mapping rules](LABEL_RULES.md). Byte-identical to the copy in this repository. |
| `article_disjoint_split.json` | Training, validation and test assignments. Byte-identical to this repository's [image_splits.json](../image_splits.json). |
| `case_pairs.csv` | 48,186 case relationships, original case roles, annotation IDs, citation directions and reference availability. |
| `case_pair_references.csv` | 47,828 references from 31,992 distinct citing articles. The 196 populated `reference_id` values identify bibliography entries. We omit citation passages and intermediate questions and answers. |
| `attribution.csv` | Image and caption credits, source terms and notices for every image ID. |
| `attribution_articles.csv` | Publication metadata and available bylines for the parent articles. |
| `contribution_credits.csv` | Additional credits for individual contributions, including panels. |
| `descriptor_credits.csv` | Credits for specific wording in pair descriptions. |
| `file_manifest.csv` | Archive name, member paths, sizes, hashes and source for each image and caption. |
| `images_captions_001.zip` through `images_captions_004.zip` | Four archives sharing the paths `images/ID.jpg` and `captions/ID.txt`. |
| `README.txt` and `LICENSE.md` | Usage, citation, collection terms and [source-credit instructions](../LICENSING.md). |
| `release_summary.json` | Version, DOI, file inventory statistics and counts by partition. |
| `SHA256SUMS.txt` | SHA-256 for the other 18 files. |

### Case links and source identifiers

For an image ID `article_case_figure` form `article-case`. Join the two case strings in lexicographic order with `|` for `case_pair_id`. Keep `annotation_id` and the recorded `case_a_uid` and `case_b_uid` independently. Resolve citation direction using `citing_pmcid` and `cited_pmcid` and the reference join. Neither sorted order nor original pair order determines direction. Only rows with `has_reference=1` have an entry in `case_pair_references.csv`. See [curation](CURATION.md#reference-only-citation-records).

Join the article and image tables on `pmcid`. The optional `article_credit_note` records additional publication-level context. A blank `pmid` is valid only for PMC10589024 and PMC5040568. Both records include the DOI as reported by the source and a canonical PMC link. Use the PMC link for PMC5040568 because the reported DOI had no resolver record at verification. Their `pmid_source` entries document the absence of a matching identifier. Do not infer a PubMed identifier from an older XML file. Corresponding citation references carry the same blank field.

## Edition checks

| Dataset | Version DOI | SHA-256 of `SHA256SUMS.txt` |
|---|---|---|
| 2.0.1 | [10.5281/zenodo.25866593](https://doi.org/10.5281/zenodo.25866593) | `1f4f27e32e0a204877221315b4a42069c45704a8430f1d0e8a8f352311858b1d` |
| 2.0.0 | [10.5281/zenodo.25449144](https://doi.org/10.5281/zenodo.25449144) | `f7a54da9f3403ce2431b22bdc844a1c036d1cb7cf17acd9bbd868ef21a14876a` |

The 19-file inventories differ in `LICENSE.md`, `README.txt`, `release_summary.json` and `SHA256SUMS.txt`. All 15 other files match byte for byte, including the four archives, article split and all four credit tables. When following the README for 2.0.0, use the second fingerprint above and `--expect-version 2.0.0`. Never combine metadata from different versions.

## CPU verification

Run from this checkout after [installation](../README.md#installation). Set `DATA` to the directory containing the download, without a trailing slash. Extraction is optional for verification. The verifier checks `SHA256SUMS.txt` against the [approved fingerprints](#edition-checks) before using its entries.

```bash
python -m pmc_pair verify-deposit --data-dir "$DATA" --expect-version 2.0.1 --split-file image_splits.json --report-file "$DATA-verification.json"
```

Choose a new report path outside the download. A successful report has `passed: true`, version `2.0.1`, DOI `10.5281/zenodo.25866593`, 18 checksummed files plus the checksum list, and 173,246 verified ZIP members. A failed check returns a nonzero exit code. Restore any changed file from the same release. Regenerating a local checksum list after changing a file will fail the published checksum check.

The verifier checks member paths, CRCs, sizes, SHA-256 values, pair order, endpoint coverage, source credits, citation direction, stated licences and the split. It compares labels against the retained descriptions and archived captions, including the nuclear medicine rule. Extracted copies are outside this check. Repackaging checks the loose files against `file_manifest.csv`. Technical verification cannot establish legal clearance or clinical validity.

To check the graph and partition without installing third-party packages, run the following command from this checkout.

```bash
python scripts/generate_splits.py --pairs "$DATA/image_pairs.json" --expected "$DATA/article_disjoint_split.json"
```

This checks the ordered pair IDs, retained assignments and article boundaries. It does not read the images or validate the descriptions. Use the complete deposit verifier for those checks.

## Deterministic repackaging

Start with the [verified, extracted download](../README.md#download-and-extraction). Keep the original metadata and checksum list unchanged. The original ZIPs can stay in the directory or be removed from the input copy. The packager reads the loose files selected by the manifest and ignores extra loose files. Use a new output directory outside the inputs with about 9 GB of free space.

```bash
python -m pmc_pair package-deposit --images-dir "$DATA/images" --captions-dir "$DATA/captions" --metadata-dir "$DATA" --output-dir "$DATA-repacked"
```

For both revised versions we order each archive by image ID, put the JPEG before its caption and use fixed timestamps, POSIX file modes and uncompressed ZIP members. The packager preserves the original metadata bytes and verifies the rebuilt files against the published checksums before moving the result into place. Existing outputs are never overwritten.

## Historical data and new construction runs

For the [original v1 layout](https://doi.org/10.5281/zenodo.23439169), specify `--expect-version 1`. Omit the external split or supply `data/article_disjoint_split.json` from the v1 retrieval workflow. The revised `image_splits.json` is incompatible. The v1 annotation and distribution populations differed. Historical verification checks consistency with the supplied inventory. A v1 repack can change archive encoding while retaining the member bytes. Use matching historical files for that workflow. The [v1 licensing note](../LICENSING.md#historical-data) explains why a successful file check cannot establish permission to reuse those files.

The [construction export](OUTPUTS.md) contains intermediate fields and lacks the reviewed release inventory. Creating a new edition requires its own eligibility and credit decisions, references, label support, frozen partitions and published checksums. Neither repackaging nor a seeded split can convert v1 into v2.
