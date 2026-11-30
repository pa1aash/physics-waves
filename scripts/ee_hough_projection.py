"""Projection of the Legendre initial condition onto Hough modes (fit-window diagnosis).

Physics first. The phase runs start from one Legendre harmonic of degree ``n``
in the streamfunction, with the height from the balance relation. In the
divergent system that state is not one normal mode: at ``eps`` of order 10 the
Hough mode of the same branch has picked up vorticity at ``n +- 2`` and
divergence at ``n +- 1``, so the Legendre state also projects onto other modes of
the same zonal order and equatorial symmetry. Each extra mode moves at its own
frequency, so the ``m`` Fourier coefficient at a fixed latitude beats: its phase
wobbles and its amplitude is modulated at ``2 pi / |omega_1 - omega_k|``.

This script computes, from the linear operator of ``src/solver/evp_hough.py``:

* the energy fraction outside the target mode, using the norm
  ``|zeta|^2/Lam + |delta|^2/Lam + |eta|^2`` (kinetic plus potential energy in
  the operator's variables; the operator is skew-adjoint in it, which is checked);
* the second mode by energy and by its share of the 45 N height signal (the
  latitude the phase is fitted at), and the beat periods both predict;
* the beat period seen in the run itself, as the strongest spectral peak of the
  phase residual and of the amplitude of the 45 N ``m`` coefficient.

The initial state is the linearised form of the solver's: vorticity at degree
``n`` only, no divergence, and the height from linear balance, i.e. the
divergence tendency of the operator set to zero (``eta = -sqrt(eps) B zeta / Lam``).

Writes ``results/ee/hough_projection.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

import h5py
import numpy as np
from scipy.special import assoc_legendre_p_all

from src.solver.evp_hough import build_operator, legendre_matrices, track_rossby_mode

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "ee" / "runs.json"
OUT = ROOT / "results" / "ee" / "hough_projection.json"
TARGETS = ("P-02", "P-11")
EXTRA = 60  # degrees above m in the truncated ladder
DAY = 86400.0
LAT = np.deg2rad(45.0)


def energy_weight(degrees: np.ndarray) -> np.ndarray:
    lam = degrees * (degrees + 1.0)
    return np.r_[1 / lam, 1 / lam, np.ones(degrees.size)]


def legendre_state(m: int, n: int, eps: float, nmax: int):
    """Linearised solver initial state: zeta at degree n, delta = 0, balanced eta."""
    M, D, degrees = legendre_matrices(m, nmax)
    lam = degrees * (degrees + 1.0)
    B = M - D / lam[None, :]
    zeta = (degrees == n).astype(complex)
    eta = -np.sqrt(eps) * (B @ zeta) / lam
    return np.r_[zeta, np.zeros(degrees.size), eta], degrees


def project(m: int, n: int, eps: float, omega: float) -> dict:
    nmax = m + EXTRA
    A, degrees = build_operator(m, nmax, eps)
    w = energy_weight(degrees)
    skew = float(np.abs(w[:, None] * A + (w[:, None] * A).conj().T).max())
    vals, vecs = np.linalg.eig(A)
    sigma = 1j * vals  # nondimensional by 2 Omega
    vecs = vecs / np.sqrt((w[:, None] * np.abs(vecs) ** 2).sum(0))  # unit energy
    x0, _ = legendre_state(m, n, eps, nmax)
    coeff = vecs.conj().T @ (w * x0)  # modes are orthogonal in the energy norm
    energy = np.abs(coeff) ** 2
    energy = energy / energy.sum()
    target_sigma = track_rossby_mode(m, n, eps, nmax)
    k1 = int(np.argmin(np.abs(sigma - target_sigma)))
    # height signal of each mode at 45 N (m Fourier coefficient of the slice)
    mu = np.sin(LAT)
    P = assoc_legendre_p_all(nmax, m, np.array([mu]), norm=True)[0][m:, m, 0]
    size = degrees.size
    h45 = coeff * (vecs[2 * size :, :].T @ P)
    share = np.abs(h45) / np.abs(h45[k1])

    def label(k: int) -> str:
        z = np.abs(vecs[:size, k]) ** 2 / (degrees * (degrees + 1.0))
        kind = "rossby" if abs(sigma[k].real) < 0.5 else "gravity"
        direction = "westward" if sigma[k].real < 0 else "eastward"
        return f"{kind} ({direction}), dominant vorticity degree {int(degrees[np.argmax(z)])}"

    def beat_days(k: int) -> float:
        return float(2 * np.pi / (2 * omega * abs((sigma[k] - sigma[k1]).real)) / DAY)

    order_e = [int(k) for k in np.argsort(-energy) if k != k1][:3]
    order_h = [int(k) for k in np.argsort(-share) if k != k1][:3]
    rows = lambda ks, key: [  # noqa: E731
        {
            "mode": label(k),
            "sigma_over_2omega": float(sigma[k].real),
            "energy_fraction": float(energy[k]),
            "h45_amplitude_ratio": float(share[k]),
            # |1 + a e^{i theta}| has rms modulation a / sqrt(2) for small a
            "predicted_amplitude_wobble_rms_pct": float(100 * share[k] / np.sqrt(2)),
            "beat_period_days": beat_days(k),
        }
        for k in ks
    ]
    return {
        "lambs_parameter": eps,
        "degree_n": n,
        "skew_adjoint_residual": skew,
        "target_mode": label(k1),
        "target_sigma_over_2omega": float(sigma[k1].real),
        "energy_outside_target_pct": float(100 * (1 - energy[k1])),
        "by_energy": rows(order_e, "energy"),
        "by_h45_signal": rows(order_h, "h45"),
    }


def observed(run_id: str, m: int) -> dict:
    path = ROOT / "runs" / run_id / "slices" / "slices_s1.h5"
    with h5py.File(path, "r") as f:
        t = f["scales/sim_time"][:] * 3600.0
        h = f["tasks/height_45N"][:, :, 0]
    c = np.fft.rfft(h, axis=1)[:, m]
    phase = np.unwrap(np.angle(c))
    resid = phase - np.polyval(np.polyfit(t, phase, 1), t)
    amp = np.abs(c) / np.abs(c).mean() - 1
    dt = float(np.median(np.diff(t)))
    out = {}
    for name, series in (("phase_residual", resid), ("amplitude", amp)):
        series = (series - series.mean()) * np.hanning(series.size)
        pad = 8 * series.size
        spec = np.abs(np.fft.rfft(series, pad)) ** 2
        freq = np.fft.rfftfreq(pad, dt)
        lo = freq > 1 / (t[-1] - t[0])  # exclude periods longer than the record
        k = int(np.argmax(np.where(lo, spec, 0)))
        out[f"{name}_peak_period_days"] = float(1 / freq[k] / DAY)
    out["record_days"] = float((t[-1] - t[0]) / DAY)
    # A 20-day record holds two to three beat cycles: the peak period is good to
    # roughly a day, enough to identify the partner mode, not to measure it.
    return out


def main() -> int:
    runs = json.loads(RUNS.read_text())["phase_runs"]
    out = {"script": "scripts/ee_hough_projection.py", "runs": {}}
    for run_id in TARGETS:
        row = runs[run_id]
        m, n, eps = row["wavenumber_m"], row["degree_n"], row["lambs_parameter"]
        res = project(m, n, eps, row["omega_s"])
        res["observed"] = observed(run_id, m)
        out["runs"][run_id] = res
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
