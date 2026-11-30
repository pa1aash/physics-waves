"""APA 7 reference list and citation map for the Extended Essay evidence pack.

Reads ``manuscript/references.bib`` (never writes it) and produces:

* ``docs/ee/REFERENCES_APA.md`` -- alphabetical APA 7 reference list, a
  verification-status table and the outstanding bibliographic actions;
* ``docs/ee/CITE_MAP.md`` -- claim/section -> in-text citation map.

Reference text comes only from the bib entry. The verification results
(DOI resolution, Crossref metadata, held/read status) were fetched once on
``FETCH_DATE`` and are stored below as data, so the outputs are reproducible
offline and byte-identical on every run.

Usage::

    python scripts/ee_references.py           # (re)write both files
    python scripts/ee_references.py --check   # exit 1 if either file is stale

Standard library only.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIB_PATH = ROOT / "manuscript" / "references.bib"
OUT_REFS = ROOT / "docs" / "ee" / "REFERENCES_APA.md"
OUT_MAP = ROOT / "docs" / "ee" / "CITE_MAP.md"

FETCH_DATE = "2026-11-30"

# ---------------------------------------------------------------------------
# Selection: the works the essay relies on (docs/ee/*, docs/EE_SCOPE.md, and the
# GAP_STATEMENT works those docs depend on).
# ---------------------------------------------------------------------------
SELECTED_KEYS: tuple[str, ...] = (
    "burns2020",
    "galewsky2004",
    "haurwitz1940b",
    "hayashi1982",
    "hayashi1987",
    "hersbach2020",
    "kalnay1996",
    "kasahara1976",
    "kuo1949",
    "longuethiggins1968",
    "paldor2020",
    "ripa1983",
    "rossby1939",
    "swarztrauber1985",
    "thuburn2000",
    "vasil2019",
    "williamson1992b",
)

# Read-status labels.
READ = "held, read"
READ_REPORT = "held (ORNL/TM-11895 report version, not the journal text), read"
ABSTRACT = "abstract only"
NOT_READ = "verified record, not read"
NOT_HELD = "not held, not read"

# ---------------------------------------------------------------------------
# Verification results, fetched FETCH_DATE.
#   handle   : doi.org handle API responseCode (1 = DOI registered and resolves)
#   doi_http : HTTP status of https://doi.org/<doi> (first hop, no redirects)
#   landing  : final HTTP status after following redirects (curl -sI -L); 403 is a
#              publisher bot block on the landing page, not a DOI failure
#   url_http : for pre-DOI works, HTTP status of the bib `url`
#   crossref : fields of the Crossref work record (api.crossref.org/works/<doi>)
#   read     : held/read status; evidence: where in the repo that status comes from
# ---------------------------------------------------------------------------
VERIFICATION: dict[str, dict] = {
    "burns2020": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 journals.aps.org",
        "crossref": {
            "title": "Dedalus: A flexible framework for numerical simulations with "
            "spectral methods",
            "first_author": "Burns",
            "n_authors": 5,
            "year": 2020,
            "journal": "Physical Review Research",
            "volume": "2",
            "issue": "2",
            "page": None,
            "article_number": "023068",
        },
        "read": READ,
        "evidence": "docs/literature/burns_2020_dedalus.pdf; VERIFIED_POOL.csv read_status=READ",
    },
    "galewsky2004": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 tellusjournal.org",
        "crossref": {
            "title": "An initial-value problem for testing numerical models of the global "
            "shallow-water equations",
            "first_author": "Galewsky",
            "n_authors": 3,
            "year": 2004,
            "journal": "Tellus A: Dynamic Meteorology and Oceanography",
            "volume": "56",
            "issue": "5",
            "page": "429",
            "article_number": None,
        },
        "read": READ,
        "evidence": "docs/literature/galewsky_2004_initial_value_problem.pdf; "
        "literature README 'Confirmed (read)'",
    },
    "haurwitz1940b": {
        "handle": None,
        "doi_http": None,
        "landing": None,
        "url_http": 200,
        "crossref": None,
        "read": NOT_HELD,
        "evidence": "MISSING.md and literature README: NOT held (operator download "
        "pending); CLAIM_MAP [I]. The held file haurwitz_1940a_* is a different paper",
    },
    "hayashi1982": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 www.jstage.jst.go.jp",
        "crossref": {
            "title": "Space-Time Spectral Analysis and its Applications to Atmospheric Waves",
            "first_author": "Hayashi",
            "n_authors": 1,
            "year": 1982,
            "journal": "Journal of the Meteorological Society of Japan. Ser. II",
            "volume": "60",
            "issue": "1",
            "page": "156-171",
            "article_number": None,
        },
        "read": NOT_READ,
        "evidence": "No PDF or notes in repo; VERIFIED_POOL.csv read_status=IDENTIFIER-ONLY",
    },
    "hayashi1987": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 www.cambridge.org",
        "crossref": {
            "title": "Stable and unstable shear modes of rotating parallel flows in "
            "shallow water",
            "first_author": "Hayashi",
            "n_authors": 2,
            "year": 1987,
            "journal": "Journal of Fluid Mechanics",
            "volume": "184",
            "issue": None,
            "page": "477-504",
            "article_number": None,
        },
        "read": NOT_READ,
        "evidence": "Known unobtained. Publisher abstract only (GAP_STATEMENT L5, "
        "RIPA_HAYASHI_YOUNG_NOTES.md); LIMITATIONS L5",
    },
    "hersbach2020": {
        "handle": 1,
        "doi_http": 302,
        "landing": "403 rmets.onlinelibrary.wiley.com (bot block)",
        "crossref": {
            "title": "The ERA5 global reanalysis",
            "first_author": "Hersbach",
            "n_authors": 43,
            "year": 2020,
            "journal": "Quarterly Journal of the Royal Meteorological Society",
            "volume": "146",
            "issue": "730",
            "page": "1999-2049",
            "article_number": None,
        },
        "read": READ,
        "evidence": "docs/literature/hersbach_2020_era5_global_reanalysis.pdf; "
        "VERIFIED_POOL.csv read_status=READ",
    },
    "kalnay1996": {
        "handle": 1,
        "doi_http": 302,
        "landing": "403 journals.ametsoc.org (bot block)",
        "crossref": {
            "title": "The NCEP/NCAR 40-Year Reanalysis Project",
            "first_author": "Kalnay",
            "n_authors": 22,
            "year": 1996,
            "journal": "Bulletin of the American Meteorological Society",
            "volume": "77",
            "issue": "3",
            "page": "437-471",
            "article_number": None,
        },
        "read": READ,
        "evidence": "docs/literature/kalnay_1996_ncep_ncar_reanalysis.pdf; "
        "VERIFIED_POOL.csv read_status=READ",
    },
    "kasahara1976": {
        "handle": 1,
        "doi_http": 302,
        "landing": "403 journals.ametsoc.org (bot block)",
        "crossref": {
            "title": "Normal Modes of Ultralong Waves in the Atmosphere",
            "first_author": "Kasahara",
            "n_authors": 1,
            "year": 1976,
            "journal": "Monthly Weather Review",
            "volume": "104",
            "issue": "6",
            "page": "669-690",
            "article_number": None,
        },
        "read": READ,
        "evidence": "docs/literature/kasahara_1976_normal_modes_ultralong_waves.pdf; "
        "MISSING.md 'OBTAINED'; CLAIM_MAP [R]",
    },
    "kuo1949": {
        "handle": 1,
        "doi_http": 302,
        "landing": "403 journals.ametsoc.org (bot block)",
        "crossref": {
            "title": "DYNAMIC INSTABILITY OF TWO-DIMENSIONAL NONDIVERGENT FLOW IN A "
            "BAROTROPIC ATMOSPHERE",
            "first_author": "Kuo",
            "n_authors": 1,
            "year": 1949,
            "journal": "Journal of Meteorology",
            "volume": "6",
            "issue": "2",
            "page": "105-122",
            "article_number": None,
        },
        "read": READ,
        "evidence": "docs/literature/kuo_1949_dynamic_instability.pdf; CLAIM_MAP [R] §5",
    },
    "longuethiggins1968": {
        "handle": 1,
        "doi_http": 302,
        "landing": "302 rsta.royalsocietypublishing.org (redirect chain ends on legacy host)",
        "crossref": {
            "title": "The Eigenfunctions of Laplace's Tidal Equations over a Sphere",
            "first_author": "Longuet-Higgins",
            "n_authors": 1,
            "year": 1968,
            "journal": "Philosophical Transactions of the Royal Society A: Mathematical, "
            "Physical and Engineering Sciences",
            "volume": "262",
            "issue": "1132",
            "page": "511-607",
            "article_number": None,
        },
        "read": NOT_READ,
        "evidence": "Known unobtained (MISSING.md; GAP_STATEMENT L5; LIMITATIONS L5)",
    },
    "paldor2020": {
        "handle": 1,
        "doi_http": 302,
        "landing": "403 www.tandfonline.com (bot block)",
        "crossref": {
            "title": "Barotropic instability of a zonal jet on the sphere: from "
            "non-divergence through quasi-geostrophy to shallow water",
            "first_author": "Paldor",
            "n_authors": 3,
            "year": 2021,
            "year_online": 2020,
            "journal": "Geophysical &amp; Astrophysical Fluid Dynamics",
            "volume": "115",
            "issue": "1",
            "page": "15-34",
            "article_number": None,
        },
        "read": ABSTRACT,
        "evidence": "Publisher abstract only (GAP_STATEMENT L1/L5; LIMITATIONS L1, L5); "
        "full text not held",
    },
    "ripa1983": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 www.cambridge.org",
        "crossref": {
            "title": "General stability conditions for zonal flows in a one-layer model "
            "on the β-plane or the sphere",
            "first_author": "Ripa",
            "n_authors": 1,
            "year": 1983,
            "journal": "Journal of Fluid Mechanics",
            "volume": "126",
            "issue": None,
            "page": "463-489",
            "article_number": None,
        },
        "read": NOT_READ,
        "evidence": "Known unobtained. Publisher abstract only (GAP_STATEMENT L5, "
        "RIPA_HAYASHI_YOUNG_NOTES.md); LIMITATIONS L5",
    },
    "rossby1939": {
        "handle": None,
        "doi_http": None,
        "landing": None,
        "url_http": 200,
        "crossref": None,
        "read": READ,
        "evidence": "docs/literature/rossby_1939_relation_between_variations.pdf; "
        "CLAIM_MAP [R]; CORPUS_ADEQUACY 'held as a local PDF'",
    },
    "swarztrauber1985": {
        "handle": 1,
        "doi_http": 302,
        "landing": "403 epubs.siam.org (bot block)",
        "crossref": {
            "title": "The Vector Harmonic Analysis of Laplace’s Tidal Equations",
            "first_author": "Swarztrauber",
            "n_authors": 2,
            "year": 1985,
            "journal": "SIAM Journal on Scientific and Statistical Computing",
            "volume": "6",
            "issue": "2",
            "page": "464-491",
            "article_number": None,
        },
        "read": NOT_READ,
        "evidence": "Known unobtained (MISSING.md; GAP_STATEMENT L5; LIMITATIONS L5)",
    },
    "thuburn2000": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 tellusjournal.org",
        "crossref": {
            "title": "Numerical simulations of Rossby–Haurwitz waves",
            "first_author": "Thuburn",
            "n_authors": 2,
            "year": 2000,
            "journal": "Tellus A: Dynamic Meteorology and Oceanography",
            "volume": "52",
            "issue": "2",
            "page": "181",
            "article_number": None,
        },
        "read": READ,
        "evidence": "docs/literature/thuburn_2000_numerical_simulations_rossby_haurwitz.pdf; "
        "README 'Confirmed (read)'",
    },
    "vasil2019": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 linkinghub.elsevier.com",
        "crossref": {
            "title": "Tensor calculus in spherical coordinates using Jacobi polynomials. "
            "Part-I: Mathematical analysis and derivations",
            "first_author": "Vasil",
            "n_authors": 5,
            "year": 2019,
            "journal": "Journal of Computational Physics: X",
            "volume": "3",
            "issue": None,
            "page": "100013",
            "article_number": "100013",
        },
        "read": READ,
        "evidence": "docs/literature/vasil_2019_tensor_calculus_spheres.pdf; "
        "VERIFIED_POOL.csv read_status=READ",
    },
    "williamson1992b": {
        "handle": 1,
        "doi_http": 302,
        "landing": "200 linkinghub.elsevier.com",
        "crossref": {
            "title": "A standard test set for numerical approximations to the shallow "
            "water equations in spherical geometry",
            "first_author": "Williamson",
            "n_authors": 5,
            "year": 1992,
            "journal": "Journal of Computational Physics",
            "volume": "102",
            "issue": "1",
            "page": "211-224",
            "article_number": None,
        },
        "read": READ_REPORT,
        "evidence": "docs/literature/williamson_1992_standard_test_set.pdf is ORNL/TM-11895 "
        "(literature README); test-case definitions agree with the journal article",
    },
}

# Actions that cannot be derived mechanically from bib-vs-Crossref comparison.
MANUAL_ACTIONS: dict[str, list[str]] = {
    "rossby1939": [
        "bib `url` is the journal's index page "
        "(elischolar.library.yale.edu/journal_of_marine_research/), not the article "
        "record; find the article's own landing page or drop the URL",
    ],
    "haurwitz1940b": [
        "full text not held: operator to download from the EliScholar record "
        "(docs/literature/MISSING.md) before citing it as a primary source",
        "docs/ee/LIMITATIONS.md L5 counts five sources without full text; Haurwitz (1940b) "
        "is a sixth if the essay cites it",
    ],
    "hayashi1982": [
        "cited for the space-time (Hayashi) decomposition named in JUSTIFICATION.md, "
        "EE_OUTLINE.md §3 and Figure 6, but not held or read; either obtain it or add it to "
        "the LIMITATIONS L5 count",
    ],
    "galewsky2004": [
        "duplicate bib entry `galewsky2004b` (DOI `10.1111/j.1600-0870.2004.00071.x`) is an "
        "alias: Crossref returns the same work as `10.3402/tellusa.v56i5.14436`; cite "
        "`galewsky2004` only",
    ],
    "williamson1992b": [
        "duplicate bib entry `williamson1992` (DOI `10.1016/0021-9991(92)90060-c`) is a "
        "different Crossref item: J. Comput. Phys. 101(1), 227–228, not the article "
        "(102(1), 211–224); docs/literature/CLAIM_MAP.md and VERIFIED_POOL.csv cite that "
        "wrong DOI as read; cite `williamson1992b`",
    ],
    "paldor2020": [
        "full text not held: the more-than-half figure (LIMITATIONS L1) is from the "
        "abstract; obtain the article or cite it as an abstract",
    ],
}

# ---------------------------------------------------------------------------
# Claim / section -> keys.
# ---------------------------------------------------------------------------
CLAIMS: list[dict] = [
    {
        "claim": "No new theory: every relation used is classical",
        "where": "EE_SCOPE.md § What is not claimed; EE_OUTLINE.md §2",
        "keys": ["rossby1939", "haurwitz1940b", "longuethiggins1968", "kuo1949", "ripa1983"],
    },
    {
        "claim": "Rigid-lid Rossby–Haurwitz angular phase speed −2Ω/[n(n+1)]",
        "where": "EE_OUTLINE.md §2; captions.md Figures 1 and 3; VIVA_NOTES.md §2",
        "keys": ["rossby1939", "haurwitz1940b"],
    },
    {
        "claim": "Free-surface (Hough) modes are slower than Rossby–Haurwitz; "
        "dependence on Lamb's parameter",
        "where": "EE_OUTLINE.md §2 and §4; captions.md Figure 2; LIMITATIONS.md L5",
        "keys": ["kasahara1976", "longuethiggins1968", "swarztrauber1985"],
    },
    {
        "claim": "Rayleigh–Kuo necessary condition for barotropic instability",
        "where": "EE_SCOPE.md § The thesis; EE_OUTLINE.md §2; captions.md Figure 4; "
        "VIVA_NOTES.md §2",
        "keys": ["kuo1949"],
    },
    {
        "claim": "Ripa's sufficient stability condition coincides with Rayleigh–Kuo here",
        "where": "EE_OUTLINE.md §2; captions.md Figure 4; VIVA_NOTES.md §2",
        "keys": ["ripa1983"],
    },
    {
        "claim": "Galewsky jet as the standard barotropic-instability benchmark; balanced "
        "initial condition",
        "where": "JUSTIFICATION.md (Galewsky row); EE_OUTLINE.md §6; captions.md Figure 5",
        "keys": ["galewsky2004"],
    },
    {
        "claim": "Large-amplitude wavenumber-4 Rossby–Haurwitz wave breaks down "
        "(e-folding time as given in the source)",
        "where": "LIMITATIONS.md L3; EE_SCOPE.md L3; JUSTIFICATION.md (initial-condition row)",
        "keys": ["thuburn2000"],
    },
    {
        "claim": "Williamson test cases 2 (steady flow) and 6 (Rossby–Haurwitz wave)",
        "where": "EE_SCOPE.md § What is not claimed; JUSTIFICATION.md (initial-condition row)",
        "keys": ["williamson1992b"],
    },
    {
        "claim": (
            "Nondivergent growth rates exceed shallow-water ones by more than half "
            "at 5–10 km depth"
        ),
        "where": "LIMITATIONS.md L1; EE_SCOPE.md L1",
        "keys": ["paldor2020"],
    },
    {
        "claim": "Divergent (shallow-water) shear-mode stability: H7 not extended to it",
        "where": "EE_SCOPE.md § What is not claimed (H7); JUSTIFICATION.md (shallow-water "
        "row); LIMITATIONS.md L5",
        "keys": ["hayashi1987"],
    },
    {
        "claim": "Sources cited without full text",
        "where": "LIMITATIONS.md L5; EE_SCOPE.md L5",
        "keys": ["longuethiggins1968", "swarztrauber1985", "ripa1983", "hayashi1987", "paldor2020"],
    },
    {
        "claim": "Solver: Dedalus v3, spectral on the sphere (spin-weighted spherical harmonics)",
        "where": "JUSTIFICATION.md (spectral-solver row); EE_SCOPE.md § The thesis",
        "keys": ["burns2020", "vasil2019"],
    },
    {
        "claim": "Space-time (Hayashi) wavenumber–frequency decomposition",
        "where": "JUSTIFICATION.md (Hayashi row); EE_OUTLINE.md §3; captions.md Figure 6; "
        "VIVA_NOTES.md §3",
        "keys": ["hayashi1982"],
    },
    {
        "claim": "Reanalysis data: ERA5 and NCEP/NCAR Reanalysis 1",
        "where": "captions.md Figure 6 (Source); EE_OUTLINE.md §3 and §5; JUSTIFICATION.md; "
        "READY_S3.md; READY_S4.md",
        "keys": ["hersbach2020", "kalnay1996"],
    },
]

# Words kept capitalised when a title is put into sentence case.
PROPER_WORDS = {
    "Dedalus",
    "Earth",
    "Haurwitz",
    "Jacobi",
    "Laplace",
    "Rossby",
}

# ---------------------------------------------------------------------------
# BibTeX parsing
# ---------------------------------------------------------------------------


def _read_braced(text: str, i: int) -> tuple[str, int]:
    """Return the content of the brace group opening at text[i] and the index after it."""
    depth = 0
    start = i + 1
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start:i], i + 1
        i += 1
    raise ValueError("unbalanced braces in bib file")


def parse_bib(text: str) -> dict[str, dict[str, str]]:
    """Parse a BibTeX string into {key: {field: raw value, 'ENTRYTYPE': type}}."""
    entries: dict[str, dict[str, str]] = {}
    for m in re.finditer(r"@(\w+)\s*\{", text):
        etype = m.group(1).lower()
        if etype in {"comment", "string", "preamble"}:
            continue
        body, _ = _read_braced(text, m.end() - 1)
        key, _, rest = body.partition(",")
        fields: dict[str, str] = {"ENTRYTYPE": etype}
        i = 0
        while i < len(rest):
            fm = re.compile(r"\s*([A-Za-z_-]+)\s*=\s*").match(rest, i)
            if not fm:
                i += 1
                continue
            name = fm.group(1).lower()
            j = fm.end()
            if j < len(rest) and rest[j] == "{":
                value, j = _read_braced(rest, j)
            elif j < len(rest) and rest[j] == '"':
                k = rest.index('"', j + 1)
                value, j = rest[j + 1 : k], k + 1
            else:
                vm = re.compile(r"[^,\s]+").match(rest, j)
                value, j = (vm.group(0), vm.end()) if vm else ("", j)
            fields[name] = value
            i = j
        entries[key.strip()] = fields
    return entries


_COMBINING = {
    "'": "́",
    "`": "̀",
    "^": "̂",
    '"': "̈",
    "~": "̃",
    "=": "̄",
    ".": "̇",
    "u": "̆",
    "v": "̌",
    "H": "̋",
    "c": "̧",
    "k": "̨",
}
_SPECIAL = {
    r"\ss": "ß",
    r"\o": "ø",
    r"\O": "Ø",
    r"\aa": "å",
    r"\AA": "Å",
    r"\ae": "æ",
    r"\AE": "Æ",
    r"\l": "ł",
    r"\L": "Ł",
}


def clean_latex(value: str) -> str:
    """Convert LaTeX accents/escapes and HTML entities to plain Unicode text."""
    s = value

    def accent(m: re.Match) -> str:
        return m.group(2) + _COMBINING[m.group(1)]

    s = re.sub(r"\{?\\([`'^\"~=.uvHck])\s*\{?\s*([A-Za-z])\s*\}?\}?", accent, s)
    for macro, char in _SPECIAL.items():
        s = re.sub(r"\{?" + re.escape(macro) + r"(?![A-Za-z])\s*\}?", char, s)
    s = s.replace(r"\&", "&").replace(r"\%", "%").replace(r"\_", "_")
    s = html.unescape(s)
    s = s.replace("~", " ").replace("{", "").replace("}", "")
    s = re.sub(r"\s+", " ", s).strip()
    return unicodedata.normalize("NFC", s)


def split_authors(raw: str) -> list[tuple[str, str]]:
    """Split a bib author field into (surname, given) pairs; 'others' -> ('others', '')."""
    parts: list[str] = []
    depth, buf, i = 0, "", 0
    while i < len(raw):
        c = raw[i]
        depth += c == "{"
        depth -= c == "}"
        if depth == 0 and raw[i : i + 5].lower() == " and ":
            parts.append(buf)
            buf, i = "", i + 5
            continue
        buf += c
        i += 1
    parts.append(buf)
    out = []
    for p in parts:
        p = clean_latex(p)
        if p.lower() == "others":
            out.append(("others", ""))
        elif "," in p:
            sur, _, given = p.partition(",")
            out.append((sur.strip(), given.strip()))
        else:
            toks = p.split()
            out.append((toks[-1], " ".join(toks[:-1])))
    return out


def initials(given: str) -> str:
    """'Hsiao-lan' -> 'H.-L.', 'Chaim. I.' -> 'C. I.', 'Y.-Y.' -> 'Y.-Y.'."""
    out = []
    for tok in re.sub(r"\.(?!-)", ". ", given).split():
        segs = [s for s in tok.split("-") if s.strip(".")]
        if segs:
            out.append("-".join(s.strip(".")[0].upper() + "." for s in segs))
    return " ".join(out)


# ---------------------------------------------------------------------------
# APA formatting
# ---------------------------------------------------------------------------


def apa_authors(authors: list[tuple[str, str]]) -> str:
    names = [f"{s}, {initials(g)}" if g else s for s, g in authors if s != "others"]
    if len(names) == 1:
        return names[0]
    if len(names) <= 20:
        return ", ".join(names[:-1]) + ", & " + names[-1]
    return ", ".join(names[:19]) + ", . . . " + names[-1]


def _segment_case(seg: str, capitalise: bool) -> str:
    core = re.sub(r"[’']s$", "", seg).strip(".,:;?!()")
    if not core:
        return seg
    keep = (
        core in PROPER_WORDS
        or any(ch.isdigit() for ch in core)
        and any(ch.isalpha() for ch in core)
        or sum(ch.isupper() for ch in core) > 1
        or (len(core) == 1 and core.isupper() and not capitalise)
    )
    if keep:
        return seg
    low = seg.lower()
    if capitalise:
        for idx, ch in enumerate(low):
            if ch.isalpha():
                return low[:idx] + ch.upper() + low[idx + 1 :]
    return low


def sentence_case(title: str) -> str:
    letters = [c for c in title if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        title = title.lower()
    words = title.split(" ")
    out = []
    start = True
    for w in words:
        segs = re.split(r"([-–])", w)
        new = []
        first_seg = True
        for seg in segs:
            if seg in {"-", "–"}:
                new.append(seg)
                continue
            new.append(_segment_case(seg, start and first_seg))
            first_seg = False
        out.append("".join(new))
        start = w.endswith((":", ".", "?", "!"))
    return " ".join(out)


def apa_reference(entry: dict[str, str]) -> str:
    """APA 7 reference-list text for a journal article (Markdown italics)."""
    authors = apa_authors(split_authors(entry.get("author", "")))
    year = clean_latex(entry.get("year", "n.d."))
    title = sentence_case(clean_latex(entry.get("title", "")))
    if not title.endswith(("?", "!", ".")):
        title += "."
    journal = clean_latex(entry.get("journal", ""))
    src = f"*{journal}*"
    vol = clean_latex(entry.get("volume", ""))
    num = clean_latex(entry.get("number", ""))
    pages = clean_latex(entry.get("pages", "")).replace("--", "–").replace("-", "–")
    if vol:
        src += f", *{vol}*" + (f"({num})" if num else "")
    if pages:
        src += f", {pages}"
    src += "."
    ref = f"{authors} ({year}). {title} {src}"
    doi = entry.get("doi", "").strip()
    url = entry.get("url", "").strip()
    if doi:
        ref += f" https://doi.org/{doi}"
    elif url:
        ref += f" {url}"
    return ref


def _surnames(entry: dict[str, str]) -> list[str]:
    return [s for s, _ in split_authors(entry.get("author", "")) if s != "others"]


def in_text(entry: dict[str, str]) -> tuple[str, str]:
    """(parenthetical, narrative) APA 7 author-date forms."""
    sn = _surnames(entry)
    year = clean_latex(entry.get("year", "n.d."))
    if len(sn) == 1:
        return f"({sn[0]}, {year})", f"{sn[0]} ({year})"
    if len(sn) == 2:
        return f"({sn[0]} & {sn[1]}, {year})", f"{sn[0]} and {sn[1]} ({year})"
    return f"({sn[0]} et al., {year})", f"{sn[0]} et al. ({year})"


def sort_key(entry: dict[str, str]) -> tuple:
    def fold(s: str) -> str:
        s = unicodedata.normalize("NFKD", s)
        return "".join(c for c in s if c.isalnum()).casefold()

    names = tuple((fold(s), fold(g)) for s, g in split_authors(entry.get("author", "")))
    return names, entry.get("year", "")


def md_escape(s: str) -> str:
    return s.replace("<", "\\<").replace(">", "\\>")


# ---------------------------------------------------------------------------
# Verification and outstanding actions
# ---------------------------------------------------------------------------


def _norm(s: str) -> str:
    s = html.unescape(clean_latex(s)).replace("’", "'")
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^0-9a-z]", "", s.casefold())


def _fmt_pages(cr: dict) -> str:
    vol = cr.get("volume") or ""
    iss = f"({cr['issue']})" if cr.get("issue") else ""
    pg = cr.get("page") or ""
    pg = pg.replace("-", "–")
    if cr.get("article_number"):
        pg = f"Article {cr['article_number']}"
    return f"{vol}{iss}, {pg}".strip(", ")


def compare(key: str, entry: dict[str, str]) -> dict:
    """Bib-vs-Crossref comparison and the derived outstanding actions for one key."""
    v = VERIFICATION[key]
    cr = v.get("crossref")
    actions: list[str] = []
    res = {"year": "n/a", "author": "n/a", "title": "n/a"}
    bib_authors = split_authors(entry.get("author", ""))
    if not entry.get("doi"):
        actions.append("no DOI in bib (pre-DOI work); no Crossref record to check against")
    if any(s == "others" for s, _ in bib_authors):
        actions.append("author list truncated with 'and others'")
    if cr:
        by = int(clean_latex(entry.get("year", "0")) or 0)
        res["year"] = "match" if by == cr["year"] else f"MISMATCH (bib {by}, Crossref {cr['year']})"
        if by != cr["year"]:
            extra = f"; online {cr['year_online']}" if cr.get("year_online") else ""
            actions.append(
                f"year: bib {by}, Crossref issue year {cr['year']}{extra}; APA uses the "
                f"year of the issue"
            )
        fa = bib_authors[0][0] if bib_authors else ""
        res["author"] = "match" if _norm(fa) == _norm(cr["first_author"]) else "MISMATCH"
        if res["author"] != "match":
            actions.append(f"first author: bib '{fa}', Crossref '{cr['first_author']}'")
        res["title"] = (
            "match" if _norm(entry.get("title", "")) == _norm(cr["title"]) else "MISMATCH"
        )
        if res["title"] != "match":
            actions.append("title differs from Crossref")
        n_bib = len([a for a in bib_authors if a[0] != "others"])
        if n_bib < cr["n_authors"]:
            actions.append(
                f"author list truncated: bib has {n_bib}, Crossref lists {cr['n_authors']}"
            )
        missing = [f for f in ("volume", "pages") if not entry.get(f)]
        if cr.get("issue") and not entry.get("number"):
            missing.insert(1, "number (issue)")
        if missing:
            actions.append(
                f"bib lacks {', '.join(missing)} (Crossref: {_fmt_pages(cr)})"
                + (
                    "; Crossref gives first page only, take the range from the article"
                    if cr.get("page") and "-" not in cr["page"] and not cr.get("article_number")
                    else ""
                )
            )
        if "&amp;" in entry.get("journal", ""):
            actions.append("journal field contains the HTML entity '&amp;'")
        bj = clean_latex(entry.get("journal", ""))
        cj = html.unescape(cr["journal"])
        if _norm(bj) != _norm(cj):
            actions.append(f"journal: bib '{bj}', Crossref '{cj}'")
        elif bj.casefold() != cj.casefold():
            actions.append(f"journal name punctuation: bib '{bj}', Crossref '{cj}'")
    actions.extend(MANUAL_ACTIONS.get(key, []))
    res["actions"] = actions
    return res


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

HEADER_NOTE = (
    "<!-- Generated by scripts/ee_references.py from manuscript/references.bib. "
    "Do not edit by hand; rerun the script. -->\n"
)


def load_selected(bib: dict[str, dict[str, str]]) -> list[tuple[str, dict[str, str]]]:
    missing = [k for k in SELECTED_KEYS if k not in bib]
    if missing:
        raise SystemExit(f"selected keys not in references.bib: {missing}")
    return sorted(((k, bib[k]) for k in SELECTED_KEYS), key=lambda kv: sort_key(kv[1]))


def render_references(bib: dict[str, dict[str, str]]) -> str:
    rows = load_selected(bib)
    comps = {k: compare(k, e) for k, e in rows}
    lines = [
        HEADER_NOTE,
        "# References (APA 7)\n",
        f"{len(rows)} works. Reference text is taken only from `manuscript/references.bib`; "
        f"verification data were fetched on {FETCH_DATE} (Crossref API and doi.org) and are "
        "stored in `scripts/ee_references.py`. Entries marked ‡ are incomplete or "
        "inconsistent in the bib file: do not paste them into the essay until the matching "
        "outstanding action below is closed.\n",
        "## Reference list\n",
    ]
    for k, e in rows:
        mark = " ‡" if comps[k]["actions"] else ""
        ref = apa_reference(e)
        head, _, link = ref.rpartition(" ")
        # Links go in code spans: DOI suffixes such as "2.0.co;2" are not results,
        # and scripts/ledger_trace.py skips code spans only.
        if link.startswith("http"):
            lines.append(md_escape(head) + f" `{link}`" + mark + "\n")
        else:
            lines.append(md_escape(ref) + mark + "\n")
    lines += [
        "## Verification status\n",
        "DOI resolves: doi.org handle-API response code (1 = registered) and HTTP status of "
        "`https://doi.org/<doi>`, then the landing page after redirects (403 is a publisher "
        "bot block on the landing page, not a DOI failure). Crossref match compares year, "
        "first-author surname and title with the bib entry.\n",
        "| Key | DOI / URL | DOI resolves | Crossref year | Crossref 1st author "
        "| Crossref title | Held / read | Evidence |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for k, e in sorted(rows, key=lambda kv: kv[0]):
        v = VERIFICATION[k]
        c = comps[k]
        if e.get("doi"):
            ident = f"`{e['doi']}`"
            res = f"yes (handle {v['handle']}; doi.org {v['doi_http']}; landing {v['landing']})"
        else:
            ident = f"URL {e.get('url', '')}"
            res = f"no DOI; URL HTTP {v['url_http']}"
        lines.append(
            f"| `{k}` | {ident} | {res} | {c['year']} | {c['author']} | {c['title']} "
            f"| {v['read']} | {v['evidence']} |"
        )
    counts: dict[str, int] = {}
    for k, _ in rows:
        counts[VERIFICATION[k]["read"]] = counts.get(VERIFICATION[k]["read"], 0) + 1
    lines.append("")
    lines.append(
        "Summary: "
        + "; ".join(f"{lab}: {n}" for lab, n in sorted(counts.items()))
        + ". Works marked “verified record, not read” may be cited only as a "
        "secondary citation (“as cited in” a source the project has read) or not at "
        "all. Paldor et al. (2020) is read from its abstract only.\n"
    )
    lines.append("## Outstanding actions\n")
    lines.append(
        "Bibliographic gaps in `manuscript/references.bib` (not repaired here) and "
        "source-holding actions.\n"
    )
    for k, _e in rows:
        for a in comps[k]["actions"]:
            lines.append(f"- `{k}`: {md_escape(a)}")
    lines.append("")
    return "\n".join(lines)


def render_cite_map(bib: dict[str, dict[str, str]]) -> str:
    lines = [
        HEADER_NOTE,
        "# Citation map (APA 7 author-date)\n",
        "Each claim the essay makes from the literature, where it appears in the evidence "
        "pack, and the in-text citation to use. Read status is from "
        "`docs/ee/REFERENCES_APA.md`.\n",
        "| Claim | Appears in | Parenthetical | Narrative | Read status / caution |",
        "|---|---|---|---|---|",
    ]
    for c in CLAIMS:
        par, nar, cau = [], [], []
        for k in c["keys"]:
            p, n = in_text(bib[k])
            nar.append(n)
            status = VERIFICATION[k]["read"]
            if status == NOT_READ:
                cau.append(f"{n}: {status}; secondary citation only, or omit")
            elif status == ABSTRACT:
                cau.append(f"{n}: {status}; say so in the text")
            elif status == NOT_HELD:
                cau.append(f"{n}: {status}; bibliographic attribution only")
            else:
                cau.append(f"{n}: {status}")
        # APA 7: several works in one parenthesis are ordered as in the reference list.
        for k in sorted(c["keys"], key=lambda key: sort_key(bib[key])):
            par.append(in_text(bib[k])[0][1:-1])
        lines.append(
            f"| {c['claim']} | {c['where']} | ({'; '.join(par)}) | {'; '.join(nar)} "
            f"| {'<br>'.join(cau)} |"
        )
    lines += [
        "",
        "## Per-work in-text forms\n",
        "| Key | Parenthetical | Narrative |",
        "|---|---|---|",
    ]
    for k, e in load_selected(bib):
        p, n = in_text(e)
        lines.append(f"| `{k}` | {p} | {n} |")
    lines.append("")
    return "\n".join(lines)


def build() -> dict[Path, str]:
    bib = parse_bib(BIB_PATH.read_text(encoding="utf-8"))
    return {OUT_REFS: render_references(bib), OUT_MAP: render_cite_map(bib)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if outputs are stale")
    args = ap.parse_args(argv)
    outputs = build()
    if args.check:
        stale = [
            str(p.relative_to(ROOT))
            for p, t in outputs.items()
            if not p.exists() or p.read_text(encoding="utf-8") != t
        ]
        if stale:
            print("stale: " + ", ".join(stale))
            return 1
        print("up to date")
        return 0
    for p, t in outputs.items():
        p.write_text(t, encoding="utf-8")
        print(f"wrote {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
