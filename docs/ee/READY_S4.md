# READY — Stage 4 (ledger and figures)

Written 2026-11-30 at the end of Stage 4.

## Final

**Ledger.** `results/ledger.json`, written by `src/analysis/aggregate_results.py`
from the products in `results/ee/`. Every entry carries value, uncertainty (or
`null` with a note when exact), unit, source script or run, and fit window or
truncation. Citation convention in `docs/ee/`: `value [L:key]`, or
`value [L:key#unc]` for an uncertainty; `scripts/ledger_trace.py` proves every
citation resolves and matches, and that no decimal or percentage in `docs/ee/`
is left uncited.

**Figures** (`figures/ee/`, PDF + PNG + provenance sidecar; captions in
`docs/ee/captions.md`, each stating what is shown, source, uncertainty and what
is not shown):

| File | Question about the beta effect | Key ledger entries |
|------|-------------------------------|--------------------|
| `EE1_dispersion.pdf` | Does the westward speed fall with degree as Rossby–Haurwitz says, and how much does the free surface slow it? | `hough.*`, `run.P-10.*`, `run.P-02.*`, `run.P-04.*` |
| `EE2_eps_slowing.pdf` | How does the slowing depend on Lamb's parameter? | `eps.m2n4.*`, `hough.m2n4.slowing_pct` |
| `EE3_omega_scaling.pdf` | Is the speed linear in Ω? (No: Hough bends it.) | `omega.*`, `run.P-09.*`, `run.P-11.*` |
| `EE4_shear_ladder.pdf` | Where is instability permitted, and where does it begin? | `stab.rk_S`, `stab.onset_S`, `stab.ladder.*` |
| `EE5_galewsky_growth.pdf` | Which m grows fastest, in the EVP and the integration? | `stab.galewsky.*`, `run.I-00.*` |
| `EE6_hayashi_reanalysis.pdf` | Is a westward branch visible after Doppler correction? | `obs.500.50N.*`, `pred.50N.*` |

**Tables** (`docs/ee/tables/`, generated from the ledger by
`scripts/ee_tables.py`): `table_waves.csv`, `table_hough.csv`,
`table_stability.csv`, `table_reanalysis.csv`; and
`docs/ee/uncertainty_budget.csv`.

## The most fragile result in the pack

**The baseline reanalysis verdict, "no separable westward branch at 500 hPa,
50° N".** At m = 5 the 2013/14 winter passes the declared criterion in both
reanalyses (peak-to-background 10.3
[L:obs.member.era5.2013-14.500.50N.zonal.m5.peak_to_background] in ERA5 and
9.69 [L:obs.member.ncep.2013-14.500.50N.zonal.m5.peak_to_background] in NCEP,
against a threshold of 6.71 [L:obs.peak_threshold_50N]); the 2015/16 winter does
not (4.45 [L:obs.member.era5.2015-16.500.50N.zonal.m5.peak_to_background] and
3.34 [L:obs.member.ncep.2015-16.500.50N.zonal.m5.peak_to_background]). The
"not separable" verdict therefore rests on the declared requirement that a
branch appear in both winters. With one winter fewer, or a slightly lower
threshold, the headline flips. What does **not** flip is the interpretation:
the 2013/14 peaks are ground-stationary, so even a "separable" verdict would
not be a travelling westward branch distinct from the stationary pattern
(`docs/ee/ALTERNATIVES.md`). The essay should state the verdict together with
this dependence, not as a bare negative.

Runner-up: the growth onset S = 0.159 [L:stab.onset_S], uncertain by ±0.010
[L:stab.onset_S#unc] because the resolved-growth verdict is not monotone in S
near onset, and moved by a factor of two at coarser truncation in Session L6.

## Caveats

- Two gate failures (P-02, P-11); see `docs/ee/READY_S2.md`.
- Figure 6 draws −ū as the mean of the four correction winds at 50° N
  (ERA5 and NCEP, both winters); they differ by under half a metre per second.
- The I-00 fit window is days 2.50 [L:run.I-00.fit_window_start_d] to 5.00
  [L:run.I-00.fit_window_end_d]: the requested window (`I00_WINDOW_DAYS` in
  `scripts/ee_runs.py`) clipped to the six-hourly snapshots.
