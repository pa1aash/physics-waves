# Session L7a findings, reconstructed from repository history

Session L7a's closing report reached the operator with its key sentences
corrupted. What survived was the outline: three deviations from the brief and two
caveats. This document rebuilds each one from the repository alone, treating the
legible fragment as a hypothesis to confirm or refute, not as a fact.

It also records the first rank-parity test of this project's own harness
(Part D of the Mac-restore session), which the L7a material implied but never
actually performed.

**Evidence tags.** Every claim carries one of:
`[READ path:line]` or `[READ command]` — quoted from a file or command output;
`[COMMIT hash]` — established by that commit's diff;
`[COMPUTED]` — a calculation or run performed for this document;
`[INFERRED]` — reasoned from the above, not directly observed.

Repository state examined: `455558c` (L7a head, equal to `origin/main` at the
time of writing) [READ git rev-parse HEAD; git ls-remote origin]. The L7a
commits are `f15efae` … `455558c`, nine on top of `61fba00`
[READ git log --oneline 61fba00..HEAD].

---

## Finding 1 — the harness could not run under MPI until L7a

**Hypothesis.** "The harness could not run under MPI at all until this session."
A reviewer suspected this means the Session L5 proof runs (V-02, P-17, I-00) were
effectively serial, and that the earlier n = 1/2/4 agreement check was run only on
the unmodified upstream Dedalus example in `tests/phase0_gate`, not on this
project's harness.

### What stopped the harness running on more than one rank

Two independent defects, both fixed in one commit `17149c8`
("fix: make the harness safe to run on more than one MPI rank") [COMMIT 17149c8].

1. **The area average existed on only one rank.** Every initial condition that
   fixes the mean layer depth calls `set_free_surface` → `area_average`
   [READ git grep area_average 17149c8^ -- src]. Dedalus reduces a field to a
   scalar by keeping that scalar on the rank that holds the zero-wavenumber
   coefficient; every other rank holds an empty `(1, 0)` array. The old code took
   element `[0]` of the local array, so on every rank but one it raised
   `IndexError` before the first time step [COMMIT 17149c8;
   READ src/solver/initial_conditions/common.py:74]. The fix gathers the value
   to all ranks (`comm.allgather`) and returns the same number everywhere
   [READ src/solver/initial_conditions/common.py:93].
   In physical terms: the initialisation asked "what is the global-mean depth?"
   and only one processor knew the answer, so the others crashed instead of
   asking it.

2. **Every rank wrote the provenance record and then locked it.** The harness
   writes `provenance.json` and immediately makes it read-only, deliberately, so
   that a later attempt to rewrite it fails loudly. Under MPI every rank executed
   that write, so the first rank to finish locked the file and the second
   collided with the lock: a permission error that looks exactly like the
   corruption the lock exists to catch [COMMIT 17149c8]. The fix: rank 0 writes,
   all ranks wait at a barrier [READ src/solver/harness.py:199,214,220]; a
   second barrier stops rank 0 from hashing output files before every rank has
   finished writing them [READ src/solver/harness.py:464].

