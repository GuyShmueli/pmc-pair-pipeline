"""Offline tests for unified release invariants."""
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import csv
import pytest

from pmc_pair import unified as u
from pmc_pair.unified_archive import write_component
from pmc_pair.deposit import verify_deposit



def test_complete_has_no_availability_inputs():
    assert not u.METADATA & {"withheld.csv", "licenses.csv", "pair_availability.csv"}
    assert {"attribution.csv", "case_pair_references.csv", "article_disjoint_split.json"} <= u.METADATA


@pytest.mark.parametrize("bad", ["CC BY-ND 4.0", "CC BY-NC-ND 3.0", "CC BY-SA 4.0", "CC BY", "unspecified"])
def test_reject_unlisted_grants(bad):
    with pytest.raises(ValueError):
        u.license_fields({"image_licence": bad, "image_licence_url": "https://example.org/"}, "image")


def test_multiple_licences_and_unversioned_grant():
    data = {"source_licence": "CC BY 2.0|CC BY-NC 4.0",
            "source_licence_url": "https://creativecommons.org/licenses/by/2.0/|https://creativecommons.org/licenses/by-nc/4.0/"}
    u.license_fields(data, "source")
    data["source_licence"] = u.UNVERSIONED
    with pytest.raises(ValueError):
        u.license_fields(data, "source")
    data["source_licence_url"] = "https://creativecommons.org/licenses/by-nc/4.0/"
    with pytest.raises(ValueError):
        u.license_fields(data, "source")
    data["source_licence_url"] = "https://example.org/source#notice"
    u.license_fields(data, "source")


def test_reject_unsupported_versions_and_misdirected_cc0():
    for name, url in [
        ("CC BY 4.5", "https://creativecommons.org/licenses/by/4.5/"),
        ("CC BY-NC-SA 3.5", "https://creativecommons.org/licenses/by-nc-sa/3.5/"),
        ("CC0 1.0", "https://example.org/creativecommons.org/publicdomain/zero/1.0/"),
    ]:
        with pytest.raises(ValueError):
            u.license_fields({"image_licence": name, "image_licence_url": url}, "image")


@pytest.mark.parametrize("pmcid,doi", [
    ("PMC10589024", "10.55729/2000-9666.1204"),
    ("PMC5040568", "10.13107/jocr.2250-0685.422"),
])
def test_documented_alternative_identifiers(pmcid, doi):
    source = "No matching PMID in current PMC XML, NLM crosswalk or PubMed"
    row = dict(pmcid=pmcid, pmid="", doi=doi, pmid_source=source,
               source_url=f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/")
    u.verify_parent_identifier(row)
    for changes in [dict(doi=""), dict(doi="10.1234/other"), dict(pmid_source=""),
                    dict(pmid_source="JATS"), dict(pmid="12345"), dict(pmid=" "),
                    dict(source_url="https://example.org/"), dict(pmcid="PMC999999")]:
        with pytest.raises(ValueError):
            u.verify_parent_identifier({**row, **changes})


def test_require_pmid_outside_documented_exceptions():
    u.verify_parent_identifier(dict(pmcid="PMC123", pmid="42", doi=""))
    for pmid in ("", "unknown", "0", " 42", "-5"):
        with pytest.raises(ValueError):
            u.verify_parent_identifier(dict(pmcid="PMC123", pmid=pmid))
    with pytest.raises(ValueError):
        u.verify_parent_identifier(dict(pmcid="PMC123", pmid="42", pmid_source=u.NO_MATCHING_PMID))


def test_deterministic_component():
    def write(digest):
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            write_component(z, "captions/1_1_1.txt", b"abc", 3, digest)
        return buf.getvalue()
    h = sha256(b"abc").hexdigest()
    assert write(h) == write(h)
    with pytest.raises(ValueError):
        write("0" * 64)


def test_cases_preserve_annotation_order_and_require_corrected_reference(tmp_path):
    names = ["case_pair_id", "annotation_id", "case_a_uid", "case_b_uid", "split", "citing_pmcid", "cited_pmcid", "has_reference"]
    with (tmp_path / "case_pairs.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(names)
        writer.writerow(["1-1|2-1", "qa01", "2-1", "1-1", "test", "PMC1", "PMC2", 1])
    articles = {"PMC1": dict(pmid="11", doi="", source_url="url", reference="A"),
                "PMC2": dict(source_url="url2")}
    def verify(u1, u2):
        with (tmp_path / "case_pair_references.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow("case_pair_id citing_pmcid cited_pmcid pmid doi source_url cited_url reference reference_id".split())
            writer.writerow(["1-1|2-1", u1, u2, "11", "", "url", "url2", "A", "REF"])
        return u.verify_references(tmp_path, [("1_1_1", "2_1_1")], {"1_1_1": "test"}, articles)
    assert verify("PMC1", "PMC2") == (1, 1, 1)
    with pytest.raises(ValueError, match="direction"):
        verify("PMC2", "PMC1")


def test_reject_partial_unified(tmp_path):
    (tmp_path / "attribution.csv").write_text("image_id\n")
    (tmp_path / "SHA256SUMS.txt").write_text("")
    report = verify_deposit(tmp_path)
    assert not report["passed"] and "missing required files" in str(report["problems"])


def test_edition_registry():
    editions = u.editions()
    assert len(set(x[0] for x in editions.values())) == len(editions)
    assert len(set(x[1] for x in editions.values())) == len(editions)
    for fingerprint, (version, doi) in editions.items():
        assert len(bytes.fromhex(fingerprint)) == 32
        assert u.identify(fingerprint) == (version, doi)
    with pytest.raises(ValueError, match="published"):
        u.identify("0" * 64)
