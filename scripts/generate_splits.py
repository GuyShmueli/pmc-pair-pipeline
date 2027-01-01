#!/usr/bin/env python3
"""Verify the retained PMC-PaIR 2.0.0 and 2.0.1 assignments.

    python scripts/generate_splits.py --pairs /path/to/zenodo-download/image_pairs.json

The default check verifies ordered pair IDs, the packaged split fingerprint,
exact endpoint coverage and disjoint articles and pairs. For the published roster,
--expected FILE compares another map against the retained assignments.

Use --expected none to draw a custom split. For a different roster, --expected FILE
compares that file against a custom draw. Only custom draws use the seed and fractions.
They merge connected components sharing an article, sort by smallest image ID,
shuffle whole groups and assign them to train, validation and test.

All modes reject repeated pairs, self-pairs and malformed IDs. The program prints
JSON and exits successfully only when all checks pass. --output writes the checked
map on success and --report writes the summary. Both paths must be new.
Only the Python standard library is needed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
if str(REPOSITORY) not in sys.path:  # allows running from a checkout without installation
    sys.path.insert(0, str(REPOSITORY))

from pmc_pair.article_disjoint_split import (DEFAULT_FRACTIONS, DEFAULT_SEED, PAIR_DIGEST, PARTITIONS,  # noqa: E402
                                             article_groups, assign_groups, check_fractions, check_seed,
                                             compare_splits, digest, integrity_counts, pair_problems, read_pairs,
                                             read_split, sha256_file, split_problems, split_statistics,
                                             split_to_bytes, write_split)
from pmc_pair.config import PUBLISHED_SPLIT_SHA256  # noqa: E402

PUBLISHED_SPLIT = REPOSITORY / "image_splits.json"


def non_negative_int(text):
    try:
        return check_seed(int(text))
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pairs", type=Path, required=True,
                        help="image_pairs.json of the release (or a JSON list of [image_id, image_id])")
    parser.add_argument("--expected", default=str(PUBLISHED_SPLIT),
                        help='compare with a split file (default image_splits.json) or use "none" for a custom draw')
    parser.add_argument("--output", type=Path, help="write the checked split here (new file)")
    parser.add_argument("--report", type=Path, help="write the JSON summary here (new file)")
    parser.add_argument("--seed", type=non_negative_int, default=DEFAULT_SEED,
                        help=f"shuffle seed, a non-negative integer (default {DEFAULT_SEED})")
    parser.add_argument("--fractions", type=float, nargs=3, metavar=("TRAIN", "VAL", "TEST"),
                        default=[DEFAULT_FRACTIONS[name] for name in PARTITIONS],
                        help="share of article groups per partition (default 0.8 0.1 0.1)")
    args = parser.parse_args(argv)
    try:
        check_fractions(args.fractions)
    except ValueError as error:
        parser.error(str(error))
    outputs = [path for path in (args.output, args.report) if path is not None]
    if len(outputs) == 2 and outputs[0].resolve() == outputs[1].resolve():
        parser.error("--output and --report must be different files")
    for path in outputs:
        if os.path.lexists(path):
            parser.error(f"Refusing to overwrite {path}")
    return args


def published_checksum(path):
    """SHA-256 recorded in SHA256SUMS for a file of this repository, or None."""
    sums = REPOSITORY / "SHA256SUMS"
    if not sums.is_file():
        return None
    for line in sums.read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if (REPOSITORY / name).resolve() == path.resolve():
            return digest
    return None


def main(argv=None):
    args = parse_arguments(argv)
    pairs = read_pairs(args.pairs)
    problems = pair_problems(pairs)
    image_ids = sorted({image_id for pair in pairs for image_id in pair})
    fractions = dict(zip(PARTITIONS, args.fractions))
    if problems:
        summary = {"pairs_file": {"name": args.pairs.name, "records": len(pairs)}, "problems": problems,
                   "passed": False}
        return report_result(args, summary)

    published = read_split(PUBLISHED_SPLIT) if args.expected.lower() != "none" else None
    retained = published is not None and (Path(args.expected).resolve() == PUBLISHED_SPLIT.resolve()
                                          or set(image_ids) == published.keys())
    pair_ids_sha256 = digest("|".join(pair) for pair in pairs)
    if retained:
        if set(image_ids) != published.keys():
            problems.append("Image coverage differs from the published map")
        if pair_ids_sha256 != PAIR_DIGEST:
            problems.append("Ordered pair IDs differ from the published benchmark")
        if sha256_file(PUBLISHED_SPLIT) != PUBLISHED_SPLIT_SHA256:
            problems.append("Bundled split SHA-256 mismatch")
        if problems:
            return report_result(args, {"passed": False, "problems": problems,
                                        "pairs_file": {"name": args.pairs.name, "records": len(pairs),
                                                       "pair_ids_sha256": pair_ids_sha256}})
    components, groups = article_groups(image_ids, pairs)
    regenerated = published if retained else assign_groups(groups, args.seed, fractions)
    problems += split_problems(regenerated, image_ids, pairs)
    summary = {
        "pairs_file": {"name": args.pairs.name, "sha256": sha256_file(args.pairs), "records": len(pairs),
                       "pair_ids_sha256": pair_ids_sha256},
        "seed": args.seed,
        "fractions": fractions,
        "procedure": "connected components of the pair graph, merged when they share a source article; "
                     "groups sorted by smallest image ID (string order), shuffled with random.Random(seed), "
                     "assigned whole by group count: int(f_train * N) train, int(f_val * N) val, rest test",
        **split_statistics(regenerated, pairs, groups, components),
        "integrity": integrity_counts(regenerated, image_ids, pairs),
        "regenerated_sha256": hashlib.sha256(split_to_bytes(regenerated)).hexdigest(),
        "comparison": None,
    }

    if retained:
        summary.update(procedure="Check retained assignments against the pinned split and article graph",
                       seed=None, fractions=None, split_sha256=summary.pop("regenerated_sha256"))
    if args.expected.lower() != "none":
        expected_path = Path(args.expected)
        expected_sha256 = sha256_file(expected_path)
        recorded = published_checksum(expected_path)
        if recorded is not None and recorded != expected_sha256:
            problems.append(f"{expected_path.name} has SHA-256 {expected_sha256}, but SHA256SUMS lists {recorded}")
        try:
            expected = read_split(expected_path)
        except ValueError as error:
            problems.append(str(error))
            expected = {}
        comparison = compare_splits(expected, regenerated)
        comparison.update({"expected_file": expected_path.name, "expected_sha256": expected_sha256,
                           "byte_identical": expected_sha256 == summary["split_sha256" if retained else "regenerated_sha256"],
                           "expected_file_problems": split_problems(expected, image_ids, pairs)})
        summary["comparison"] = comparison
        if not comparison["identical"]:
            problems.append(f"the checked split differs from {expected_path.name} for "
                            f"{comparison['differing_assignments']} images "
                            f"({comparison['only_in_expected']} only in the file, "
                            f"{comparison['only_in_actual']} only in the pairs)")
        problems += [f"{expected_path.name}: {message}" for message in comparison["expected_file_problems"]]
    summary["problems"] = problems
    summary["passed"] = not problems

    if args.output is not None and summary["passed"]:
        write_split(regenerated, args.output)
    return report_result(args, summary)


def report_result(args, summary):
    """Emit a machine-readable result for successful and unsuccessful checks."""
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with open(args.report, "x", encoding="utf-8", newline="\n") as handle:
            json.dump(summary, handle, indent=2)
            handle.write("\n")
    print(json.dumps(summary, indent=2))
    if not summary["passed"]:
        print("FAILED: " + "; ".join(summary["problems"]), file=sys.stderr)
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
