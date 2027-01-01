"""Verify the complete, reference-only PMC-PaIR deposit using its retained split."""
import hashlib
import json
import re
from collections import Counter, defaultdict

from .article_disjoint_split import PAIR_DIGEST, digest, read_split, split_problems
from .config import PUBLISHED_SPLIT_SHA256
from .deposit import (_require, _json, _rows, _pairs, _article, _case, _labels,
                      _archives, _checksums, ARCHIVE_NAME, SHA256)

METADATA = frozenset("""
image_pairs.json image_labels.jsonl label_taxonomy.json article_disjoint_split.json
case_pairs.csv case_pair_references.csv file_manifest.csv release_summary.json
attribution.csv attribution_articles.csv contribution_credits.csv descriptor_credits.csv
README.txt LICENSE.md
""".split())
# The 18 entries bind the complete download, including credits, to this exact edition.
PUBLISHED_CHECKSUMS_SHA256 = "f7a54da9f3403ce2431b22bdc844a1c036d1cb7cf17acd9bbd868ef21a14876a"
V201_CHECKSUMS_SHA256 = "1f4f27e32e0a204877221315b4a42069c45704a8430f1d0e8a8f352311858b1d"


def editions():
    """Index approved deposits by the hash of the *entire* downloaded checksum list."""
    return {
        V201_CHECKSUMS_SHA256: ("2.0.1", "10.5281/zenodo.25866593"),
        PUBLISHED_CHECKSUMS_SHA256: ("2.0.0", "10.5281/zenodo.25449144"),
    }


def identify(checksum_sha256):
    try:
        return editions()[checksum_sha256]
    except KeyError:
        raise ValueError("SHA256SUMS.txt does not match a published PMC-PaIR v2 inventory") from None

UNVERSIONED = "CC BY-NC (version not stated)"


def complete(row, fields):
    _require(all(row[f].strip() for f in fields.split()), f"Missing value among {fields}")


def license_fields(row, prefix):
    terms = row[prefix + "_licence"].split("|")
    urls = row[prefix + "_licence_url"].split("|")
    _require(len(terms) == len(urls), "Source term and URL counts differ")
    for term, url in zip(terms, urls):
        _require(url.startswith(("https://", "http://")), "Source URL missing")
        if term == UNVERSIONED:
            _require("creativecommons.org/" not in url, "Use the direct unversioned notice")
            continue
        m = re.fullmatch(r"CC (BY(?:-NC(?:-SA)?)?) (2\.[05]|[34]\.0)", term)
        if term == "CC0 1.0":
            _require(url.split("://", 1)[1].rstrip("/") == "creativecommons.org/publicdomain/zero/1.0", "Wrong CC0 URL")
        else:
            _require(m is not None, f"Unrecognized or unsupported term {term!r}")
            path = "creativecommons.org/licenses/" + m.group(1).lower() + "/" + m.group(2)
            _require(url.split("://", 1)[1].rstrip("/") == path, "Licence URL conflicts with term")


# The two verified publications lack a matching PubMed record in this edition.
NO_MATCHING_PMID = "No matching PMID in current PMC XML, NLM crosswalk or PubMed"
PMCID_DOI_WITHOUT_PMID = {
    "PMC10589024": "10.55729/2000-9666.1204",
    "PMC5040568": "10.13107/jocr.2250-0685.422",
}


def verify_parent_identifier(row):
    pmcid = row["pmcid"]
    doi = PMCID_DOI_WITHOUT_PMID.get(pmcid)
    if doi is None:
        _require(re.fullmatch(r"[1-9][0-9]*", row["pmid"]) is not None
                 and row.get("pmid_source") != NO_MATCHING_PMID, "Missing or inconsistent PMID")
        return
    _require(row["pmid"] == "" and row.get("pmid_source") == NO_MATCHING_PMID
             and row.get("doi") == doi
             and row["source_url"] == f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/",
             f"Invalid alternative identifiers or PMID source for {pmcid}")


