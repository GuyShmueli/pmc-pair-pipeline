import json
import shutil

import pytest

from scripts.verify_history import ROOT, verify


def test_table_2b():
    totals = verify()
    assert totals["primary"] == totals["success"] + totals["unresolved"]
    assert totals["attempts"] == totals["primary"] + totals["retries"]
    rows = json.loads((ROOT / "requests.json").read_text())["stages"]
    assert [r["primary"] for r in rows if r["run"] == "original_run_first_pass"] == [
        31080, 31002, 31002, 27519]
    assert sorted(t["count"] for r in rows for t in r["user_templates"]
                  if r["run"] == "original_run_first_pass" and r["stage"] == 2) == [15002, 16000]
    for r in rows:
        active = ROOT.parent / "prompts" / (r["task"] + ".instructions.txt")
        assert active.read_bytes() != (ROOT / r["run"] / active.name).read_bytes()


@pytest.mark.parametrize("change", ["template", "user", "effort", "count"])
def test_damaged_history_fails(tmp_path, change):
    folder = shutil.copytree(ROOT, tmp_path / "history")
    stage = folder / "original_run_relabeling"
    if change == "template":
        (stage / "pair_selection.user_template.txt").write_text("unverified")
    elif change == "count":
        path = folder / "requests.json"
        obj = json.loads(path.read_text())
        obj["stages"][0]["primary"] += 1
        path.write_text(json.dumps(obj))
    else:
        path = stage / "pair_selection.example.json"
        obj = json.loads(path.read_text())
        if change == "effort":
            obj["body"]["reasoning_effort"] = None
        else:
            obj["body"]["messages"][1]["content"] = "unexpected"
        path.write_text(json.dumps(obj))
    with pytest.raises(ValueError):
        verify(folder)


def test_annotation_tables():
    from scripts.annotation_tables import reproduce
    report = reproduce()
    totals = report["counts"]["total"]
    assert (totals["annotation_cases"], totals["case_links_retained"]) == (122365, 121831)
    assert (totals["v1"], totals["removed"], totals["v2.0.0"]) == (86144, 316, 85828)
    tokens = report["tokens"]
    assert tokens["input_field_tokens"] == 1004055689
    assert tokens["assumed_framing"] == 9 * 546822
    assert tokens["visible_output"] == 143658555
    assert tokens["sum_of_displayed_millions"] == ["1008.8", "143.7"]
    assert tokens["rounded_from_full_counts_millions"] == ["1009.0", "143.7"]
    assert tokens["scenario_usd_visible"] == "405.555913025"
    assert tokens["scenario_usd_two_thirds_hidden"] == "688.368755525"


def test_validation_aggregates():
    from validation.proportions import exact
    from validation.repeated_runs import SAVED, display
    assert [round(100 * x, 1) for x in exact(78, 100)] == [68.6, 85.7]
    assert exact(0, 100)[0] == 0 and exact(100, 100)[1] == 1
    with pytest.raises(ValueError):
        exact(3, 2)
    report = display(json.loads(SAVED.read_bytes()))
    assert "110.15" in report and "33.67" in report
    assert "+10.15" in report and "[2.22, 17.65]" in report
    assert "+12.36" in report and "reduction 83%" in report


def test_review_proportions_and_table():
    from validation.review import figure, workflows
    cells = list(figure())
    assert len(cells) == 24 and str(cells[-1][5]) == "6.3"
    assert cells[8][3] == 0 and cells[8][6] == 0
    rows = list(workflows())
    assert len(rows) == 10
    assert list(map(str, rows[0][3:])) == ["85.8", "87.7", "93.4", "61.5", "57.4", "55.0"]
    assert list(map(str, rows[-1][3:])) == ["60.4", "74.4", "83.5", "85.3", "89.7", "88.4"]


def test_paired_review_statistics():
    from validation.review import agreement, weighted_counts
    assert agreement(172, 8, 6, 160) == pytest.approx(.9243235315685268)
    assert agreement(10, 0, 0, 10) == 1
    with pytest.raises(ValueError):
        agreement(172, 8, 6, 161)
    with pytest.raises(ValueError):
        agreement(10, 2, 9, 10)
    assert weighted_counts([(100, 10, 4, 1), (40, 8, 2, 2)]) == (45, 20)
    with pytest.raises(ValueError):
        weighted_counts([(10, 5, 2, 5)])
