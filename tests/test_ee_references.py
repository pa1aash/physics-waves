"""Tests for scripts/ee_references.py (APA 7 formatting and key selection)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "ee_references", ROOT / "scripts" / "ee_references.py"
)
eer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eer)


def _entry(author: str, **kw: str) -> dict[str, str]:
    base = {
        "ENTRYTYPE": "article",
        "author": author,
        "title": "A study of {R}ossby waves on the sphere",
        "journal": "Journal of Synthetic Tests",
        "year": "2000",
        "volume": "12",
        "number": "3",
        "pages": "45--67",
        "doi": "10.0000/xyz",
    }
    base.update(kw)
    return base


def test_one_author():
    e = _entry('M{\\"u}ller, Hsiao-lan')
    assert eer.apa_reference(e) == (
        "Müller, H.-L. (2000). A study of Rossby waves on the sphere. "
        "*Journal of Synthetic Tests*, *12*(3), 45–67. https://doi.org/10.0000/xyz"
    )
    assert eer.in_text(e) == ("(Müller, 2000)", "Müller (2000)")


def test_two_authors():
    e = _entry("Hayashi, Y.-Y. and Young, W. R.")
    assert eer.apa_reference(e).startswith("Hayashi, Y.-Y., & Young, W. R. (2000). ")
    assert eer.in_text(e) == ("(Hayashi & Young, 2000)", "Hayashi and Young (2000)")


def test_three_plus_authors():
    e = _entry("Paldor, Nathan and Shamir, Ofer and Garfinkel, Chaim. I.")
    assert eer.apa_reference(e).startswith("Paldor, N., Shamir, O., & Garfinkel, C. I. (2000). ")
    assert eer.in_text(e) == ("(Paldor et al., 2000)", "Paldor et al. (2000)")


def test_more_than_twenty_authors_uses_ellipsis():
    names = " and ".join(f"Name{i}, A." for i in range(1, 26))
    text = eer.apa_authors(eer.split_authors(names))
    assert text.count(",") > 19
    assert "Name19, A., . . . Name25, A." in text
    assert "Name20" not in text


def test_sentence_case_keeps_acronyms_and_proper_nouns():
    assert eer.sentence_case("The NCEP/NCAR 40-Year Reanalysis Project") == (
        "The NCEP/NCAR 40-year reanalysis project"
    )
    assert eer.sentence_case("DYNAMIC INSTABILITY OF FLOW") == "Dynamic instability of flow"
    assert eer.sentence_case("Laplace’s Tidal Equations: Part Two") == (
        "Laplace’s tidal equations: Part two"
    )


def test_selected_keys_exist_in_bib():
    bib = eer.parse_bib(eer.BIB_PATH.read_text(encoding="utf-8"))
    missing = [k for k in eer.SELECTED_KEYS if k not in bib]
    assert not missing, missing
    assert set(eer.SELECTED_KEYS) == set(eer.VERIFICATION)
    for c in eer.CLAIMS:
        assert set(c["keys"]) <= set(eer.SELECTED_KEYS)


def test_output_is_deterministic():
    assert eer.build() == eer.build()