def verify_credits(root, images, ordered):
    articles = {}
    required = "pmcid authors article_title journal publication_year source_url reference"
    for r in _rows(root / "attribution_articles.csv", required.split() + ["pmid", "doi"]):
        verify_parent_identifier(r)
        complete(r, required)
        license_fields(r, "article")
        _require(r["pmcid"] not in articles, "Duplicate parent article")
        articles[r["pmcid"]] = r
    _require(set(articles) == {_article(i) for i in images}, "Parent article coverage")
    credits, need, saw = {}, set(), set()
    for r in _rows(root / "attribution.csv", ["image_id", "figure_identifier", "pmcid"]):
        i = r["image_id"]
        _require(i in images and i not in credits and r["pmcid"] == _article(i), "Image credit key")
        _require(all(r[k] == v for k, v in articles[r["pmcid"]].items()), "Inconsistent parent fields")
        complete(r, "attribution_text figure_identifier modification_information copyright_and_credit_notices")
        for prefix in ("source", "caption"):
            license_fields(r, prefix)
            if "|" in r[prefix + "_licence"]:
                need.add(i)
            if r[prefix + "_licence"] == UNVERSIONED:
                complete(r, "licence_evidence_url additional_source_credit")
        credits[i] = (r["figure_identifier"], r["source_url"])
    _require(set(credits) == images, "Image credit coverage")
    keys = set()
    for r in _rows(root / "contribution_credits.csv", ["image_id", "containing_article"]):
        i = r["image_id"]
        _require(i in images and r["containing_article"] == _article(i), "Contribution source")
        complete(r, "authors title journal year source_url original_figure panel_scope original_credit "
                    "copyright_notice modification_information relation")
        license_fields(r, "source")
        key = i, r["source_url"], r["original_figure"]
        _require(key not in keys, "Duplicate contribution")
        keys.add(key)
        saw.add(i)
    _require(need <= saw, "Missing separate credit for mixed terms")
    for r in _rows(root / "descriptor_credits.csv", ["pair_id", "field"]):
        _require(r["pair_id"] in ordered and r["field"] in ("anatomy", "diagnosis", "modality"), "Descriptor credit")
        complete(r, "pmcid authors source_url reference")
        license_fields(r, "source")
    return articles, credits, len(keys)


def verify_references(root, pairs, split, articles):
    expected = {"|".join(sorted("-".join(_case(i)) for i in p)): split[p[0]] for p in pairs}
    seen, annotations, refs = set(), set(), {}
    fields = "case_pair_id annotation_id case_a_uid case_b_uid split citing_pmcid cited_pmcid has_reference".split()
    for r in _rows(root / "case_pairs.csv", fields):
        key = r["case_pair_id"]
        _require(set(r) == set(fields) and key not in seen and expected[key] == r["split"], "Case key or split")
        _require(sorted([r["case_a_uid"], r["case_b_uid"]]) == key.split("|"), "Case roles")
        _require(r["annotation_id"] and r["annotation_id"] not in annotations, "Duplicate annotation")
        annotations.add(r["annotation_id"])
        seen.add(key)
        u, v = r["citing_pmcid"], r["cited_pmcid"]
        _require({u, v} == {"PMC" + i.split("-")[0] for i in key.split("|")} and u != v, "Citation endpoints")
        _require(r["has_reference"] in ("0", "1"), "Reference flag")
        if r["has_reference"] == "1":
            refs[key] = u, v
    _require(seen == set(expected), "Case coverage")
    seen, citing = set(), set()
    fields = "case_pair_id citing_pmcid cited_pmcid pmid doi source_url cited_url reference reference_id".split()
    for r in _rows(root / "case_pair_references.csv", fields):
        key = r["case_pair_id"]
        _require(set(r) == set(fields) and key not in seen, "Unexpected reference field or repeated key")
        u, v = refs[key]
        _require((u, v) == (r["citing_pmcid"], r["cited_pmcid"]), "Citation direction")
        _require(all(r[k] == articles[u][k] for k in ("source_url", "pmid", "doi", "reference"))
                 and r["cited_url"] == articles[v]["source_url"], "Reference join")
        seen.add(key)
        citing.add(u)
    _require(seen == set(refs), "Missing references")
    return len(expected), len(seen), len(citing)


