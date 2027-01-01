"""Small, complete deposit. Uses the real packager, archive reader and taxonomy."""
import csv
import json
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile

import pytest

from pmc_pair import unified as u
from pmc_pair.labels import load_label_rules, pair_categories, combine_image_labels
from pmc_pair.package_deposit import package_deposit
from pmc_pair.deposit import verify_deposit
from pmc_pair.unified_archive import write_component


@pytest.mark.parametrize("version,doi,other,pin", [
    ("2.0.0", "10.5281/zenodo.25449144", "2.0.1", "PUBLISHED_CHECKSUMS_SHA256"),
    ("2.0.1", "10.5281/zenodo.25866593", "2.0.0", "V201_CHECKSUMS_SHA256"),
])
def test_unified_roundtrip_and_tamper(tmp_path, monkeypatch, version, doi, other, pin):
    images, captions, meta, result = (tmp_path / p for p in ("images", "captions", "metadata", "result"))
    for p in (images, captions, meta):
        p.mkdir()

    def save(name, obj):
        (meta / name).write_text(json.dumps(obj, indent=2) + "\n")

    def table(name, rows):
        with (meta / name).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def checksum(path):
        return sha256(path.read_bytes()).hexdigest()

    def seal(folder):
        (folder / "SHA256SUMS.txt").write_text("".join(
            f"{checksum(p)}  {p.name}\n" for p in sorted(folder.iterdir()) if p.name != "SHA256SUMS.txt"))

    pairs, article, credit, cases, refs, files = [], [], [], [], [], []
    split = {}
    roles = ("train", "val", "test")
    for j, s in enumerate(roles):
        a, b = 2*j+1, 2*j+2
        ids = [f"{i}_1_1" for i in (a, b)]
        pairs.append(dict(pair_id=ids, modality="CT", anatomy="brain", diagnosis="mass"))
        key = f"{a}-1|{b}-1"
        src = dict(case_pair_id=key, citing_pmcid=f"PMC{b}", cited_pmcid=f"PMC{a}")
        cases.append(dict(**src, case_a_uid=f"{a}-1", case_b_uid=f"{b}-1", split=s,
                          annotation_id=f"Q{a}", has_reference=1))
        refs.append(dict(**src, pmid=b, doi="", source_url=f"https://example.org/{b}",
                         cited_url=f"https://example.org/{a}", reference="ref", reference_id="R1"))
        for i, n in zip(ids, (a, b)):
            split[i] = s
            href = "https://creativecommons.org/licenses/by/4.0/"
            d = dict(pmcid=f"PMC{n}", pmid=n, doi="", article_title="Article", authors="Example A",
                     journal="Example", publication_year="2000", source_url=f"https://example.org/{n}",
                     reference="ref", article_licence="CC BY 4.0", article_licence_url=href)
            article.append(d)
            credit.append(dict(**d, image_id=i, figure_identifier="F", attribution_text="Credit",
                               source_licence="CC BY 4.0", caption_licence="CC BY 4.0",
                               source_licence_url=href, caption_licence_url=href,
                               copyright_and_credit_notices="Notice", modification_information="None"))
    archive = "images_captions_001.zip"
    with ZipFile(meta / archive, "w") as z:
        for r in credit:
            i = r["image_id"]
            f = dict(image_id=i, pmcid=r["pmcid"], archive=archive, figure_xml_id="F",
                     source_article_url=r["source_url"])
            for kind, ext in (("image", "jpg"), ("caption", "txt")):
                content = ("fixture " + i).encode()
                path = f"{kind}s/{i}.{ext}"
                (tmp_path / path).write_bytes(content)
                digest = sha256(content).hexdigest()
                f.update({kind+"_path": path, kind+"_sha256": digest, kind+"_size_bytes": len(content)})
                write_component(z, path, content, len(content), digest)
            files.append(f)
    for name, data in (("case_pairs", cases), ("case_pair_references", refs),
                       ("attribution_articles", article), ("attribution", credit), ("file_manifest", files)):
        table(name+".csv", data)
    (meta / "descriptor_credits.csv").write_text("pair_id,field\n")
    (meta / "contribution_credits.csv").write_text("image_id,containing_article\n")
    for f in ("README.txt", "LICENSE.md"):
        (meta / f).write_text("Fixture\n")
    tax = json.loads((Path(__file__).resolve().parents[1] / "label_taxonomy.json").read_bytes())
    tax["expected_unique_images"] = len(split)
    save("label_taxonomy.json", tax)
    rules = load_label_rules(meta / "label_taxonomy.json")
    labels = combine_image_labels(pair_categories(pairs, rules), rules["other"])
    (meta / "image_labels.jsonl").write_text("".join(json.dumps(x)+"\n" for x in labels))
    save("article_disjoint_split.json", split)
    save("image_pairs.json", pairs)
    monkeypatch.setattr(u, "PUBLISHED_SPLIT_SHA256", checksum(meta / "article_disjoint_split.json"))
    monkeypatch.setattr(u, "PAIR_DIGEST", u.digest("|".join(p["pair_id"]) for p in pairs))
    size = (meta / archive).stat().st_size
    save("release_summary.json", dict(schema="pmc-pair-unified-1", license="CC-BY-NC-SA-4.0",
         dataset_name="PMC-PaIR", version=version, doi=doi,
         doi_url=f"https://doi.org/{doi}", license_metadata_id="cc-by-nc-sa-4.0",
         citation_packaging="references_only", split_policy="retained_article_disjoint",
         license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/", split_file="article_disjoint_split.json",
         annotation_pairs=3, annotation_image_ids=6, included_images=6, included_captions=6,
         pair_ids_sha256=u.PAIR_DIGEST, eligible_ids_sha256=u.digest(sorted(split)),
         source_articles=6, image_credits=6, case_records=3, citation_references=3, contributions=0,
         distinct_citing_articles=3, label_assignments=sum(len(v) for r in labels for v in r["labels"].values()),
         splits={s: dict(images=2, pairs=1, articles=2, label_assignments=sum(
             len(v) for r in labels if split[r["image_id"]] == s for v in r["labels"].values())) for s in roles},
         archives=[dict(archive=archive, images=6, entries=12, bytes=size, sha256=checksum(meta/ archive))],
         archive_count=1, archive_bytes=size, zip_entries=12, original_file_bytes_preserved=True))
    seal(meta)
    # A self-consistent fixture is still not the published inventory.
    with pytest.raises(ValueError, match="published"):
        package_deposit(images, captions, meta, result)
    assert not result.exists()
    assert "published" in verify_deposit(meta)["problems"][0]
    monkeypatch.setattr(u, pin, checksum(meta / "SHA256SUMS.txt"))
    report = package_deposit(images, captions, meta, result)
    assert report["passed"] and report["version"] == version and report["doi"] == doi
    assert report["checksum_list_sha256"] == checksum(meta / "SHA256SUMS.txt")
    assert (meta / "SHA256SUMS.txt").read_bytes() == (result / "SHA256SUMS.txt").read_bytes()
    assert verify_deposit(result, expect_version=version)["passed"]
    for edition in ("1", other, "unrecognized"):
        rejection = verify_deposit(result, expect_version=edition)
        assert not rejection["passed"] and "Expected" in rejection["problems"][0]
    # Replacing an attribution file and regenerating local checksums must not succeed.
    descriptor = result / "descriptor_credits.csv"
    descriptor.write_text("pair_id,field,unapproved\n")
    seal(result)
    assert "published" in verify_deposit(result)["problems"][0]
    descriptor.write_bytes((meta / descriptor.name).read_bytes())
    summary = result / "release_summary.json"
    clean = summary.read_bytes()
    for key in ("dataset_name", "version", "doi", "doi_url", "license_metadata_id",
                "original_file_bytes_preserved", "citation_packaging", "split_policy", "split_file",
                "license_url", "entries",
                "label_assignments", "articles"):
        forged = json.loads(clean)
        if key == "entries":
            forged["archives"][0][key] -= 1
        elif key in ("label_assignments", "articles"):
            forged["splits"]["val"][key] += 1
        else:
            forged[key] = "unknown"
        summary.write_text(json.dumps(forged))
        seal(result)
        # Simulate a trusted fixture checksum so the semantic checks are exercised too.
        monkeypatch.setattr(u, pin, checksum(result / "SHA256SUMS.txt"))
        assert not verify_deposit(result)["passed"], key
    summary.write_bytes(clean)
    (result / "case_pair_references.csv").write_text("extracted_citation\n")
    seal(result)
    monkeypatch.setattr(u, pin, checksum(result / "SHA256SUMS.txt"))
    assert not verify_deposit(result)["passed"]


def test_published_editions_and_cli():
    from pmc_pair.cli import build_parser
    expected = {
        "f7a54da9f3403ce2431b22bdc844a1c036d1cb7cf17acd9bbd868ef21a14876a": ("2.0.0", "10.5281/zenodo.25449144"),
        "1f4f27e32e0a204877221315b4a42069c45704a8430f1d0e8a8f352311858b1d": ("2.0.1", "10.5281/zenodo.25866593"),
    }
    for checksum, record in expected.items():
        assert u.identify(checksum) == record
        assert build_parser().parse_args(
            ["verify-deposit", "--data-dir", ".", "--expect-version", record[0]]
        ).expect_version == record[0]
    with pytest.raises(ValueError, match="published"):
        u.identify("0" * 64)
