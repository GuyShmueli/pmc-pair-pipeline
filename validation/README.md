# Validation from aggregate results

Run the following from the repository root with Python 3.10 or newer.

```bash
python validation/proportions.py
python validation/repeated_runs.py
```

The first script inverts the binomial tails for the eight unweighted proportions with exact intervals in the manual validation table. It takes the manuscript's counts as inputs. This check covers the arithmetic. It cannot validate a judgment, recover a rater's decision or compute agreement from marginal counts.

The second script computes workflow means and differences from [archived sums](repeated_runs.json) in the repeated CHIPA comparison. It prints the archived paired intervals. None of the individual decisions, predictions, article text or case-level count arrays are distributed. This experiment used 143 case pairs (cohorts of 101 and 42), 1,809 eligible image pairs and 283 double assessments. It is separate from production annotation and the single-run comparison. The labels below refer to the two radiologists' grades for an item, with a rejection on any attribute taking precedence and the diagnosis grade otherwise determining the overall decision.

| Rule | Accepted reference | Workflows compared | Repeats |
|---|---|---|---|
| R3 | Both accept | GPT-5.4-nano CHIPA versus single step with both full XML documents, low and high separately | 20 vs 3 for each effort |
| R4 | At least one accepts, including disagreements | GPT-5.4-nano at high effort, same input evidence | 15 fresh per workflow |
| R3 and R5 | Both accept, or at least one accepts and neither rejects | Qwen3-4B-Instruct, same evidence | 50 each |

All rules require two completed assessments. Predictions without them contribute zero accepted items. Counts are lower bounds. For a run with H accepted pairs, V proposed pairs with two reviews and G accepted references in the cohort, relative recall is H/G and F1 is 2H/(V+G). Rates are percentages. Sums of rates are sums over runs, with each run weighted equally. The output-token comparison uses Qwen3-4B-Instruct CHIPA and Qwen3-4B-Thinking single-step totals over 50 runs. It includes thinking tokens and truncated generations.

## Recomputing intervals under controlled access

The script implements the historical crossed bootstrap. It draws case pairs with replacement within each cohort, with the same case weights for the compared arms. It independently resamples runs within each arm, preserving the five earlier and fifteen fresh runs for the twenty-run series. The original stream positions and PCG64 seeds are in `plans()`. Per-draw denominators follow the resampled cases. The endpoints are the linear 2.5th and 97.5th percentiles of 30,000 paired differences. Round once at the precision needed.

With authorized inputs use Python 3.11 and NumPy 2.1.2 and pass `--counts` with a private NPZ filename. Use numeric arrays only. A case is one column, with the original 101 cases followed by the additional 42 in the original order. A run is one row, with earlier runs before fresh ones. Required arrays are listed below.

* `gold_R3`, `gold_R4`, `gold_R5` contain 143 accepted-reference counts each.
* For each comparison arm, `<arm>_reviewed` holds counts with two assessments. `<arm>_<rule>` holds accepted counts. Each array has shape (runs, 143). Zero-output cases stay in the grid. C5 and C7 are Nano low and high CHIPA (20), MNL and MNH their XML comparators (3), C8 the matched high single step (last 15), Q1 and Q2 the Instruct workflows (50). C7 uses its last 15 for R4. Supply the rules used by each row above, plus `Q4_R3` for the Thinking single step (50).
* `output_tokens` contains the two whole-experiment totals in Q1, Q4 order.

The public summary supports arithmetic checks. Rebuilding the intervals requires the controlled counts. Re-running the prediction or clinical review workflows is outside the scope of this archive.

## Manual review and the single-run comparison

```bash
python validation/review.py
```

* The manual-review figure uses 163 consensus pairs and 320 images. It shows marginal two-sided 95% Clopper–Pearson intervals for three grades on each axis. Any rejected attribute makes the overall grade No. Otherwise the diagnosis grade determines the overall grade. The image totals reflect this same rule.
* The blinded assessment of 172 released pairs is a separate sample. With 8 and 6 rejections and 160 agreements, the pooled rejection fraction is 14/344. The binary AC1 chance term is twice that fraction times its complement. The weighted analysis below also uses the aggregate numbers of pairs rejected by one and by both readers within each run.
* For the single-run comparison, counts are **inferred from the rounded table**. Each proposed-pair total with its three precisions gives compatible integer counts. Within each block, dividing those counts by common rater-specific reference totals reproduces the displayed relative recalls. The reference totals count distinct accepted pairs in the pool of proposals for that block. They differ between the 150- and 100-case blocks. Compare workflows only within a block. Differences are computed before rounding, so the radiologist's comparison with the full-text baseline gives 100 × (91 − 36) / 148 = 37.2 percentage points. Recovering the paired uncertainty requires the original case groups and overlapping proposals.

These calculations check the aggregate results. Individual assessments, case keys, and the single-run proposal lists are excluded. No annotation or inference call is made.

## Weighted estimates for the 172 released pairs

| Annotation run | Pairs in v1 | Pairs assessed | Exactly one rejection | Both reject |
|---|---:|---:|---:|---:|
| Original | 24,424 | 66 | 8 | 0 |
| Updated | 61,720 | 106 | 4 | 1 |

Each draw resamples pairs with replacement within an annotation run, preserving the two readers together. The contribution of a run equals its population multiplied by the mean score of its sampled pairs. The mean-reader score is 0, 1/2 or 1. The joint score is 1 only if both reject. Sum the two contributions and divide by 86,144 for a proportion.

`weighted_intervals` computes the entire empirical distribution from these counts. Within each run, raise the polynomial of score frequencies to the sample size. Each coefficient counts the ordered draws with that score total. Combine the runs using exact rational weights and take the first estimates whose cumulative probabilities reach 0.025 and 0.975. The mean-reader estimate is 3,227 pairs (3.7%, interval 1,535–5,238 or 1.8–6.1%). The joint estimate is 582 pairs (0.7%, interval 0–2.0%).

These limits agree at the reported precision with the historical 5,000-resample analysis. The calculation does not depend on its unavailable random stream. A new finite simulation can differ. Exact evaluation here describes the empirical bootstrap distribution and does not imply exact coverage for the underlying population.
