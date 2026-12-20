"""Tests of the article-disjoint split: the procedure, the checks, the file format, the
split step, scripts/generate_splits.py and the benchmark image_splits.json.

With PMC_PAIR_RELEASE_PAIRS set to the released image_pairs.json, the benchmark split is
checked for exact coverage and article-disjointness without regeneration.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from pmc_pair import article_disjoint_split as ads
from pmc_pair import splits
from pmc_pair.config import DEFAULT_CONFIG, PUBLISHED_SPLIT_SHA256, load_config
from pmc_pair.io_utils import write_jsonl

REPOSITORY = Path(__file__).resolve().parents[1]
PUBLISHED = REPOSITORY / "image_splits.json"
SCRIPT = REPOSITORY / "scripts" / "generate_splits.py"
SMALL = {"train": 0.5, "val": 0.25, "test": 0.25}

# Ten components; article 1 links the first two and article 5 the next two, giving 8 groups.
PAIRS = [("1_1_1", "2_1_1"), ("1_1_2", "3_1_1"), ("4_1_1", "5_1_1"), ("5_1_2", "6_1_1"),
         ("7_1_1", "8_1_1"), ("9_1_1", "10_1_1"), ("11_1_1", "12_1_1"), ("13_1_1", "14_1_1"),
         ("15_1_1", "16_1_1"), ("17_1_1", "18_1_1")]
IMAGES = sorted({image_id for pair in PAIRS for image_id in pair})


def test_components_that_share_an_article_are_merged():
    components, groups = ads.article_groups(IMAGES, PAIRS)
    assert len(components) == 10 and len(groups) == 8
    assert ["1_1_1", "1_1_2", "2_1_1", "3_1_1"] in groups      # through article PMC1
    assert ["4_1_1", "5_1_1", "5_1_2", "6_1_1"] in groups      # through article PMC5
    assert groups == sorted(groups, key=lambda group: group[0])


def test_assignment_follows_the_documented_procedure():
    _, groups = ads.article_groups(IMAGES, PAIRS)
    order = sorted(groups, key=min)
    random.Random(42).shuffle(order)
    n_train, n_val = int(0.5 * len(order)), int(0.25 * len(order))
    expected = {image_id: ("train" if k < n_train else "val" if k < n_train + n_val else "test")
                for k, group in enumerate(order) for image_id in group}
    split = ads.generate_split(IMAGES, PAIRS, 42, SMALL)
    assert split == expected
    assert ads.group_counts(13338) == {"train": 10670, "val": 1333, "test": 1335}
    # the result does not depend on the order or orientation of the inputs
    reordered = [(b, a) for a, b in reversed(PAIRS)]
    assert ads.generate_split(list(reversed(IMAGES)), reordered, 42, SMALL) == split


def test_split_problems_are_detected():
    split = ads.generate_split(IMAGES, PAIRS, 42, SMALL)
    assert ads.split_problems(split, IMAGES, PAIRS) == []
    assert set(ads.integrity_counts(split, IMAGES, PAIRS).values()) == {0}

    def problems_after(change):
        changed = dict(split)
        change(changed)
        return " | ".join(ads.split_problems(changed, IMAGES, PAIRS))

    other = {"train": "val", "val": "test", "test": "train"}
    assert "have no partition" in problems_after(lambda s: s.pop("7_1_1"))
    assert "not in the image pairs" in problems_after(lambda s: s.update({"99_1_1": "train"}))
    assert "unknown partition names" in problems_after(lambda s: s.update({"7_1_1": "dev"}))
    one_image = problems_after(lambda s: s.update({"1_1_2": other[s["1_1_2"]]}))
    assert "source articles span partitions" in one_image and "pairs cross partitions" in one_image
    # the pair 5_1_2-6_1_1 moves together, but article PMC5 is left in two partitions
    moved = problems_after(lambda s: s.update({"5_1_2": other[s["5_1_2"]], "6_1_1": other[s["6_1_1"]]}))
    assert "source articles span partitions" in moved and "pairs cross partitions" not in moved
    with pytest.raises(ads.SplitError):
        ads.validate_split({**split, "7_1_1": "dev"}, IMAGES, PAIRS)


def test_settings_identifiers_and_files_are_checked(tmp_path):
    _, groups = ads.article_groups(IMAGES, PAIRS)
    for seed in ("42", -42, None, True, 4.2):  # random.Random would accept these silently
        with pytest.raises(ValueError, match="non-negative integer"):
            ads.assign_groups(groups, seed, SMALL)
    with pytest.raises(ValueError, match="fractions"):
        ads.assign_groups(groups, 42, {"train": 0.9, "val": 0.2, "test": 0.1})
    with pytest.raises(SystemExit, match="non-negative integer"):
        splits.make_split(make_config(tmp_path / "a", seed="42"))
    for image_id in ("0123_1_1", "123_1_1\n", "123_1", "PMC123_1_1", "\u0661\u0662_1_1", 123):
        with pytest.raises(ValueError):
            ads.source_article(image_id)
    problems = " | ".join(ads.pair_problems([("1_1_1", "1_1_1"), ("2_1_1", "3_1_1"), ("3_1_1", "2_1_1")]))
    assert "with itself" in problems and "more than once" in problems
    repeated_key = tmp_path / "repeated_key.json"
    repeated_key.write_text('{"1_1_1": "train", "1_1_1": "test"}', encoding="utf-8")
    with pytest.raises(ValueError, match="repeated keys"):
        ads.read_split(repeated_key)


def test_split_step_records_warnings(tmp_path):
    stats = splits.make_split(make_config(tmp_path / "a", fractions={"train": 0.8, "val": 0.1, "test": 0.1}))
    assert "partition val has no images" in stats["warnings"]  # 8 groups: int(0.1 * 8) = 0

    published = tmp_path / "published.json"
    split = ads.generate_split(IMAGES, PAIRS, 42, SMALL)
    split.update({image_id: "val" if split["7_1_1"] != "val" else "test" for image_id in ("7_1_1", "8_1_1")})
    ads.write_split(split, published)  # valid, but not the regenerated split
    cfg = make_config(tmp_path / "b", existing_split=str(published), expected_sha256=None, verify_regeneration=False)
    stats = splits.make_split(cfg)
    assert not stats["identical_to_regenerated"]
    assert any("verify_regeneration is false" in warning for warning in stats["warnings"])


def test_split_file_format(tmp_path):
    split = ads.generate_split(IMAGES, PAIRS, 42, SMALL)
    path = tmp_path / "image_splits.json"
    ads.write_split(split, path)
    assert ads.read_split(path) == split
    text = path.read_text(encoding="utf-8")
    assert text.startswith('{\n  "10_1_1": ') and text.endswith('"\n}\n')  # sorted keys, indent 2
    with pytest.raises(FileExistsError):
        ads.write_split(split, path)


def make_config(tmp_path, **split_settings):
    pairs_file = tmp_path / "work" / "image_pairs" / "image_pairs.jsonl"
    write_jsonl([{"pair_id": list(pair)} for pair in PAIRS], pairs_file)
    config = {"paths": {"pmc_patients": "unused.csv", "work_dir": "work",
                        "existing_split": split_settings.pop("existing_split", None)},
              "split": {"seed": 42, "fractions": SMALL, **split_settings}}
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    return load_config(tmp_path / "config.yaml")


def test_split_step_uses_and_checks_a_split_file(tmp_path):
    drawn = make_config(tmp_path / "a", expected_sha256=None)
    assert splits.make_split(drawn)["method"] == "article_groups"

    published = tmp_path / "published.json"
    ads.write_split(ads.generate_split(IMAGES, PAIRS, 42, SMALL), published)
    cfg = make_config(tmp_path / "b", existing_split=str(published), expected_sha256=ads.sha256_file(published))
    stats = splits.make_split(cfg)
    assert stats["method"] == "existing_split_file" and stats["identical_to_regenerated"]
    assert (tmp_path / "b" / "work" / "split" / "split.json").read_bytes() == published.read_bytes()
    assert set(stats["integrity"].values()) == {0} and stats["totals"]["groups"] == 8

    with pytest.raises(SystemExit, match="SHA-256"):
        splits.make_split(make_config(tmp_path / "c", existing_split=str(published), expected_sha256="0" * 64))

    regrouped = ads.read_split(published)  # a valid split, but not the one the procedure draws
    group = ["7_1_1", "8_1_1"]
    target = next(name for name in ads.PARTITIONS if name != regrouped[group[0]])
    regrouped.update({image_id: target for image_id in group})
    altered = tmp_path / "altered.json"
    ads.write_split(regrouped, altered)
    with pytest.raises(SystemExit, match="differs from the split regenerated"):
        splits.make_split(make_config(tmp_path / "d", existing_split=str(altered), expected_sha256=None))


@pytest.mark.parametrize("set_expected", [True, False])
def test_retained_assignments_skip_draw_and_record_no_seed(tmp_path, monkeypatch, set_expected):
    path = tmp_path / "retained.json"
    ads.write_split(ads.generate_split(IMAGES, PAIRS, 17, SMALL), path)
    fingerprint = ads.sha256_file(path)
    monkeypatch.setattr("pmc_pair.config.PUBLISHED_SPLIT_SHA256", fingerprint)
    monkeypatch.setattr(splits, "regenerate", lambda *_: pytest.fail("unexpected custom draw"))
    cfg = make_config(tmp_path / "run", existing_split=str(path), expected_sha256=fingerprint if set_expected else None)
    stats = splits.make_split(cfg)
    assert stats["retained_assignments"] and stats["split_sha256"] == fingerprint
    assert stats["seed"] is None and stats["fractions"] is None
    assert stats["identical_to_regenerated"] is None


def run_script(*args):
    # The retained and custom paths must work without site packages, including PyYAML.
    return subprocess.run([sys.executable, "-I", "-B", "-S", str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True, cwd=REPOSITORY)


def test_generate_splits_script(tmp_path):
    pairs_file = tmp_path / "image_pairs.json"
    pairs_file.write_text(json.dumps([{"pair_id": list(pair)} for pair in PAIRS]), encoding="utf-8")
    expected = tmp_path / "expected.json"
    ads.write_split(ads.generate_split(IMAGES, PAIRS, 42, SMALL), expected)
    fractions = ["--fractions", "0.5", "0.25", "0.25"]

    result = run_script("--pairs", pairs_file, "--expected", expected, "--output", tmp_path / "out.json", *fractions)
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["passed"] and summary["comparison"]["identical"] and summary["comparison"]["byte_identical"]
    assert summary["totals"]["groups"] == 8 and set(summary["integrity"].values()) == {0}
    assert (tmp_path / "out.json").read_bytes() == expected.read_bytes()

    custom = run_script("--pairs", pairs_file, "--expected", "none", *fractions)
    assert custom.returncode == 0, custom.stderr
    drawn = json.loads(custom.stdout)
    assert drawn["seed"] == 42 and drawn["fractions"] == SMALL
    assert drawn["comparison"] is None and drawn["regenerated_sha256"] == ads.sha256_file(expected)

    again = run_script("--pairs", pairs_file, "--expected", expected, "--output", tmp_path / "out.json", *fractions)
    assert again.returncode != 0 and "Refusing to overwrite" in again.stderr
    same = run_script("--pairs", pairs_file, "--output", tmp_path / "x.json", "--report", tmp_path / "x.json")
    assert same.returncode != 0 and "must be different files" in same.stderr
    negative = run_script("--pairs", pairs_file, "--seed", "-42")
    assert negative.returncode != 0 and "non-negative integer" in negative.stderr
    doubled = tmp_path / "doubled.json"
    doubled.write_text(json.dumps([{"pair_id": list(pair)} for pair in PAIRS + PAIRS[:1]]), encoding="utf-8")
    repeated = run_script("--pairs", doubled, "--expected", expected, *fractions)
    assert repeated.returncode == 1 and "more than once" in repeated.stderr

    regrouped = ads.read_split(expected)  # valid, but one group in another partition
    regrouped.update({image_id: "val" if regrouped["7_1_1"] != "val" else "test" for image_id in ("7_1_1", "8_1_1")})
    ads.write_split(regrouped, tmp_path / "regrouped.json")
    different = run_script("--pairs", pairs_file, "--expected", tmp_path / "regrouped.json", *fractions)
    assert different.returncode == 1
    comparison = json.loads(different.stdout)["comparison"]
    assert comparison["differing_assignments"] == 2 and not comparison["identical"]


def test_published_split_file():
    assert DEFAULT_CONFIG["paths"]["existing_split"] == str(PUBLISHED)
    assert DEFAULT_CONFIG["split"]["seed"] == ads.DEFAULT_SEED == 42
    assert DEFAULT_CONFIG["split"]["fractions"] == ads.DEFAULT_FRACTIONS
    assert ads.sha256_file(PUBLISHED) == PUBLISHED_SPLIT_SHA256 == DEFAULT_CONFIG["split"]["expected_sha256"]
    for line in (REPOSITORY / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        assert ads.sha256_file(REPOSITORY / name) == digest, name
    split = ads.read_split(PUBLISHED)
    assert ads.split_to_bytes(split) == PUBLISHED.read_bytes()
    assert set(split.values()) == set(ads.PARTITIONS)
    assert ads.integrity_counts(split, split, [])["source_articles_across_partitions"] == 0


def test_bundled_taxonomy_matches_v2():
    path = REPOSITORY / "label_taxonomy.json"
    assert ads.sha256_file(path) == "25f0c352e79407ef8f10daa71a1294b02c9189efa05969b53d8737052b345504"
    taxonomy = json.loads(path.read_bytes())
    assert taxonomy["expected_unique_images"] == len(ads.read_split(PUBLISHED)) == 86623
    assert {k: len(v) for k, v in taxonomy["categories"].items()} == {
        "anatomy": 20, "diagnosis": 40, "modality": 12}


@pytest.mark.skipif(not os.environ.get("PMC_PAIR_RELEASE_PAIRS"),
                    reason="set PMC_PAIR_RELEASE_PAIRS to the released image_pairs.json")
def test_published_split_matches_retained_graph():
    pairs = ads.read_pairs(os.environ["PMC_PAIR_RELEASE_PAIRS"])
    from pmc_pair.unified import PAIR_DIGEST, digest
    assert digest("|".join(p) for p in pairs) == PAIR_DIGEST
    image_ids = sorted({image_id for pair in pairs for image_id in pair})
    split = ads.read_split(PUBLISHED)
    assert set(split) == set(image_ids)
    assert not ads.split_problems(split, image_ids, pairs)
    assert ads.sha256_file(PUBLISHED) == PUBLISHED_SPLIT_SHA256
    stats = ads.split_statistics(split, pairs)
    assert stats["totals"]["groups"] == 13312 and stats["totals"]["images"] == len(image_ids)
    assert {name: (values["images"], values["pairs"]) for name, values in stats["partitions"].items()} == {
        "train": (70312, 69981), "val": (8233, 8020), "test": (8078, 7827)}
    assert set(ads.integrity_counts(split, image_ids, pairs).values()) == {0}


@pytest.mark.skipif(not os.environ.get("PMC_PAIR_RELEASE_PAIRS"), reason="needs unified pair file")
def test_bundled_map_cli_does_not_shuffle():
    run = run_script("--pairs", os.environ["PMC_PAIR_RELEASE_PAIRS"])
    assert run.returncode == 0, run.stderr
    report = json.loads(run.stdout)
    assert report["passed"] and report["comparison"]["byte_identical"]
    assert report["seed"] is None and report["split_sha256"] == PUBLISHED_SPLIT_SHA256
    assert report["fractions"] is None and report["pairs_file"]["pair_ids_sha256"] == ads.PAIR_DIGEST


@pytest.mark.skipif(not os.environ.get("PMC_PAIR_RELEASE_PAIRS"), reason="needs unified pair file")
def test_bundled_map_cli_rejects_reordered_pairs(tmp_path):
    pairs = ads.read_pairs(os.environ["PMC_PAIR_RELEASE_PAIRS"])
    pairs[0], pairs[1] = pairs[1], pairs[0]
    changed = tmp_path / "reordered.json"
    changed.write_text(json.dumps(pairs), encoding="utf-8")
    failure_report = tmp_path / "failure.json"
    run = run_script("--pairs", changed, "--report", failure_report)
    assert run.returncode == 1
    report = json.loads(run.stdout)
    assert json.loads(failure_report.read_bytes()) == report
    assert not report["passed"] and "Ordered pair IDs differ" in report["problems"][0]


def test_frozen_export_check_survives_disabled_custom_regeneration(tmp_path, monkeypatch):
    from pmc_pair.checks import check_release
    from pmc_pair.io_utils import write_json

    ids = ["1_1_1", "2_1_1"]
    split_file = tmp_path / "image_splits.json"
    ads.write_split(dict.fromkeys(ids, "train"), split_file)
    fingerprint = ads.sha256_file(split_file)
    monkeypatch.setattr("pmc_pair.config.PUBLISHED_SPLIT_SHA256", fingerprint)
    settings = dict(retained_file=True, expected_sha256=fingerprint, verify_regeneration=False)
    write_json([dict(pair_id=ids, modality="CT", anatomy="brain", diagnosis="mass",
                     captions=[dict(image_id=i, caption="Head CT") for i in ids])], tmp_path / "image_pairs.json")
    write_json([dict(citing_case="PMC2", cited_case="PMC1", extracted_citation="", citation_reason="Example")],
               tmp_path / "case_pair_citations.json")
    (tmp_path / "label_taxonomy.json").write_bytes((REPOSITORY / "label_taxonomy.json").read_bytes())
    labels = dict(modality=["ct"], anatomy=["brain_intracranial"], diagnosis=["mass_or_lesion"])
    write_jsonl([dict(image_id=i, labels=labels) for i in ids], tmp_path / "image_labels.jsonl")
    report = check_release(tmp_path, split_settings=settings)
    assert report["passed"], report["problems"]
    assert report["retained_split_checked"] and not report["split_regeneration_checked"]
    # The map is still article-disjoint but the entire group has moved.
    ads.write_split(dict.fromkeys(ids, "test"), split_file, overwrite=True)
    report = check_release(tmp_path, split_settings=settings)
    assert not report["passed"] and "split: retained split fingerprint mismatch" in report["problems"]
