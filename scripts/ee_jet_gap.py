"""EE evidence: why growth starts well above the Rayleigh-Kuo threshold.

Physics first. For the Galewsky jet family (peak speed ``S x 80 m/s``) the
spherical absolute-vorticity gradient first changes sign at ``S_RK = 0.0688``,
but the eigenvalue problem only certifies a growing mode from ``S = 0.145-0.165``.
Rayleigh-Kuo is necessary, not sufficient, so a gap is allowed; this script asks
which candidate explanation the numbers support.

1. **Fjortoft's criterion.** A second necessary condition. The real part of the
   Rayleigh-Kuo integral gives int dQ/dy (omega - c_r) |psi|^2/|omega - c|^2 =
   int (|psi'|^2 + k^2 |psi|^2) > 0, and because int dQ/dy |psi|^2/|omega-c|^2
   vanishes, c_r may be replaced by any real constant. Instability therefore
   needs (omega - omega_s) dQ/dphi > 0 somewhere (equivalently, in the
   u'' form, u'' (u - u_s) < 0 somewhere), with omega_s the angular
   velocity where dQ/dphi = 0 (angular, because on the sphere the eigenvalue is
   an angular phase speed). The stronger form asks whether *no* constant
   omega_T makes (omega - omega_T) dQ/dphi <= 0 everywhere; that holds
   exactly when the largest omega where dQ/dphi > 0 exceeds the smallest
   omega where dQ/dphi < 0. Both forms are evaluated, angular and linear.
2. **The reversed-gradient region.** Its width in latitude, its depth (most
   negative ``dQ/dy`` as a fraction of the local ``beta``) and where it sits.
3. **Weak growth below the certified onset.** The fastest growth rate at each
   zonal order ``m = 1-12`` at three truncations (240, 480, 640; the
   normalised Legendre table of the basis overflows beyond about 1500 quadrature
   points, which caps the third), so a rate that
   rises from zero at ``S_RK`` but is too small to survive the resolution-doubling
   filter would show as a rate that is the same at all three truncations. The
   noise floor of the calculation is measured on the same footing at
   ``S = 0.05`` and ``S = 0.065``, where the jet is provably stable (Ripa), so any
   nonzero rate there is numerical.

Writes ``results/ee/jet_gap.json``. Nothing integrates in time.

Usage: ``python scripts/ee_jet_gap.py``
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from src.analysis.stability_evp import EARTH, _profile_for
from src.solver.evp_stability import (
    base_state_fields,
    eigenfunction_on_latitudes,
    stability_evp,
)
from src.solver.initial_conditions.galewsky import PHI0, PHI1, UMAX, jet_profile_derivatives
from src.solver.initial_conditions.jet_family import critical_shear_parameter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ee" / "jet_gap.json"

STABLE_CONTROLS = (0.05, 0.065)
BAND = (
    0.0695,
    0.075,
    0.08,
    0.09,
    0.10,
    0.105,
    0.11,
    0.115,
    0.12,
    0.13,
    0.14,
    0.145,
    0.15,
    0.155,
    0.16,
    0.165,
)
ORDERS = tuple(range(1, 13))
TRUNCATIONS = (240, 480, 640)
RESOLVED_RTOL = 1.0e-3  # the same 0.1 % acceptance as the reporting test, applied at 480/640


def flank_thresholds(physical: dict = EARTH) -> dict:
    """Exact S at which dQ/dy first reverses on each flank of the jet.

    Same closed form as ``jet_family.critical_shear_parameter`` (the spherical
    curvature is linear in S, beta is not), restricted to one side of the jet's
    mid-latitude at a time.
    """
    R, Om = physical["R"], physical["Omega"]
    lat = FINE_LAT
    u, du, d2u = jet_profile_derivatives(lat, UMAX, PHI0, PHI1)
    cos = np.cos(lat)
    curv = (d2u - du * np.tan(lat) - u / cos**2) / R**2
    beta = 2 * Om * cos / R
    mid = 0.5 * (PHI0 + PHI1)
    out = {}
    for name, side in (("poleward", lat > mid), ("equatorward", lat < mid)):
        ok = side & (curv > 1e-12 * curv.max())
        ratio = beta[ok] / curv[ok]
        k = int(np.argmin(ratio))
        out[name] = {"S": float(ratio[k]), "lat_deg": float(np.degrees(lat[ok][k]))}
    return out


FINE_LAT = np.linspace(-np.pi / 2 + 1e-9, np.pi / 2 - 1e-9, 400_001)


def gradient_geometry(shear: float, physical: dict = EARTH) -> dict:
    """Reversed-gradient region and both forms of Fjortoft's criterion."""
    R, Om = physical["R"], physical["Omega"]
    lat = FINE_LAT
    omega, dQ = base_state_fields(lat, _profile_for(shear), R, Om)
    u = omega * R * np.cos(lat)
    beta = 2 * Om * np.cos(lat) / R
    dQdy = dQ / R
    neg = dQdy < 0
    out = {"S": shear, "reversed": bool(neg.any())}
    if not neg.any():
        return out | {"fjortoft_permits": False, "fjortoft_strong_permits": False}
    dlat = float(lat[1] - lat[0])
    # contiguous negative intervals
    edges = np.flatnonzero(np.diff(neg.astype(int)))
    starts = list(edges[np.diff(neg.astype(int))[edges] == 1] + 1)
    ends = list(edges[np.diff(neg.astype(int))[edges] == -1] + 1)
    regions = []
    for a, b in zip(starts, ends, strict=True):
        sl = slice(a, b)
        k = a + int(np.argmin(dQdy[sl]))
        regions.append(
            {
                "lat_from_deg": float(np.degrees(lat[a])),
                "lat_to_deg": float(np.degrees(lat[b - 1])),
                "width_deg": float(np.degrees((b - a) * dlat)),
                "min_dQdy": float(dQdy[k]),
                "min_over_local_beta": float(dQdy[k] / beta[k]),
                "lat_of_min_deg": float(np.degrees(lat[k])),
                "u_at_edges_m_s": [float(u[a]), float(u[b - 1])],
            }
        )
    # Fjortoft, textbook form, at each zero of dQ/dphi (the region edges)
    zeros = [i for r in zip(starts, ends, strict=True) for i in (r[0], r[1] - 1)]
    textbook = []
    for i in zeros:
        f_ang = (omega - omega[i]) * dQ
        f_lin = (u - u[i]) * dQdy
        textbook.append(
            {
                "lat_s_deg": float(np.degrees(lat[i])),
                "u_s_m_s": float(u[i]),
                "omega_s_rad_s": float(omega[i]),
                "max_angular_product": float(f_ang.max()),
                "min_angular_product": float(f_ang.min()),
                "max_linear_product": float(f_lin.max()),
                "permits": bool(f_ang.max() > 0),
            }
        )
    margin = float(omega[~neg].max() - omega[neg].min())
    return out | {
        "regions": regions,
        "total_width_deg": float(sum(r["width_deg"] for r in regions)),
        "min_dQdy": float(dQdy.min()),
        "min_over_local_beta": float(min(r["min_over_local_beta"] for r in regions)),
        "fjortoft_textbook": textbook,
        "fjortoft_permits": all(t["permits"] for t in textbook),
        "fjortoft_strong_margin_rad_s": margin,
        "fjortoft_strong_permits": bool(margin > 0),
    }