def verify(root, split_file, result):
    counts = result["counts"]
    raw = (root / "SHA256SUMS.txt").read_bytes()
    _require(raw.strip(), "SHA256SUMS.txt: missing required files")
    fingerprint = hashlib.sha256(raw).hexdigest()
    version, doi = identify(fingerprint)
    inventory = _checksums(root, METADATA, fingerprint)
    _require(all(n in METADATA or ARCHIVE_NAME.fullmatch(n) for n in inventory), "Unexpected metadata")
    summary = _json(root / "release_summary.json")
    _require(summary["dataset_name"] == "PMC-PaIR" and summary["version"] == version
             and summary["doi"] == doi and summary["doi_url"] == f"https://doi.org/{doi}",
             "Unexpected dataset version or DOI")
    _require(summary["license_metadata_id"] == "cc-by-nc-sa-4.0", "Unexpected licence identifier")
    _require(summary["original_file_bytes_preserved"] is True, "Expected original file bytes")
    _require(summary["citation_packaging"] == "references_only", "Reference-only citation packaging required")
    _require(summary["split_policy"] == "retained_article_disjoint", "Retained assignments required")
    _require(summary["split_file"] == "article_disjoint_split.json", "Unexpected split file")
    _require(summary["license_url"] == "https://creativecommons.org/licenses/by-nc-sa/4.0/",
             "Collection licence URL mismatch")
    _require(summary["schema"] == "pmc-pair-unified-1" and summary["license"] == "CC-BY-NC-SA-4.0",
             "Unexpected release schema or collection licence")
    records, pairs, images = _pairs(root, counts)
    ordered = ["|".join(r["pair_id"]) for r in records]
    _require(digest(ordered) == PAIR_DIGEST == summary["pair_ids_sha256"], "Unapproved pair membership or order")
    _require(digest(sorted(images)) == summary["eligible_ids_sha256"], "Image digest mismatch")
    _require(all(_article(i) != _article(j) for i, j in pairs), "Same-article positive")
    _require(inventory["article_disjoint_split.json"] == PUBLISHED_SPLIT_SHA256, "Split fingerprint mismatch")
    split = read_split(root / "article_disjoint_split.json")
    errors = split_problems(split, images, pairs)
    _require(not errors, f"Split conflicts {errors[:3]}")
    if split_file is not None:
        _require(read_split(split_file) == split, "External split differs from retained assignments")
    counts.update(verified_top_level_files=len(inventory), split_images=dict(Counter(split.values())))
    result.update(version=version, doi=doi, checksum_list_sha256=fingerprint)
    _require(set(summary["splits"]) == {"train", "val", "test"}, "Unexpected split keys")
    for part in ("train", "val", "test"):
        q = summary["splits"][part]
        _require(sum(split[i] == part for i, _ in pairs) == q["pairs"]
                 and q["articles"] == len({_article(i) for i in images if split[i] == part})
                 and q["images"] == counts["split_images"][part], f"{part} summary")
    articles, credits, components = verify_credits(root, images, set(ordered))
    cases, refs, citing = verify_references(root, pairs, split, articles)
    counts.update(source_articles=len(articles), image_credits=len(credits), contributions=components,
                  case_records=cases, citation_references=refs, distinct_citing_articles=citing)
    groups = {r["archive"]: r for r in summary["archives"]}
    _require(len(groups) == len(summary["archives"]) == summary["archive_count"]
             and groups.keys() == inventory.keys() - METADATA, "Archive inventory mismatch")
    expected, seen = defaultdict(dict), set()
    for r in _rows(root / "file_manifest.csv", ["image_id", "archive", "pmcid"]):
        i, z = r["image_id"], r["archive"]
        _require(i in images and i not in seen and z in groups and r["pmcid"] == _article(i), "File key")
        _require((r["figure_xml_id"], r["source_article_url"]) == credits[i], "Figure credit mismatch")
        seen.add(i)
        for kind, ext in (("image", "jpg"), ("caption", "txt")):
            name = f"{kind}s/{i}.{ext}"
            h = r[kind + "_sha256"]
            n = int(r[kind + "_size_bytes"])
            _require(r[kind + "_path"] == name and n > 0 and SHA256.fullmatch(h), "Component identity mismatch")
            expected[z][name] = (n, h, kind)
    _require(seen == images and expected.keys() == groups.keys(), "Manifest membership")
    for name, group in groups.items():
        _require(group["entries"] == 2 * group["images"] == len(expected[name]),
                 f"Archive member count mismatch for {name}")
        _require(group["sha256"] == inventory[name] and group["bytes"] == (root / name).stat().st_size,
                 "Archive checksum or size mismatch")
    _require(sum(g["bytes"] for g in groups.values()) == summary["archive_bytes"], "Archive byte total")
    captions = _archives(root, groups, expected, counts)
    _require(captions.keys() == images, "Incomplete caption coverage")
    _labels(root, records, images, counts, captions)
    with (root / "image_labels.jsonl").open(encoding="utf-8") as f:
        by_split = Counter()
        for line in f:
            r = json.loads(line)
            by_split[split[r["image_id"]]] += sum(map(len, r["labels"].values()))
        counts["label_assignments"] = sum(by_split.values())
        for part, details in summary["splits"].items():
            _require(by_split[part] == details["label_assignments"], f"{part} label count mismatch")
    for field in ("source_articles", "image_credits", "case_records", "citation_references",
                  "distinct_citing_articles", "contributions", "label_assignments"):
        _require(summary[field] == counts[field], f"{field} summary")
    _require(summary["annotation_image_ids"] == summary["included_images"] ==
             summary["included_captions"] == len(images) and summary["annotation_pairs"] == len(pairs)
             and counts["verified_zip_members"] == summary["zip_entries"] == len(images)*2, "Totals mismatch")
    result.update(split_checked=True, passed=True, additional_integrity_only_files=[])
    return result
