"""Prove that every number in docs/ee/ resolves to a key in results/ledger.json.

Physics first. The EE argues that the beta effect accounts for both westward
Rossby propagation and the onset of jet instability; that argument is only as
good as the numbers it stands on, and a number that cannot be traced to the
computation that made it is an assertion. This check enforces the citation
convention of the evidence pack:

* In Markdown, a quantitative result is written ``value [L:key]``. The key must
  exist in the ledger, and the value must equal the ledger value rounded to the
  number of significant figures shown (booleans as ``yes``/``no``).
* A decimal number, a number in scientific notation, or a percentage that is
  **not** immediately followed by ``[L:key]`` is a violation. Plain integers
  (word budgets, years, wavenumbers, counts of sections) are allowed bare.
  There is no opt-out: a line carrying ``<!-- trace: ignore`` is itself a
  violation.
* In CSV, every row must have a ``ledger_key`` column that resolves, and a
  ``value`` column, if present, must match as above.

Exit status 0 when clean, 1 otherwise. ``--self-test`` runs the negative tests:
a fabricated document with a wrong value, an unknown key and an uncited decimal
must each be caught.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "results" / "ledger.json"
DOCS = ROOT / "docs" / "ee"

NUM = r"[-+−]?(?:\d+(?:\.\d+)?(?:[eE][-+−]?\d+)?|\.\d+)(?:\s*[×x]\s*10\^?\{?[-+−]?\d+\}?)?"
CITED = re.compile(
    rf"({NUM}|yes|no)\s*((?:%|pp|[a-zA-Z⁻¹²³₀Ω ]{{1,12}}?))?\s*\[L:([A-Za-z0-9_.\-]+(?:#unc)?)\]"
)
KEY_ONLY = re.compile(r"\[L:([A-Za-z0-9_.\-]+)(?:#unc)?\]")
BARE = re.compile(
    r"(?<![\w.\-/\[:])([-+−]?\d+\.\d+(?:[eE][-+−]?\d+)?|\d+(?:\.\d+)?\s*%|\d+(?:\.\d+)?[eE][-+−]?\d+)"
)


def _to_float(text: str) -> float:
    t = text.replace("−", "-").replace(" ", "")
    m = re.match(r"([-+]?[\d.]+(?:[eE][-+]?\d+)?)(?:[×x]10\^?\{?([-+]?\d+)\}?)?$", t)
    if not m:
        raise ValueError(text)
    base = float(m.group(1))
    return base * 10 ** int(m.group(2)) if m.group(2) else base


def _sig_figs(text: str) -> int:
    mant = re.split(r"[eE×x]", text.replace("−", "-").lstrip("+-"))[0]
    digits = mant.replace(".", "").lstrip("0")
    return max(len(digits), 1)


def matches(shown: str, value) -> bool:
    if isinstance(value, bool):
        return shown in ("yes", "no") and (shown == "yes") == value
    if shown in ("yes", "no") or value is None:
        return False
    x = _to_float(shown)
    v = float(value)
    if v == 0:
        return x == 0
    sf = _sig_figs(shown)
    # A shown value may be rounded in magnitude only; the sign must agree unless
    # the text states direction in words ("slower by 15.7%"), so allow |v| too.
    for target in (v, abs(v)):
        rounded = float(f"{target:.{sf}g}")
        if math.isclose(x, rounded, rel_tol=1e-9, abs_tol=0.0) or math.isclose(
            abs(x), abs(rounded), rel_tol=1e-9
        ):
            return True
    return False


def _units(text: str):
    """Yield ``(first line number, text)`` for each unit a citation may not span.

    Markdown soft-wraps a paragraph over several source lines, so a value and its
    ``[L:key]`` may sit on different lines; a paragraph (or list item) is joined
    before checking. Table rows and headings are single-line units. Fenced code
    is skipped.
    """
    in_code = False
    buf, start = [], 0
    for i, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            if buf:
                yield start, " ".join(buf)
                buf = []
            continue
        if in_code:
            continue
        new_unit = (
            not stripped
            or stripped.startswith(("|", "#"))
            or re.match(r"^([-*]|\d+\.)\s", stripped)
            or stripped.startswith("**")
        )
        if new_unit and buf:
            yield start, " ".join(buf)
            buf = []
        if not stripped:
            continue
        if stripped.startswith(("|", "#")):
            yield i, stripped
            continue
        if not buf:
            start = i
        buf.append(stripped)
    if buf:
        yield start, " ".join(buf)


def check_markdown(text: str, ledger: dict, name: str) -> list[str]:
    problems = []
    for i, line in _units(text):
        if "<!-- trace: ignore" in line:
            problems.append(f"{name}:{i}: trace opt-out is not permitted in docs/ee")
            continue
        for m in CITED.finditer(re.sub(r"`[^`]*`", " ", line)):
            shown, _, key = m.groups()
            # ``[L:key#unc]`` cites the entry's uncertainty rather than its value.
            field = "uncertainty" if key.endswith("#unc") else "value"
            key = key.removesuffix("#unc")
            if key not in ledger:
                problems.append(f"{name}:{i}: unknown ledger key {key}")
            elif not matches(shown, ledger[key][field]):
                problems.append(
                    f"{name}:{i}: {shown} does not match {key} {field} = {ledger[key][field]}"
                )
        for m in KEY_ONLY.finditer(re.sub(r"`[^`]*`", " ", line)):
            if m.group(1) not in ledger:
                problems.append(f"{name}:{i}: unknown ledger key {m.group(1)}")
        stripped = CITED.sub(" ", line)
        stripped = re.sub(r"`[^`]*`", " ", stripped)  # code spans: paths, commands
        for m in BARE.finditer(stripped):
            problems.append(f"{name}:{i}: uncited number '{m.group(1).strip()}'")
    return problems


def check_csv(text: str, ledger: dict, name: str) -> list[str]:
    problems = []
    reader = csv.DictReader(io.StringIO(text))
    if "ledger_key" not in (reader.fieldnames or []):
        return [f"{name}: no ledger_key column"]
    for i, row in enumerate(reader, start=2):
        key = row["ledger_key"]
        if key not in ledger:
            problems.append(f"{name}:{i}: unknown ledger key {key}")
            continue
        entry = ledger[key]
        if row.get("value") not in (None, ""):
            if not matches(row["value"], entry["value"]):
                problems.append(
                    f"{name}:{i}: {row['value']} does not match {key} = {entry['value']}"
                )
        if row.get("uncertainty") not in (None, ""):
            if entry["uncertainty"] is None or not matches(
                row["uncertainty"], entry["uncertainty"]
            ):
                problems.append(
                    f"{name}:{i}: uncertainty {row['uncertainty']} does not match {key}"
                )
        if "window" in row and (row["window"] or None) != entry.get("window"):
            problems.append(f"{name}:{i}: window does not match {key}")
        for col, text in row.items():
            if col in ("ledger_key", "value", "uncertainty", "window") or not text:
                continue
            for m in BARE.finditer(text):
                problems.append(
                    f"{name}:{i}: uncited number '{m.group(1).strip()}' in column {col}"
                )
    return problems


def run(docs: Path = DOCS, ledger_path: Path = LEDGER) -> list[str]:
    ledger = json.loads(ledger_path.read_text())
    problems = []
    for path in sorted(docs.rglob("*")):
        if path.suffix == ".md":
            problems += check_markdown(path.read_text(), ledger, str(path.relative_to(ROOT)))
        elif path.suffix == ".csv":
            problems += check_csv(path.read_text(), ledger, str(path.relative_to(ROOT)))
    return problems


def self_test() -> int:
    ledger = {
        "a.pct": {"value": -15.7672},
        "b.flag": {"value": False},
        "c.rate": {"value": 2.07484e-05, "uncertainty": 1.25e-06},
    }
    good = (
        "slowed by 15.77% [L:a.pct]; separable: no [L:b.flag]; rate 2.07e-05 s⁻¹ [L:c.rate];"
        " m = 6, 2013."
    )
    cases = {
        "wrong value": "slowed by 15.9% [L:a.pct]",
        "unknown key": "slowed by 15.77% [L:zzz]",
        "uncited decimal": "a rate of 2.07e-05 appears here",
        "uncited percent": "about 48% higher",
        "wrong flag": "separable: yes [L:b.flag]",
        "wrong uncertainty": "+/- 3.1e-07 s⁻¹ [L:c.rate#unc]",
    }
    ok = not check_markdown(good, ledger, "good")
    print(f"self-test good document clean: {ok}")
    for label, doc in cases.items():
        caught = bool(check_markdown(doc, ledger, label))
        print(f"self-test {label} caught: {caught}")
        ok &= caught
    csv_bad = "ledger_key,value\na.pct,-15.9\n"
    caught = bool(check_csv(csv_bad, ledger, "csv"))
    print(f"self-test csv wrong value caught: {caught}")
    ok &= caught
    return 0 if ok else 1


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return self_test()
    problems = run()
    for p in problems:
        print(p)
    n_docs = len([p for p in DOCS.rglob("*") if p.suffix in (".md", ".csv")])
    print(f"ledger trace: {len(problems)} problem(s) across {n_docs} file(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