def growth_at(shear: float, physical: dict = EARTH) -> dict:
    """Fastest growth rate per order at three truncations."""
    R, Om = physical["R"], physical["Omega"]
    prof = _profile_for(shear)
    per_m = []
    for m in ORDERS:
        rates = {}
        for n in TRUNCATIONS:
            vals = stability_evp(m, n, prof, R, Om, nq=max(1024, 2 * n + 20))
            rates[str(n)] = float(m * np.max(vals.imag))
        r240, r480, r640 = (rates[str(n)] for n in TRUNCATIONS)
        per_m.append(
            {
                "m": m,
                "resolved_480_640": bool(abs(r480 - r640) / max(abs(r640), 1e-30) < RESOLVED_RTOL),
                "rate_s": rates,
                "movement_240_480": abs(r240 - r480) / max(abs(r480), 1e-30),
                "movement_480_640": abs(r480 - r640) / max(abs(r640), 1e-30),
            }
        )
    best = max(per_m, key=lambda r: r["rate_s"]["640"])
    resolved = [r for r in per_m if r["resolved_480_640"]]
    top = max(resolved, key=lambda r: r["rate_s"]["640"]) if resolved else None
    return {
        "S": shear,
        "per_m": per_m,
        "max_rate_640_s": best["rate_s"]["640"],
        "m_at_max": best["m"],
        "max_movement_480_640": best["movement_480_640"],
        "resolved_max_rate_640_s": top["rate_s"]["640"] if top else None,
        "resolved_m": top["m"] if top else None,
    }


