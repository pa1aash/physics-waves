# Pod handoff — expectations for Session L7b

Written at the end of the Mac-restore session (2026-11-02), after the Mac
working copy moved out of iCloud to `~/dev/physics-waves`. It states what the pod
session should find, what it will not find, and what it must check before it
spends any compute.

## Commit the pod must be at

`origin/main` at or after the commit that added this file. Find it with
`git log -1 --format=%H -- docs/POD_HANDOFF.md`. That commit is code-identical
to `455558c` (the L7a head): the restore session changed only `docs/`. If
`git log 455558c..origin/main -- src scripts tests configs Makefile` prints
anything, someone changed code after this handoff; read those commits first.

## What the pod does not have (gitignored)

| Path | On the Mac | On the pod |
|------|-----------|-----------|
| `runs/` bulk output (HDF5) | V-02, P-17, I-00 L5 proof runs | absent. The tracked `runs/*/provenance.json` and EVP JSONs arrive with `git pull`; the HDF5 beside them does not. Bring runs across with `scripts/sync_pod.sh pull <RUN_ID>` (pod → Mac) only. |
| `data/external/` | 1.1 GB ERA5/NCEP, checksums in `data/external/checksums.sha256` | absent unless fetched on the pod. Not needed for the verification or phase-speed campaigns. |
| The local tooling directory (settings plus five command wrappers) | present | absent. `scripts/pod_bootstrap.sh` step 8 recreates its auto-commit hook config. The wrappers are thin `make` aliases (`docs/CLI_COMMANDS.md`); use `make` directly. |
| `.venv/`, caches, `physics_waves.egg-info/` | present | irrelevant; the pod uses its own `pw` under `/workspace/miniforge3`. |

## Preflight the pod session runs before anything else

    cd /workspace/physics-waves
    git status --porcelain                  # must be empty
    git pull --ff-only
    git rev-parse HEAD; git ls-remote origin refs/heads/main   # must match
    conda activate pw && source scripts/env.sh
    conda list -n pw | grep -E "openmpi|mpich"   # must be openmpi (see below)
    mpiexec --version
    nproc
    make verify                              # must print VERIFY: PASSED

**MPI implementation.** The Mac reference is Open MPI 5.0.10
(`docs/COMPUTE.md`, "Mac reference environment"). `environment.yml` does not pin
the implementation, and the harness reads the rank count from
`OMPI_COMM_WORLD_SIZE` (`src/solver/harness.py:178`). If the pod resolved MPICH,
every run's provenance would record `mpi_size: 1` regardless of the real count.
Stop and fix the environment before running a campaign.

**Rank parity on the pod.** Repeat the Mac test once:
`RANKS=1 scripts/run_mpi.sh configs/verification/V-02.yaml --output-root /tmp/parity-n1`
and the same without `RANKS` to `/tmp/parity-n4`, then compare the final
snapshot with `src.diagnostics.slices.read_handler(..., runs_root=...)`. Writing
to `--output-root` outside `runs/` keeps the real V-02 ID untouched.

## MPI parity result from the Mac

The project's own harness gives **bit-identical** height and vorticity on 1 and
4 ranks (V-02, L0, relative L2 = 0, max abs = 0), and records `mpi_size` 1 and 4
correctly under Open MPI. It is also bit-identical to the L5 `runs/V-02`. Full
details: `docs/L7A_FINDINGS.md`, Part D. A steady state does not amplify
round-off; a parity check on I-00 at L1 is the stronger pod-side test.

## Known open items L7b inherits

- **Cadence plan is not applied at run time.** `scripts/sweep.py` writes the
  Nyquist and density cadence overrides to `runs/_sweep_plans/*.json`, but
  `scripts/run_mpi.sh` passes the raw config to the harness, which uses the
  stated cadences. P-01 and P-12 snapshots would be written at 86 400 s (1.34π and
  1.60π per sample). Slices (3600 s, the primary phase-speed input) are safe.
  Do not run P-01 or P-12 until this is resolved. `docs/L7A_FINDINGS.md`,
  Finding 2.
- **The rank heuristic above L1 is untested.** L2 = 8 and L3 = 16 ranks have
  never run. Session R1 replaces them with measurements.
- **ssh transport of `scripts/sync_pod.sh` is untested.** Only the local
  stand-in mode (`POD_HOST=""`) has run. Exercise `DRY_RUN=1 scripts/sync_pod.sh
  push` against the real pod before relying on it.

## Cross-machine rule for run-state files

These tracked files are rewritten by automation at run time, so two machines
running campaigns would conflict on them:

| File | Written by |
|------|-----------|
| `configs/RUN_REGISTRY.md` | harness `--update-registry` (`src/solver/harness.py:505`) |
| `docs/COMPUTE.md`, between `<!-- cost-log:begin -->` and `<!-- cost-log:end -->` | `scripts/cost_log.py --update-doc` |
| `runs/<ID>/provenance.json` (tracked by `.gitignore` negation) | harness, every run |
| `runs/EVP-hough/hough_modes.json`, `runs/EVP-jet-stability/growth_rates.json` | `src/solver/evp_hough.py`, `src/solver/evp_stability.py` |
| `configs/**/*.yaml` | `scripts/resolve_configs.py` (`make configs`) |
| `runs/<ID>/` moved to `runs/_archive/` (a tracked provenance shows as deleted) | `scripts/resume_check.py --apply` |

**Rule (proposed, not yet enforced): the machine that runs a campaign owns these
files for that campaign.** It runs `git pull --ff-only` before starting, and
commits and pushes the registry, provenance and cost-log changes in one commit as
soon as the campaign ends. The other machine does not run `--update-registry`,
`cost_log.py --update-doc`, `make configs` or the EVP solvers while a campaign is
in flight elsewhere, and pulls before touching any file in the table. In
practice: production campaigns run on the pod; the Mac runs L0 only with
`--output-root` outside `runs/` and without `--update-registry`.

## Human actions when the pod is started or recreated

- The SSH host and port in `~/.ssh/config` (entry `runpod-physics-waves`) change
  with a new pod and must be updated by hand.
- Attach the **existing** network volume (`sole_tomato_gull`, mounted at
  `/workspace`), not a new one, so the repository and `/workspace/miniforge3`
  survive.
- The pod user's local home does not survive recreation. `scripts/pod_bootstrap.sh`
  rebuilds it and will ask for a new deploy key to be added on GitHub.
