"""EE evidence: how the onset of jet instability moves when beta is changed.

Physics first. In the Galewsky jet family (peak speed ``S x 80 m/s``) the
spherical absolute-vorticity gradient first reverses at ``S_RK = 0.0688`` at
Earth's rotation rate, and growth that survives the 480/640 resolution test is
present by ``S = 0.115`` (``scripts/ee_jet_gap.py``). To ask how far beta sets
the onset, the rotation rate is multiplied by 0.5 and by 2 while the jet profile
is held fixed in physical units, so that beta = 2 Omega cos(phi) / a halves or
doubles and only the shear scan moves.

What is predicted. ``dQ/dy = beta - curvature``; the curvature is linear in S
and independent of Omega, so the Rayleigh-Kuo threshold is exactly proportional
to Omega. The nondivergent linear vorticity equation is also homogeneous of
degree one in (Omega, S) jointly: f, the jet's angular velocity and dQ/dy all
scale by k when Omega and S both scale by k, so every eigenvalue scales by k.
The onset shear should therefore also be proportional to Omega, and the ratio of
the Rayleigh-Kuo threshold to the onset shear should not depend on beta. The
scan tests that numerically, with the same acceptance rule as the Earth scan
(growth rate changes by < 0.1 % between degrees 480 and 640), and compares each
rate with the Earth scan at ``S / factor``.

Each rotation factor is one invocation (each stays under ten minutes):

    python scripts/ee_jet_beta.py --factor 0.5
    python scripts/ee_jet_beta.py --factor 2

Writes (merges into) ``results/ee/jet_beta.json``. Nothing integrates in time.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import time
from pathlib import Path

import numpy as np

from src.analysis.stability_evp import EARTH
from src.solver.initial_conditions.jet_family import critical_shear_parameter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "jet_beta.json"
EARTH_GAP = ROOT / "results" / "ee" / "jet_gap.json"

# Shear grids. The Earth scan resolves the onset with steps of 0.005 between
# S = 0.10 and 0.165; these grids use the same relative step near the onset
# (0.0025 at half the rotation rate, 0.005 at twice) so that every Earth S value
# there, scaled by the factor, is also on the new grid. They start just above the
# Rayleigh-Kuo threshold of each rotation rate (0.0344 and 0.1376). At twice the
# rotation rate a uniform 0.005 grid from 0.14 does not finish within the
# ten-minute limit per run, so below S = 0.20 the step is 0.02 (Earth S = 0.07,
# 0.08, 0.09 and 0.10, all without resolved growth).
GRIDS = {
    0.5: tuple(np.round(np.arange(0.035, 0.0751, 0.0025), 6)),
    2.0: (0.14, 0.16, 0.18, 0.20, 0.21, 0.215, 0.22, 0.225, 0.23, 0.235, 0.24, 0.245, 0.25),
}
# The grid step at the onset, which sets how precisely the onset is located.
ONSET_STEP = {0.5: 0.0025, 2.0: 0.005}
# The scan stops this many grid points after the first resolved growth rate,
# which confirms that the growth persists without spending the time limit.
CONFIRM_POINTS = 3


def _gap_module():
    spec = importlib.util.spec_from_file_location("ee_jet_gap", ROOT / "scripts" / "ee_jet_gap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def physical_for(factor: float) -> dict:
    return dict(EARTH, Omega=EARTH["Omega"] * factor)


def earth_rates() -> dict:
    """Earth-scan rates at degree 640, keyed by (S, m)."""
    g = json.loads(EARTH_GAP.read_text())
    out = {}
    for b in [*g["controls"], *g["band"]]:
        for r in b["per_m"]:
            out[(round(b["S"], 6), r["m"])] = r["rate_s"]["640"]
    return out


def scaling_check(factor: float, band: list[dict]) -> dict:
    """Compare each rate with the Earth rate at S / factor, times factor."""
    ref = earth_rates()
    diffs, matched = [], []
    for b in band:
        s_earth = round(b["S"] / factor, 6)
        for r in b["per_m"]:
            e = ref.get((s_earth, r["m"]))
            if e is None or abs(e) < 1e-30:
                continue
            diffs.append(abs(r["rate_s"]["640"] / factor - e) / abs(e))
        if any((s_earth, m) in ref for m in range(1, 13)):
            matched.append(b["S"])
    return {
        "matched_S": matched,
        "max_rel_diff_rate_over_factor": float(max(diffs)) if diffs else None,
    }


def scan(factor: float) -> dict:
    gap = _gap_module()
    phys = physical_for(factor)
    rk = critical_shear_parameter(phys["R"], phys["Omega"])
    flanks = gap.flank_thresholds(phys)
    control = gap.growth_at(round(0.9 * rk, 6), phys)
    band: list[dict] = []
    first = None
    for s in GRIDS[factor]:
        if s <= rk:
            continue
        b = gap.growth_at(float(s), phys)
        band.append(b)
        if first is None and b["resolved_m"] is not None:
            first = b["S"]
        if first is not None and sum(1 for x in band if x["S"] > first) >= CONFIRM_POINTS:
            break
    last_unresolved = max(
        (b["S"] for b in band if b["resolved_m"] is None and (first is None or b["S"] < first)),
        default=None,
    )
    onset = next((b for b in band if b["S"] == first), None)
    return {
        "factor": factor,
        "Omega": phys["Omega"],
        "rayleigh_kuo_S": rk,
        "flank_thresholds": flanks,
        "grid_step": ONSET_STEP[factor],
        "grid": list(GRIDS[factor]),
        "control": control,
        "noise_floor_s": control["max_rate_640_s"],
        "band": band,
        "first_resolved_S_480_640": first,
        "last_unresolved_S_480_640": last_unresolved,
        "onset_resolved_m": onset["resolved_m"] if onset else None,
        "onset_resolved_rate_s": onset["resolved_max_rate_640_s"] if onset else None,
        "onset_fastest_m_any": onset["m_at_max"] if onset else None,
        "rk_over_first_resolved": rk / first if first else None,
        "scaling": scaling_check(factor, band),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--factor", type=float, required=True, choices=sorted(GRIDS))
    args = ap.parse_args()
    start = time.time()
    res = scan(args.factor)
    res["wall_seconds"] = round(time.time() - start, 1)
    payload = json.loads(OUT.read_text()) if OUT.exists() else {"script": "scripts/ee_jet_beta.py"}
    payload.setdefault("factors", {})[f"{args.factor:g}"] = res
    OUT.write_text(json.dumps(payload, indent=1) + "\n")
    print(
        f"factor {args.factor:g}: S_RK {res['rayleigh_kuo_S']:.4f}, first resolved "
        f"{res['first_resolved_S_480_640']}, last unresolved {res['last_unresolved_S_480_640']}, "
        f"m {res['onset_resolved_m']}, scaling {res['scaling']}, wall {res['wall_seconds']} s"
    )
    for b in res["band"]:
        print(
            f"  S={b['S']:.4f} max={b['max_rate_640_s']:.3e} m={b['m_at_max']} "
            f"resolved_m={b['resolved_m']} mov={b['max_movement_480_640']:.2e}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
