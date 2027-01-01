# Production annotation and reusable CHIPA

Three workflows answer different questions.

* **What produced the annotations?** The [historical directory](../historical) records the production model settings, verified developer instructions, user input templates and aggregate measurements. Below we distinguish what was observed in the request files from estimates. Reconstructing the same annotations would require the corresponding archived inputs and outputs, parser, filters and curation decisions. The private material is excluded.
* **How can I annotate new cases?** Use the [current method](METHOD.md), [configuration](../config.example.yaml) and [prompts](../prompts). The Methods listings describe this reusable implementation. Its prompts differ from the production prompts in every stage. Reusing a model alias and reasoning setting cannot guarantee identical outputs.
* **How can I recover the distributed files?** [Verify the deposit or rebuild its ZIP files](DEPOSIT.md) from the matching published metadata, images and captions. This process neither contacts a provider nor re-annotates cases.

## Production settings for Table 2b

Stages 1–4 are citation-intent analysis, question generation, question answering and image-pair proposal. Each count refers to primary requests in one stage. Technical retries are separate. Omitted means the field was absent and carries no assertion about the provider's default.

| Pass and stage | Requested model | Effort | Primary | Retries | Unresolved |
|---|---|---|---:|---:|---:|
| Original 1 | o3-mini | medium | 31,080 | 0 | 0 |
| Original 2 | o3-mini | low | 31,002 | 0 | 0 |
| Original 3 | gpt-4.1-mini | omitted | 31,002 | 0 | 0 |
| Original 4 | o4-mini | low | 27,519 | 0 | 0 |
| Compound 1 | o4-mini | medium | 13,445 | 0 | 0 |
| Compound 2 | o4-mini | low | 13,445 | 0 | 0 |
| Compound 3 | gpt-5-mini | omitted | 13,445 | 85 | 0 |
| Compound 4 | gpt-5-mini | omitted | 13,445 | 0 | 2 |
| Second proposal 4 | gpt-5-mini | omitted | 27,519 | 0 | 62 |
| Updated 1 | gpt-5.4-mini | medium | 86,230 | 0 | 0 |
| Updated 2 | gpt-5.4-nano | high | 86,230 | 0 | 0 |
| Updated 3 | gpt-5.4-nano | high | 86,230 | 1 | 0 |
| Updated 4 | gpt-5.4-mini | low | 86,230 | 0 | 0 |

There were **32 production Batch jobs**, **546,822 primary requests**, **86 technical retries** and **546,908 attempts**. The 546,758 successful generations include recovered retries. The 64 unresolved primaries have no successful reply. The second proposal pass reused the original stage 1–3 outputs. Its 27,519 calls were a separate model comparison contributing proposals. They are distinct from the 86 technical retries and from later validation experiments.

The first pass, compound extension and second proposal used Chat Completions. The updated run used Responses. The aliases above come from request bodies. First-pass snapshots were not established. Compound batch metadata recorded `o4-mini-2025-04-16` and `gpt-5-mini-2025-08-07`. Second-proposal metadata recorded `gpt-5-mini-2025-08-07`. In the updated run, 5,932 stage 3 envelopes established `gpt-5.4-nano-2026-03-17` for those responses only. File dates in [stage_tokens.csv](../historical/stage_tokens.csv) describe retained request and reply files. They do not certify API access dates.

## Prompt provenance

We matched the instruction bytes, request endpoint, model and effort setting for every primary request to the archived stages. The user templates represent the fixed text surrounding variable inputs. Each request matched exactly one such frame. In original stage 2 there were two variants covering 16,000 and 15,002 requests. The [manifest](../historical/requests.json) reports the per-frame counts and SHA-256 digests. Read `*.instructions.txt` together with the corresponding `*.user_template*.txt`. The `*.example.json` files preserve request structure, use synthetic IDs and replace the entire user message with `{formatted_user_input}`. They illustrate historical calls and are unsuitable for submission. The public checks verify these materials against the manifest. Rechecking the primary request bodies requires the private source files.

## Counts, tokens and costs

```bash
python scripts/verify_history.py
python scripts/annotation_tables.py
```

[Processing counts](../historical/counts.csv) reconcile two runs, with 27,853 overlapping selected cases. The 122,365 case links reaching proposal and the 121,831 retained case links are different units from image pairs. Of 119,463 parsed proposals, 26,350 original modality exclusions leave an accounting subtotal of 93,113. The grouped filters did not always run in table order. For example, seven compound duplicates were removed before that modality filter. Further exclusions left 86,144 v1 pairs and [subsequent curation](CURATION.md) retained 85,828.

Field counts use `o200k_base` with tiktoken 0.9.0 on each stored instruction, user field and visible reply. They sum to 1,004,055,689 input and 143,658,555 visible output tokens. A formatting allowance of nine tokens per primary request was inferred from the displayed estimates. Adding it gives 1,008,977,087 estimated input tokens. Summing individually rounded stage values gives 1,008.8 million versus 1,009.0 million rounded once. The [calculation](../scripts/annotation_tables.py) separates these quantities.

The archived rates in USD per million tokens are scenario inputs. At uncached Batch rates the estimated input plus visible output would cost $405.56. If hidden reasoning accounts for two thirds of the output of each reasoning model, twice its visible-output cost is added, giving $688.37. The latter assumption excludes `gpt-4.1-mini`. Billing records are incomplete. Neither figure establishes the historical charge or an upper bound. These calculations exclude the separate [validation experiments](../validation/README.md).
