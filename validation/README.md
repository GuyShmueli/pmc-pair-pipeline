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
