# Alternative explanations considered for the reanalysis result

The result: under the declared criterion, no westward branch is separable at any
level, latitude or correction wind tested [L:obs.any_separable]. Of 78
[L:obs.member_tests] single-winter, single-reanalysis tests, 0
[L:obs.member_tests_above_threshold] exceed the threshold once the ground-frame
time mean is removed before the frame shift (revision of 2026-11-30; in the first
analysis nine did, all ground-stationary, which is what that step removes).
Each bullet is an explanation the essay must weigh, with what the evidence
says about it.

**Why no travelling westward branch?**

- **There is no free barotropic Rossby branch at 500 hPa to find.** The westward
  intrinsic motion of synoptic waves may be overwhelmed by forced and baroclinic
  variability. Consistent with the evidence; not testable with this data alone.
- **The branch exists but the test lacks power.** One 90-day daily record per
  winter gives a speed resolution of 0.66 m s⁻¹ [L:obs.speed_resolution_50N_m5]
  at m = 5 and a single periodogram per winter. Plausible; the criterion is
  conservative by design (null false-positive rate at most
  5% [L:obs.false_positive_rate_null_pct]), so a weak branch could be missed.
- **The Doppler correction is wrong in detail.** A single zonal-mean wind cannot
  represent a sheared, latitude-varying flow, so a real branch is smeared over a
  range of moving-frame speeds. Partly tested: changing to a band-mean wind or
  moving the analysis latitude does not change the verdict
  [L:obs.500.50N.band.any_separable] [L:obs.500.40N.zonal.any_separable]
  [L:obs.500.60N.zonal.any_separable]. A vertically varying wind is not tested.
- **The level is wrong.** The conventions anticipate that 500 hPa may not show a
  westward branch. 250 hPa (NCEP only) gives the same verdict
  [L:obs.250.50N.zonal.any_separable], so this explanation is not supported at
  the one other level available.
- **The correction wind changes during the winter.** ū is a single winter mean,
  but the mid-latitude jet varies on intraseasonal time scales; a branch that
  is sharp in the instantaneous moving frame is smeared across several speed
  bins in the winter-mean frame. Not tested: no time-varying correction was
  applied. (Added in S6.)
- **The two winters are not typical.** 2013/14 had an exceptionally persistent
  North American ridge and 2015/16 a strong El Niño; the both-winters requirement
  then tests regime dependence as much as the existence of a branch. With two
  winters the analysis cannot separate the two. (Added in S6.)
- **Daily sampling aliases fast eastward power into the westward branch.**
  Ground-relative frequencies above one cycle per two days fold. Not tested
  directly; the folded power would appear at high moving-frame speeds, away
  from the Rossby–Haurwitz band.

**Why are the above-threshold peaks ground-stationary, and what do they mean?**

- **They are quasi-stationary planetary waves, forced by orography and
  land–sea heating.** A pattern fixed to the ground lands at exactly −ū after
  the correction. Most likely; consistent with every peak being at m = 4–5 and
  at zero ground frequency.
- **They are free Rossby waves that happen to be stationary.** At 50° N the
  Hough-corrected (5, 6) wave has intrinsic speed
  −13.7 m s⁻¹ [L:pred.50N.m5n6.c_hough], almost exactly cancelling the mean wind of
  13.8 m s⁻¹ [L:obs.ubar.500.50N.zonal.2013-14.era5] (ERA5, 2013/14). So a
  stationary m = 5 pattern is what the beta effect predicts for a free wave of
  this scale in this wind. This is the essay's most interesting observational
  point and also its weakest: the analysis cannot tell a free stationary wave
  from a forced one, because both have the same space–time signature.
- **They are leakage from the time-mean pattern.** The time mean is removed
  before the decomposition, and slow amplitude changes of a stationary pattern
  still sit at near-zero ground frequency. This is the mechanism by which the
  forced-wave explanation above produces the peaks; it is not a separate cause.
- **They are an artefact of the criterion.** Ruled out as a general explanation:
  pure noise passes the criterion at most
  5% [L:obs.false_positive_rate_null_pct] of the time, and noise would not cluster at zero
  ground frequency.

**Could a westward signal that *is* found be something other than the beta effect?**

- **A slow eastward baroclinic eddy.** Any eastward wave moving slower than ū
  over the ground appears westward after the correction. The synthetic test
  `tests/test_process_reanalysis.py::test_slow_eastward_wave_masquerades_as_westward_after_correction`
  shows the method cannot tell these apart by direction alone; only the
  dependence of speed on wavenumber (Rossby–Haurwitz speeds fall with degree)
  could. This is why a detection, had there been one, would still have needed
  the m-dependence test before being attributed to the beta effect.
