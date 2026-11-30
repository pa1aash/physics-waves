# READY — Stage 3 (reanalysis comparison)

Written 2026-11-30 at the end of Stage 3.

## Final

- `src/analysis/process_reanalysis.py` — replaces the stub. Doppler correction
  applied as a frame change into the zonal-mean wind (`c_ground = ū +
  c_intrinsic`), then the Session L6 Hayashi decomposition. ERA5 `z` is divided
  by g once; NCEP `hgt` is used in metres (tested).
- `tests/test_process_reanalysis.py` — synthetic validation: a known westward
  branch beside an eastward contaminant is recovered to the L6 fitter tolerance; a ground-fixed pattern lands at −ū; noise passes the declared
  criterion at most 5% [L:obs.false_positive_rate_null_pct] of the time (1000
  records × 3 wavenumbers, white and red); a slow eastward wave masquerades as
  westward after the correction (documented confound).
- `scripts/ee_reanalysis.py` → `results/ee/reanalysis.json`: 26 cases (two
  reanalyses × two winters × three latitudes × two correction winds at 500 hPa,
  plus NCEP 250 hPa).
- Audit check 49 now enforces that the reanalysis stage is implemented,
  physics-first, uses the Hayashi decomposition with the declared criterion, and
  keeps its synthetic validation; negative-tested by reverting the module to the
  stub and by removing the test file (both fail the check).

## Headline finding

**No westward branch is separable** at 500 hPa near 50° N for m = 4–6 under the
declared criterion (m = 5: separable no [L:obs.500.50N.zonal.m5.separable]), and
none anywhere in the pack [L:obs.any_separable]. Of 78 [L:obs.member_tests]
single-winter, single-reanalysis tests, 0 [L:obs.member_tests_above_threshold]
exceed the threshold once the ground-frame time mean is removed before the frame
shift (revision of 2026-11-30). In the first analysis nine did, and all nine were
ground-stationary patterns at −ū, which is what the revision removes.

## Sensitivity (amendment item 4)

| Test | Verdict | Ledger |
|------|---------|--------|
| Latitude 40° N | not separable: no [L:obs.500.40N.zonal.any_separable] | `obs.500.40N.*` |
| Latitude 50° N | not separable: no [L:obs.500.50N.zonal.any_separable] | `obs.500.50N.*` |
| Latitude 60° N | not separable: no [L:obs.500.60N.zonal.any_separable] | `obs.500.60N.*` |
| Band-mean wind (±10°), 50° N | not separable: no [L:obs.500.50N.band.any_separable] | `obs.500.50N.band.*` |
| Band-mean wind, 40° N | not separable: no [L:obs.500.40N.band.any_separable] | `obs.500.40N.band.*` |
| Band-mean wind, 60° N | not separable: no [L:obs.500.60N.band.any_separable] | `obs.500.60N.band.*` |
| 250 hPa, 50° N (NCEP only) | not separable: no [L:obs.250.50N.zonal.any_separable] | `obs.250.*` |

Observational uncertainty: ERA5 − NCEP correction wind differs by at most
0.47 m s⁻¹ [L:obs.ubar.max_dataset_spread]; one frequency bin is 0.66 m s⁻¹
[L:obs.speed_resolution_50N_m5] at m = 5.

## Caveats

- The ground-stationary tag was added **after** the first real-data
  decomposition showed every above-threshold peak was of this kind. It does not
  change the declared criterion and is reported as post hoc.
- The null-rate test first ran with 200 records and failed on white noise just
  above the bound, because 200 records cannot resolve a rate that close to the bound; it now
  uses 1000 records × 3 wavenumbers against the same bound of
  5% [L:obs.false_positive_rate_null_pct]. The test was made larger, not looser.
  The running-median background window (9 bins) was fixed before the real-data
  run and not changed.
- A free (5, 6) Rossby wave at 50° N would itself be nearly stationary in the
  observed wind (Hough −13.7 m s⁻¹ [L:pred.50N.m5n6.c_hough] against ū of
  13.8 m s⁻¹ [L:obs.ubar.500.50N.zonal.2013-14.era5]), so the stationary peaks
  are *consistent with* the beta effect but cannot be attributed to it by this
  analysis. See `docs/ee/ALTERNATIVES.md`.
- ERA5 daily height is held at 500 hPa only; ERA5 correction winds are from
  monthly means.
