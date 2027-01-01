"""Reproduce aggregate contrasts for the 143-case repeated CHIPA analysis.

Default input is a public, aggregate-only report. The optional full bootstrap
requires controlled per-run, per-case counts as described in README.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

SAVED = Path(__file__).with_name("repeated_runs.json")
N = 30000


def samples(rng, n, size=N):
    import numpy as np
    return rng.multinomial(n, np.full(n, 1 / n), size=size)


def plans():
    """Keep unused draws when reproducing a contrast from a wider design."""
    import numpy as np
    rng = np.random.default_rng(30132615)
    cases = np.hstack([samples(rng, n) for n in (101, 42)])
    design = {"C1": 20, "M1": 15, "C5": 20, "C7": 20, "MML": 3, "MNL": 3, "MNH": 3}
    runs = {name: np.hstack([samples(rng, m) for m in ((5, 15) if n == 20 else (n,))])
            for name, n in design.items()}
    for label, left, right in (("nano_low_xml", "C5", "MNL"), ("nano_high_xml", "C7", "MNH")):
        yield label, "R3", cases, [(arm, runs[arm]) for arm in (left, right)], ["accepted"]
    del runs
    cases = np.hstack([samples(np.random.default_rng(29124300 + n), n) for n in (101, 42)])
    fresh = samples(np.random.default_rng(29124315), 15, (N, 8))[:, 6:8]
    yield "nano_high_matched", "R4", cases, [("C7", fresh[:, 0]), ("C8", fresh[:, 1])], ["accepted", "recall", "F1"]
    del fresh
    cases = np.hstack([samples(np.random.default_rng([30122643, 1, 9, j]), n) for j, n in enumerate((101, 42))])
    runs = [(arm, samples(np.random.default_rng([30122643, 2, 9, i]), 50))
            for i, arm in enumerate(("Q1", "Q2"))]
    yield "instruct_both", "R3", cases, runs, ["accepted"]
    yield "instruct_no_rejection", "R5", cases, runs, ["accepted", "F1"]


def estimates(hits, reviewed, reference):
    return {"accepted": hits, "recall": 100 * hits / reference, "F1": 200 * hits / (reviewed + reference)}


def compute(data):
    import numpy as np
    out = {}
    for label, rule, cases, arms, measures in plans():
        gold = data["gold_" + rule]
        if gold.shape != (143,) or np.any(gold < 0) or gold.sum() != {"R3": 157, "R4": 251, "R5": 228}[rule]:
            raise ValueError("Unexpected reference cohort")
        draws = cases @ gold
        reports = []
        for arm, weights in arms:
            n = weights.shape[1]
            hits, reviewed = data[f"{arm}_{rule}"][-n:], data[f"{arm}_reviewed"][-n:]
            if (hits.shape != (n, 143) or reviewed.shape != hits.shape or np.any(hits < 0)
                    or np.any(hits > gold) or np.any(hits > reviewed)):
                raise ValueError("Malformed run matrix")
            means = estimates(hits.sum(axis=1), reviewed.sum(axis=1), gold.sum())
            sampled = estimates(cases @ hits.T, cases @ reviewed.T, draws[:, None])
            reports.append({k: (float(means[k].sum()), n, (sampled[k] * weights).sum(1) / n) for k in measures})
        out[label] = {}
        for k in measures:
            a, b = (x[k] for x in reports)
            ci = np.quantile(a[2] - b[2], [.025, .975], method="linear")
            out[label][k] = {"sums": [a[0], b[0]], "runs": [a[1], b[1]], "difference_ci": ci.tolist()}
    out["thinking_single"] = {"sums": int(data["Q4_R3"].sum()), "runs": len(data["Q4_R3"])}
    out["output_tokens"] = [int(t) for t in data["output_tokens"]]
    return out


def display(report):
    rows = []
    for name, values in report.items():
        if name in ("thinking_single", "output_tokens"):
            continue
        for metric, item in values.items():
            a, b = [s / n for s, n in zip(item["sums"], item["runs"], strict=True)]
            low, high = item["difference_ci"]
            rows.append(f"{name:24} {metric:10} {a:7.2f} {b:7.2f} {a-b:+7.2f}  [{low:.2f}, {high:.2f}]")
    control = report["thinking_single"]
    x, y = report["output_tokens"]
    rows.append(f"Thinking single step   {control['sums'] / control['runs']:.1f} accepted")
    rows.append(f"Output tokens   {x / 1e6:.1f}M vs {y / 1e6:.1f}M   reduction {100 * (1 - x / y):.0f}%")
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=Path, help="Optional controlled case counts in NPZ format")
    args = parser.parse_args()
    saved = json.loads(SAVED.read_bytes())
    if args.counts:
        import numpy as np
        with np.load(args.counts, allow_pickle=False) as counts:
            recomputed = compute(counts)
        if display(recomputed) != display(saved):
            raise SystemExit("Contrasts differ at reporting precision")
        print("Recomputed intervals and means from controlled counts")
    else:
        print("Recomputed means and differences from public sums. Intervals are archived estimates.")
    print("Design                   Metric      CHIPA Direct Change  95% CI")
    print(display(saved))