Defect 2 affects every run regardless of initial condition. Defect 1 affects
every initial condition that calls `set_free_surface`, which includes
`williamson_2` (V-02) and `galewsky` (I-00); `single_harmonic` (P-17) does not
call it [READ grep set_free_surface src/solver/initial_conditions/*.py].
Consequently, **before `17149c8`, no proof run could have completed on more
than one rank** [INFERRED from the two defects].

### What the L5 proof runs recorded

| Run | `environment.mpi_size` | `omp_num_threads` | Resolution | Iterations | `wall_seconds` | Started (UTC) |
|-----|------|------|-----|------|------|------|
| V-02 | 1 | 1 | L0 (64 × 32) | 180 | 2.9 | 2026-07-25 16:59:31 |
| P-17 | 1 | 1 | L0 (64 × 32) | 720 | 11.206 | 2026-07-25 17:00:17 |
| I-00 | 1 | 1 | L1 (256 × 128) | 2160 | 163.406 | 2026-07-25 17:00:16 |

[READ runs/{V-02,P-17,I-00}/provenance.json, fields `environment` and `outcome`]

The field the brief calls `host.mpi_ranks` does not exist in this schema; the
rank count is `environment.mpi_size` [READ runs/V-02/provenance.json]. It is
populated from the Open MPI environment variable `OMPI_COMM_WORLD_SIZE`,
defaulting to 1 [READ src/solver/harness.py:178]. All three runs record their
git commit as `b4871c7` (the harness's introduction), i.e. the pre-fix harness
[READ provenance `git.commit`; COMMIT b4871c7].

Timing is consistent with serial execution: I-00 at L1, 2160 steps in 163 s, and
P-17 and I-00 were started one second apart, i.e. concurrently, which is what one
does with serial jobs on a multi-core machine [INFERRED from provenance
`started_utc`]. Provenance and timing agree; there is no sign of a multi-rank run
mislabelled as serial.

### Which pre-fix code ever ran the project's own harness under `mpiexec -n > 1`

None. At `17149c8^` the only occurrences of `mpiexec` or `mpirun` in the tree are
two usage lines in the docstring of the vendored upstream example
`tests/phase0_gate/dedalus_reference/shallow_water.py:14-15`
[READ git grep -e mpiexec -e mpirun 17149c8^]. The Makefile `run` target was
`python -m src.solver.harness $(CONFIG)` with no launcher
[READ git show 17149c8^:Makefile, line 80]. `scripts/run_mpi.sh` and
`tests/test_mpi_harness.py` were both introduced in L7a (`acd442f`, `17149c8`)
[READ git log -- scripts/run_mpi.sh tests/test_mpi_harness.py].

### The earlier n = 1/2/4 agreement check

`tests/phase0_gate/GATE_RESULTS.md` §5.2 reports n = 1, 2, 4 agreement to
≈ 10⁻¹⁵ relative [READ tests/phase0_gate/GATE_RESULTS.md:23-35]. That file was
committed on 2026-07-25 at 03:22–03:23 IST (`66a7ff0`, `47fcd33`); the project's
harness did not exist until `b4871c7` at 22:28 IST the same day
[READ git log -- tests/phase0_gate/GATE_RESULTS.md src/solver/harness.py]. The
check therefore **could only have been run on the upstream Dedalus example**, not
on this project's harness [INFERRED from commit order]. The L7a code comments say
the same: "every run to date has been serial"
[READ src/solver/initial_conditions/common.py, `area_average` docstring] and
"Every run recorded before Session L7a was serial" [READ scripts/audit.sh:762].

### What L7a's own MPI test does and does not cover

`tests/test_mpi_harness.py` runs on 2 ranks and checks that (a) the area average
is identical on every rank and (b) a **dry run** writes exactly one read-only
provenance record [READ tests/test_mpi_harness.py:34,68,102]. It never integrates
a time step. Audit check 56's label, "the harness survives and agrees across MPI
ranks", therefore claims more than the test measures: "agrees" refers to the area
average, not to integrated fields [READ scripts/audit.sh:762-772].

### Conclusion

Confirmed on all counts. The L5 proof runs V-02, P-17 and I-00 were serial
(`mpi_size = 1`, pre-fix harness `b4871c7`), and could not have been otherwise,
because two defects made any multi-rank launch of the harness abort before the
first time step. The n = 1/2/4 agreement in `GATE_RESULTS.md` was measured on the
unmodified upstream Dedalus example and predates the harness by nineteen hours.
Before this document, integrated rank-parity of the project's own harness had
never been tested; Part D below is the first such test.

---

## Finding 2 — an aliasing risk at Earth rate that Ω-scaling cannot address

**Hypothesis.** An aliasing risk exists "at Earth rate for a reason that Ω-scaling
of output cadence cannot address", for which a floor was added. The brief offered
a candidate: the fastest propagating or advected signal in the output, which is
not the Rossby wave.

### First-principles derivation

A Rossby–Haurwitz mode of degree n travels westward at angular phase speed
c = −2Ω / [n(n+1)]. Sampled every Δt, its order-m component advances in phase by
m |c| Δt per sample; at or above π, phase unwrapping chooses the wrong branch and
returns an alias that typically has the wrong sign.

Ω-scaling, Δt(Ω) = Δt₀ Ω₀/Ω, holds that phase step constant **across a rotation
sweep**. It is a relative rule: it is anchored on the Earth-rate member and
contains no information about n. At Earth rate its scale factor is exactly 1.

Ω is not the only thing that sets c: at fixed Ω the speed goes as 1/[n(n+1)],
so the low-degree end of the wavenumber sweep is fast. With the shared stub
cadence of 86 400 s at Earth rate [READ configs/phase_speed/P-0{1..7}.yaml]:

| n (m = 2) | c (rad/s) | Phase step at 86 400 s | Floor Δt_safe (s) | Floor (h) |
|---|---|---|---|---|
| 2 | −2.4307e-05 | **1.337 π** (aliased) | 32 312.0 | 8.98 |
| 3 | −1.2153e-05 | 0.668 π | 64 624.1 | 17.95 |
| 4 | −7.2920e-06 | 0.401 π | 107 706.8 | 29.92 |
| 5 | −4.8613e-06 | 0.267 π | 161 560.2 | 44.88 |
| 6 | −3.4724e-06 | 0.191 π | 226 184.3 | 62.83 |
| 7 | −2.6043e-06 | 0.143 π | 301 579.1 | 83.77 |
| 8 | −2.0256e-06 | 0.111 π | 387 744.6 | 107.71 |

[COMPUTED, Ω = 7.292e-5 s⁻¹ from `src/solver/equations.py:65`; independent
Python, not the project's module]

P-01 (n = 2, m = 2, Ω = Ω₀) aliases at 1.337 π per daily snapshot, and Ω-scaling
cannot help it, because its rotation ratio is exactly 1. That is the risk.

### What the code enforces

`nyquist_safe_cadence` inverts the phase step for a target of 0.5 π:

    Δt_safe = 0.5 π · n(n+1) / (2 m Ω)          eq. (cadsafe)

[READ src/solver/cadence.py:157-188; constant SAFE_PHASE_STEP_PI = 0.5 at :99]

`plan_cadences` takes the tighter of the density bound and the floor, never
loosens a stated cadence, and records which bound applied in `bound_by`
[READ src/solver/cadence.py:332-359]. For P-01 the floor is **32 312 s
(8.98 h)** [COMPUTED]; the code's docstring gives the same 1.34 π figure
[READ src/solver/cadence.py:52-55]. The floor entered in `b39e209`
("feat: add the sweep generator"), not in `f15efae`, which added only the density
rule [READ git log -S nyquist_safe_cadence; git show --stat f15efae b39e209].

My independent computation and the code agree on every number: 1.337 π (P-01),
0.401 π (n = 4 at Ω₀), 1.604 π (n = 4 at 4 Ω₀) [COMPUTED; READ
src/solver/cadence.py:19-21,52-55].

**Tested** in `tests/test_sweep_cadence.py`:
`test_low_degree_modes_alias_at_earth_rate_on_the_stated_cadence` (:359),
`test_the_plan_rescues_a_low_degree_config_the_density_rule_cannot_reach` (:371),
`test_the_density_rule_still_binds_where_it_is_the_tighter_of_the_two` (:388),
`test_no_planned_cadence_in_the_whole_campaign_aliases` over P-01 … P-18 (:396).
All 63 tests in the file pass [COMPUTED: pytest -q tests/test_sweep_cadence.py →
63 passed].

### Where the brief's candidate and the code disagree

**They disagree, and the code's reason is the right one for what it guards.** The
brief's candidate was a fast propagating or advected signal that is not the
Rossby wave. The code's floor is about the Rossby wave itself: specifically a
low-degree Rossby wave, which is fast at Earth rate because of n, not Ω
[READ src/solver/cadence.py:48-58,169-181]. Nothing in `cadence.py` refers to
gravity waves, advection by a background jet, or Doppler shifting.

Whether that omission matters is a separate question. For reference, a
gravity-wave mode of degree 4 at H = 10 km has a period of about 7.9 h
[COMPUTED: ω ≈ √(gH·n(n+1))/R]; daily snapshots alias that badly, while 3600 s
slices resolve it. The phase-speed fit reads the Rossby mode from latitude
slices by default (`prefer_slices=True`) [READ
src/analysis/extract_hovmoller.py:90-107], and those are written at 3600 s:
0.056 π per sample for P-01 [COMPUTED]. So the gravity-wave case is not covered
by the floor, but it is also not on the primary measurement path [INFERRED].

### Enforcement gap

**The floor is computed and tested, but nothing applies it at run time.**
`scripts/sweep.py` writes `cadence_overrides` into a plan file under
`runs/_sweep_plans/` [READ scripts/sweep.py:62,162-192]. Neither
`scripts/run_mpi.sh` nor the harness reads that file: `run_mpi.sh` passes the raw
config to the harness [READ scripts/run_mpi.sh:105], and the harness builds its
file handlers from `config["outputs"]` as written
[READ src/solver/harness.py:313-345]. `grep` finds no consumer of
`_sweep_plans` or `cadence_overrides` in `src/` or `scripts/` other than the
writer and `resume_check.py`'s exclusion list [COMPUTED]. The pod recipe in
`docs/COMPUTE.md:123-125` plans and then runs
`scripts/run_mpi.sh configs/phase_speed/P-12.yaml`, which would write P-12's
snapshots at 86 400 s (1.60 π at 4 Ω₀) and P-01's at 86 400 s (1.34 π)
[INFERRED from the code path]. `docs/CONVENTIONS.md:391` says both are
"corrected in every generated plan". That is true of the plan file and not true
of the run.

Practical exposure: the Hovmöller fit prefers slices (3600 s, safe in every P
config [COMPUTED]), so the primary phase-speed measurement is not aliased. The
snapshot stream is, and it is the fallback route when slices are absent
[READ src/analysis/extract_hovmoller.py:102-135].

### Conclusion

Confirmed with corrections. The risk is real: P-01 (n = 2) aliases at 1.34 π per
daily snapshot at Earth rate, and Ω-scaling is the identity there. The cause is
the 1/[n(n+1)] dependence of Rossby-wave speed on degree, **not** a non-Rossby
fast signal as the brief suggested; gravity waves are outside the floor's scope.
The floor is Δt_safe = 0.5 π n(n+1)/(2mΩ) = 32 312 s for P-01, which matches an
independent computation exactly, and it is tested. **It is enforced only in the
plan file, not in the run**: until the harness or `run_mpi.sh` consumes the plan's
overrides, or the configs are edited to the planned cadences, a campaign run as
`docs/COMPUTE.md` describes writes aliased snapshots for P-01 and P-12. This is a
fix for a dedicated session; this document does not change behaviour.

---

## Finding 3 — Session L6's notes were backfilled into CONVENTIONS.md

**Hypothesis.** Session L6 never wrote the Ω-cadence and mode-degree-from-vorticity
notes into `docs/CONVENTIONS.md`, so L7a backfilled them.

### The passages, verbatim

From `docs/CONVENTIONS.md:334-346`:

> **Output cadence must scale with Ω, and aliasing cannot be detected after the
> fact.** The Rossby-Haurwitz angular phase speed `c_ang = −2Ω/[n(n+1)]` is linear
> in rotation rate, so a cadence chosen at Earth rate undersamples the fast members
> of a rotation sweep. When the pattern advances more than half a wavelength
> between samples, phase unwrapping picks the wrong branch and returns a confident,
> precise, **wrong-signed** answer. This cannot be checked on the output: unwrapping
> folds every increment into `(−π, π]`, so the fitted speed satisfies Nyquist *by
> construction* whether or not the true one does. A true step of `1.9π` presents as
> `0.1π` — a beautifully resolved slow wave, and a speed wrong by a factor of
> nineteen with the margin indicator reading comfortable. The only real safeguards
> are an external expectation at analysis time (`expected_c_angular` in
> `src/analysis/fit_phase_speed.py`) and a correct cadence at planning time
> (`src/solver/cadence.py`, wired into `scripts/sweep.py`). See "Sweep execution".

From `docs/CONVENTIONS.md:348-355`:

> **Mode degree is read off vorticity, never off height.** For a single-harmonic
> initial condition the streamfunction, and hence the vorticity, is exactly one
> degree — but the balanced height field is not. The nonlinear balance multiplies
> by `sin(latitude)`, and `μ P_n^m` couples only to `n ± 1`, so the height of a
> clean `n = 4` mode sits almost entirely in degrees 3 and 5 with almost nothing at
> 4. Reading the degree off height gives the wrong answer while looking perfectly
> reasonable. `src/analysis/hough.py:dominant_degree` therefore defaults to
> `field="vorticity"`, and that default is physics, not preference.

Both sit under the heading "Two Session L6 findings that outlive their modules",
whose preamble states that L7a backfilled them [READ docs/CONVENTIONS.md:327-332].

### Provenance

Both passages, and their heading, were added in **`1d352aa`** ("docs: record
pod-handoff tooling conventions", 2026-07-27) [READ git log -S on each passage
-- docs/CONVENTIONS.md]. The file at `1d352aa^` contains neither passage, and no
mention of cadence or `dominant_degree` at all [READ git show
1d352aa^:docs/CONVENTIONS.md | grep]. The same content existed earlier only as
module docstrings [READ src/analysis/hough.py:116-128].

### Consistency with the code

- **Ω-cadence note: consistent, with one qualification.** The dispersion
  relation, the linear-in-Ω argument, and the folding into (−π, π] match
  `src/solver/cadence.py:3-31`. The illustrative 1.9 π → 0.1 π (wrong sign,
  factor 19) is arithmetically correct, as is the code's own 1.60 π → −0.40 π
  example [COMPUTED]. `expected_c_angular` exists in `fit_phase_speed.py`
  [READ src/analysis/fit_phase_speed.py:52,92,139]. The qualification: the note
  describes cadence as rotation-driven only and does not mention the degree-driven
  floor of Finding 2, which the "Sweep execution" section does cover
  [READ docs/CONVENTIONS.md:386-388]. "Wired into `scripts/sweep.py`" is accurate;
  the gap is that sweep.py's output is not wired into the run (Finding 2).
- **Vorticity-degree note: consistent.** `dominant_degree` defaults to
  `field="vorticity"` [READ src/analysis/hough.py:116], and the claim is tested
  against the real P-17 output: degree 4 from vorticity, degree 3 from height
  [READ tests/test_analysis_pipeline.py:748-749; that test passes in the 200-test
  suite, COMPUTED]. The `μ P_n^m → n ± 1` coupling is the standard Legendre
  recurrence [INFERRED].

### Conclusion

Confirmed. Neither note existed in `docs/CONVENTIONS.md` before L7a; both were
added in `1d352aa` and are explicitly labelled as backfilled. The vorticity note
matches the code and its test exactly. The cadence note matches the code's
physics but understates the enforcement story; see Finding 2.

---

## Caveat 1 — the rank heuristic above L1 has never run at its intended width

`RANKS_BY_RESOLUTION = {"L0": 4, "L1": 4, "L2": 8, "L3": 16}`
[READ scripts/sweep.py:75], labelled a heuristic anchored only on the Phase-0
gate's 4-rank L0/L1-size runs [READ scripts/run_mpi.sh comments; docs/COMPUTE.md
resolution table]. No run in the repository is above L1 (V-02 L0, P-17 L0,
I-00 L1) [READ provenance `config.resolution`]; L2 and L3 timings are
"TBD — Session R1" [READ docs/COMPUTE.md:51-52]. This Mac has 8 logical CPUs
[READ sysctl hw.ncpu], so `run_mpi.sh` would cap L3's 16 ranks at 8 here
[READ scripts/run_mpi.sh core-count cap]. **Confirmed: the L2 (8) and L3 (16)
widths have never been run, on this machine or anywhere recorded in the repo.**

## Caveat 2 — sync_pod.sh's ssh transport has been tested only against a local stand-in

`scripts/sync_pod.sh` treats an empty `POD_HOST` as "both sides local"
[READ scripts/sync_pod.sh:30-39], and every test in `tests/test_sync_pod.py`
uses that mode with temporary directories, whose docstring states: "What is *not*
checked here is ssh transport itself; that is Session L7b's job, on the real pod"
[READ tests/test_sync_pod.py:8-12]. Audit check 55 is worded "against the local
stand-in" [READ make verify output]. **Confirmed: the ssh path has never been
exercised.**

---

## Part D — rank parity of the project's own harness

The first integrated test of whether this project's harness gives the same
answer on 1 and 4 MPI ranks.

**Method.** Two disposable `git clone --local` copies at `455558c`
(`/tmp/pw-mpi-n1`, `/tmp/pw-mpi-n4`), `pw` environment, `scripts/env.sh` sourced
by the runner. Config `configs/verification/V-02.yaml` (Williamson case 2, the
exact steady state, L0 64 × 32). The invocation is `scripts/run_mpi.sh`, exactly
as the runner defines it: `RANKS=1` override for n = 1, the resolution heuristic
(4) for n = 4. Each run wrote to a scratch `--output-root` inside its clone,
because `runs/V-02/provenance.json` is tracked and the harness correctly refuses
a completed ID; the real registry and real `runs/` were not touched.
`stop_sim_time` was left at 432 000 s: it already gives five daily snapshots
(t = 0 … 4 d) in about 3 s, and it matches the physical time of the real V-02, so
the comparison in D.6 is like-for-like. `run_mpi.sh` has no dry-run mode of its
own; `--dry-run` is passed through to the harness, which built and validated the
problem on 4 ranks and recorded `mpi_size = 4` [COMPUTED].

**Reader.** Outputs were read with the Session L6 reader
`src.diagnostics.slices.read_handler`. At n = 4, Dedalus writes one file per
rank (`snapshots_s1/snapshots_s1_p{0..3}.h5`, each 8 of 32 colatitude rows) and
a top-level `snapshots_s1.h5` whose datasets are HDF5 virtual datasets
[COMPUTED: h5py `is_virtual` = True]. The reader read both layouts without
modification and reported identical grids [COMPUTED].

**Results** (final snapshot, t = 345 600 s; also the worst case over all five):

| Field | Relative L2 (n=1 vs n=4) | Max abs diff | Max \|field\| | Bit-identical |
|---|---|---|---|---|
| height | 0.000e+00 | 0.000e+00 | 1.260e+03 m | yes |
| vorticity | 0.000e+00 | 0.000e+00 | 1.209e-05 s⁻¹ | yes |

[COMPUTED] The global integrals in the spectra stream (mass, energy, potential
enstrophy) are also bitwise identical between n = 1 and n = 4 [COMPUTED].

The result is better than the 10⁻¹⁴ … 10⁻¹² round-off expected, so the n = 4
run was checked to be genuinely parallel: four per-rank files with disjoint
colatitude bands, four harness completion lines, `mpi_size = 4`, and a
different file hash [COMPUTED]. A plausible reason for exact agreement is that
the latitude decomposition leaves each rank's per-mode arithmetic unchanged and
the scalar averages are read from a single coefficient rather than summed
across ranks [INFERRED]. A caveat: Williamson 2 is a steady state, so even had
round-off differed it would not have grown. A test on an unstable flow (I-00) at
L1 would be stronger.

**Provenance.** `environment.mpi_size` = 1 for the n = 1 run and 4 for the n = 4
run [COMPUTED]. The harness records ranks correctly under Open MPI. It reads
`OMPI_COMM_WORLD_SIZE` rather than `comm.size` [READ src/solver/harness.py:178],
so under any other MPI implementation it would record 1 regardless of the real
rank count [INFERRED]. `environment.yml` does not pin the MPI implementation
[READ environment.yml]; the lock file pins `openmpi=5.0.10`
[READ environment.lock.yml:205].

**Timing** (informational, L0 is far too small to scale):

| Ranks | Harness `wall_seconds` | Outer wall incl. MPI start-up |
|---|---|---|
| 1 | 3.403 s | 6.49 s |
| 4 | 2.687 s | 7.91 s |

Solver speed-up 1.27× on 4 ranks; end to end, slower, because of launcher start-up
[COMPUTED].

**Against the real V-02 (D.6).** The n = 1 scratch result is bit-identical to
the July L5 run `runs/V-02` at the same physical time, for height and vorticity
[COMPUTED]. The solver is deterministic across a three-month gap and across the
iCloud relocation.

**Verdict: PROJECT HARNESS AGREES ACROSS RANK COUNTS** (relative L2 = 0, pass
criterion < 1e-10).
