# Changes

## 1.1.1

* Added [dataset 2.0.1](https://doi.org/10.5281/zenodo.25866593) to the offline verifier and packager. Preserve its distinct DOI, checksum list and licence text. The 2.0.0 and v1 checks remain available.

* Added explicit edition checks to offline deposit verification. The packager and verifier identify a release by the SHA-256 of its entire checksum list and verify the embedded DOI and version.
* Added a separate historical prompt archive, thirteen verified settings, sanitized request examples, retry accounting and offline scripts for annotation flow, token and cost estimates.
* Added aggregate checks for manual review, the single-run workflow table and the repeated annotation experiment, with a crossed bootstrap for controlled count inputs. The weighted v1 review intervals can be recomputed deterministically from aggregate counts.
* Clarified source credits, historical verification and use on new cases. The current annotation prompts, taxonomy, published split and curation logic are unchanged.

## 1.1.0

Introduced the complete 2.0.0 deposit, retained partitions, reference-only citations, attribution checks and deterministic reconstruction. The preceding [1.0.2 software archive](https://doi.org/10.5281/zenodo.24401132) documents the legacy workflow.
