# READY — Stage 2 (local computation)

Written 2026-11-30 at the end of Stage 2. What is final, what is not, and the
caveats the operator must carry into the essay.

## Final

**Eigenvalue products** (`scripts/ee_evp.py`, `results/ee/`):

- `hough_dispersion.json` — Hough vs Rossby–Haurwitz, m = 1–6, n = m–12, ε = 8.8044 [L:hough.eps_earth], truncation 60. Keys `hough.m<m>n<n>.*`, `hough.slowing_min_pct`, `hough.slowing_max_pct`.
- `eps_sweep.json` — (2, 4) slowing for 25 ε in [0.05, 20]. Keys `eps.m2n4.*`.
- `shear_ladder.json` — 32 [L:stab.ladder_points] shear values at truncation 240/480, plus bisected thresholds. Keys `stab.rk_S`, `stab.ripa_S`, `stab.onset_S`, `stab.permitted_band_width`, `stab.ladder.*`.

**Time integrations** (one rank, L1; `runs/<ID>/provenance.json` tracked):

| Run | Ledger keys | Gate (0.1 pp [L:run.gate_pp]) |
|-----|-------------|------------------------------|
| P-10 (2, 4), Ω₀ | `run.P-10.*` | pass, 0.051 pp [L:run.P-10.agreement_pp] |
| P-09 (2, 4), half rate | `run.P-09.*` | pass, 0.089 pp [L:run.P-09.agreement_pp] |
| P-11 (2, 4), twice rate | `run.P-11.*` | **fail**, 0.40 pp [L:run.P-11.agreement_pp] |
| P-02 (2, 3), Ω₀ | `run.P-02.*` | **fail**, 0.165 pp [L:run.P-02.agreement_pp] |
| P-04 (2, 5), Ω₀ | `run.P-04.*` | passes at 0.045 pp [L:run.P-04.agreement_pp]; diagnostic only |
| P-06 (2, 7) | — | not done: family stopped |

**Reused as is:** V-02, P-17 (L0), I-00 (Galewsky jet, L1). I-00 is the
requested "Galewsky L1 run": its configuration is identical, so it was refitted
rather than re-run. m = 6 growth rate 1.44e-05 s⁻¹ [L:run.I-00.sigma_m6]
± 1.3e-06 s⁻¹ [L:run.I-00.sigma_m6#unc], fitted from day 2.50
[L:run.I-00.fit_window_start_d] to day 5.00 [L:run.I-00.fit_window_end_d]
(`run.I-00.*`).

**Code:** the Nyquist cadence floor is now applied on the run path
(`src/solver/harness.py::apply_cadence_floor`, tested in
`tests/test_cadence_floor.py`); it tightened the snapshot cadence of P-02 and
P-11 and recorded it in their provenance.

## Caveats the essay must carry

- **Two gate failures.** P-02 and P-11 disagree with the Hough eigenvalue by
  more than the Session L6 tolerance. Per the run rules the wavenumber family
  was stopped (P-06 not run); the rotation family had no further members. The
  disagreements are under half a percentage point of slowing, but they are
  failures against a tolerance fixed in advance and must be reported as such.
  Cause: see `docs/ee/LIMITATIONS.md` L16 (S6 fit-window analysis). Original S2 note: the leading candidate (a Legendre harmonic exciting more
  than one Hough mode, more so at large ε) is consistent with the fitted speed
  depending on latitude, but the 30° N cross-check comes from interpolated
  daily snapshots and is unreliable (it gives nonsense for P-04), so it does not
  confirm the explanation.
- **P-04 is a diagnostic.** It was in flight when P-02 failed and was allowed
  to finish; it passes, but it was not part of a gated family when it finished.
- **Rotation scaling is not linear,** and this is physics, not error: the
  speed scales as Ω to the power 0.659 [L:omega.loglog_slope], matched by Hough
  at 0.655 [L:omega.loglog_slope_hough]; Lamb's parameter grows as Ω².
- **Onset of growth is fuzzy.** S = 0.159 [L:stab.onset_S] ± 0.010
  [L:stab.onset_S#unc]: the resolved-growth verdict is not monotone near onset.
- **Growth rates are nondivergent modal rates.** EVP exceeds the I-00 fit by
  43.8% [L:stab.galewsky.nd_excess_pct_m6] at m = 6.
- No resolution ladder: every simulated number is at one resolution.
