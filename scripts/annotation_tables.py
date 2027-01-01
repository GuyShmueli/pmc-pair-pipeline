"""Recompute Table 2 counts, estimated tokens and cost scenarios from public aggregates."""
from __future__ import annotations

import csv
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "historical"
PASS = {"original_run_first_pass": "O", "original_run_compound_figures": "C",
        "original_run_relabeling": "R", "updated_run": "U"}
MILLION = Decimal(10**6)


def read(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def flow(folder):
    """Reconcile original and updated cases separately from the image-pair counts."""
    rows = read(folder / "counts.csv")
    out = {}
    for key in ("original", "updated", "total"):
        n = [int(x[key]) for x in rows]
        if (len(n) != 21 or min(n) < 0 or n[1] - sum(n[2:7]) != n[7]
                or n[7] - n[8] != n[9] or n[10] - n[11] != n[12]
                or n[12] - sum(n[13:18]) != n[18] or n[18] - n[19] != n[20]):
            raise ValueError("Inconsistent case or proposal counts")
        out[key] = {"selected_cases": n[0], "candidates": n[1], "no_usable_figure_pass": n[3] + n[4],
                    "annotation_cases": n[7], "case_links_retained": n[9], "parsed_proposals": n[10],
                    "proposal_subtotal": n[12], "v1": n[18], "removed": n[19], "v2.0.0": n[20]}
    for i, x in enumerate(rows):
        overlap = 27853 if i == 0 else 0
        if int(x["total"]) != int(x["original"]) + int(x["updated"]) - overlap:
            raise ValueError("Original and updated counts do not reconcile")
    return out


def printed(value):
    return (Decimal(value) / MILLION).quantize(Decimal(".1"), rounding=ROUND_HALF_UP)


def costs(folder):
    """Separate measured field text, inferred framing and optional hidden reasoning."""
    manifest = json.loads((folder / "requests.json").read_bytes())
    records = {PASS[r["run"]] + str(r["stage"]): r for r in manifest["stages"]}
    inputs = outputs = framing = 0
    cost = extra = Decimal(0)
    displayed = {}
    for r in read(folder / "stage_tokens.csv"):
        key = r["key"]
        stage = records.pop(key)
        direct, visible = int(r["input_text"]), int(r["reply_text"])
        overhead = stage["primary"] * 9
        inputs += direct
        outputs += visible
        framing += overhead
        reply_cost = visible * Decimal(r["batch_out_per_m"]) / MILLION
        cost += (direct + overhead) * Decimal(r["batch_in_per_m"]) / MILLION + reply_cost
        if stage["model"] != "gpt-4.1-mini":
            extra += 2 * reply_cost
        row = displayed.setdefault("compound" if key.startswith("C") else key, [Decimal(0), Decimal(0)])
        row[0] += printed(direct + overhead)
        row[1] += printed(visible)
    if records:
        raise ValueError("Missing stage totals")
    return {
        "input_field_tokens": inputs, "assumed_framing": framing, "estimated_input": inputs + framing,
        "visible_output": outputs, "displayed_millions": {k: list(map(str, v)) for k, v in displayed.items()},
        "sum_of_displayed_millions": [str(sum(x)) for x in zip(*displayed.values())],
        "rounded_from_full_counts_millions": [str(printed(inputs + framing)), str(printed(outputs))],
        "scenario_usd_visible": str(cost), "scenario_usd_two_thirds_hidden": str(cost + extra),
    }


def reproduce(folder=ROOT):
    return {"counts": flow(folder), "tokens": costs(folder)}


if __name__ == "__main__":
    print(json.dumps(reproduce(), indent=2))