def critical_latitudes(shear: float, m: int, n: int = 640, physical: dict = EARTH) -> dict:
    """Where the fastest mode at order ``m`` meets the flow: the latitudes at which
    the jet's angular velocity equals the mode's angular phase speed, and where the
    mode's amplitude peaks. A mode that draws on both reversed strips has a critical
    latitude in each."""
    R, Om = physical["R"], physical["Omega"]
    prof = _profile_for(shear)
    vals, vecs, deg = stability_evp(
        m, n, prof, R, Om, nq=max(1024, 2 * n + 20), return_vectors=True
    )
    i = int(np.argmax(vals.imag))
    lat = np.linspace(0.1, np.pi / 2 - 0.05, 4000)
    omega, _ = base_state_fields(lat, prof, R, Om)
    crossing = np.flatnonzero(np.diff(np.sign(omega - vals[i].real)))
    amp = np.abs(eigenfunction_on_latitudes(vecs[:, i], deg, m, lat))
    return {
        "S": shear,
        "m": m,
        "rate_s": float(m * vals[i].imag),
        "critical_lat_deg": [float(np.degrees(lat[k])) for k in crossing],
        "amplitude_peak_lat_deg": float(np.degrees(lat[int(np.argmax(amp))])),
    }


def main() -> int:
    start = time.time()
    rk = critical_shear_parameter(EARTH["R"], EARTH["Omega"])
    geometry = [gradient_geometry(s) for s in (*STABLE_CONTROLS, rk * 1.0001, *BAND)]
    controls = [growth_at(s) for s in STABLE_CONTROLS]
    floor = max(c["max_rate_640_s"] for c in controls)
    band = [growth_at(s) for s in BAND]
    for b in band:
        b["above_floor"] = bool(b["max_rate_640_s"] > 2 * floor)
    first_resolved = min((b["S"] for b in band if b["resolved_m"] is not None), default=None)
    last_unresolved = max(
        (
            b["S"]
            for b in band
            if b["resolved_m"] is None and (first_resolved is None or b["S"] < first_resolved)
        ),
        default=None,
    )
    crit = [critical_latitudes(b["S"], b["resolved_m"]) for b in band if b["S"] in (0.12, 0.165)]
    payload = {
        "script": "scripts/ee_jet_gap.py",
        "critical_layers": crit,
        "rayleigh_kuo_S": rk,
        "flank_thresholds": flank_thresholds(),
        "first_resolved_S_480_640": first_resolved,
        "last_unresolved_S_480_640": last_unresolved,
        "truncations": list(TRUNCATIONS),
        "orders": list(ORDERS),
        "geometry": geometry,
        "controls": controls,
        "noise_floor_s": floor,
        "band": band,
        "wall_seconds": round(time.time() - start, 1),
    }
    OUT.write_text(json.dumps(payload, indent=1) + "\n")
    print(f"floor {floor:.3e} s^-1; wall {payload['wall_seconds']} s")
    for b in band:
        print(
            f"S={b['S']:.4f} max={b['max_rate_640_s']:.3e} m={b['m_at_max']}"
            f" mov={b['max_movement_480_640']:.2e}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
