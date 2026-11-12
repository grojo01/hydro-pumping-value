# CLAUDE.md

Study repo for pumping at existing reservoir hydro (carrier `hydro`) with
PyPSA-Eur. Model code: submodule `workflows/pypsa-eur` (fork
grojo01/pypsa-eur, branch `hydro-pumping`). Feature changes happen in the
fork (issues and PRs there), not here. Study tasks are issues in
grojo01/hydro-pumping-value.

## Language
- Talk to me in German.
- Everything in the repo and on GitHub in English.
- Say "shadow price", not "dual value".

## GitHub
- Before any `gh` command that writes, check that it targets
  grojo01/hydro-pumping-value (or grojo01/pypsa-eur for feature issues). Never write
  to PyPSA/pypsa-eur.
- Issues, comments and PRs on GitHub only carry what matters for the
  development: findings on code, data, configs and results. Problems of
  the local environment (solver licences, cluster, accounts, credentials)
  are clarified with me in the session and never posted.
- AI content is marked, following PyPSA-Eur `doc/contributing.md` (AI-based
  Contributions): issue and PR descriptions stay short and human, and I
  review them before posting; longer generated parts (tables, derivations,
  logs) go into a collapsed
  `<details><summary>AI-generated details (<model>)</summary>` block, never mixed
  with the human text. Comments posted by Claude end with a footer naming
  the model in use, e.g. `*Drafted with Claude Code (Claude Opus 5.5).*`;
  the `<details>` summary names it too.
- Work on one issue at a time; read it with comments first. Commits end
  with `Refs #<issue>`, then `Co-Authored-By:`; commit style as in the fork's
  CLAUDE.md (local, `/workdir/bt713593/pypsa-eur/CLAUDE.md`, section Commits).
- Work for an issue goes on a branch `<short-name>` (e.g. `verification`)
  and into `main` through a PR with `Closes #<issue>`; the
  PR is the record of what belongs to the issue. Small changes without an
  issue (typos, README, `.gitignore`, this file) go directly on `main`.

## Layout
- Run configs in `configs/<experiment>/`, job scripts in `jobs/`, notebooks
  in `notebooks/`, exported tables and figures in `results/<experiment>/`.
- Snakemake runs in `workflows/pypsa-eur`; config paths there are
  `../../configs/...`, including `run: scenarios: file:`.
- The submodule pins the model version. Update it only on purpose, commit the
  new pointer and say which fork commit a result was computed with.
- Notebooks are committed with outputs; network files (`*.nc`) never.

## Cluster (SLURM)
- Login node: editing, git, `gh`, `snakemake -n`, notebooks, small solves
  (synthetic networks that finish within minutes).
- Workflow runs go through `sbatch`, partition `edu` (account
  `posix_stud`). Solver threads in the run config must match
  `--cpus-per-task`. Show me the job script and submit only after I agree.
  Follow with `squeue`/`sacct`, read `jobs/<job>_<id>.out/.err` and the
  Snakemake logs.
- `edu` nodes: `s75e01` (typE: 128 cores, 384 GB, 2x L40s, shared) and
  `s74g01` (typG: 256 cores, 768 GB, powered down when idle, needs boot
  time). SLURM enforces 4 h (`MaxTime`; past jobs were killed at 4:00); the
  2 h on the cluster website is not enforced. Other partitions (normal, GPU,
  dev) only on request via a chair.
- Job header: only `--job-name`, `--partition=edu`,
  `--account=posix_stud` (required, submission fails without it),
  `--cpus-per-task`, `--mem`, `--time`, `--output=%x_%j.out`, `--error=%x_%j.err`; no mail, no
  options that repeat defaults. Template: `jobs/template.sh`.
- Sizing: request what the run needs; a shorter `--time` starts earlier via
  backfill. Check `sacct -o MaxRSS,Elapsed` of past runs first. Reference: an
  early exploratory run (ES/PT, 6 clusters, 3 h, 6 runs, not a scope
  decision) took 21 min at 16 cores and 64 GB (22.7 GB peak in
  preprocessing).
- Long workflows: rerunning the same job continues thanks to
  `--rerun-incomplete`. To split, chain jobs with
  `sbatch --parsable` and `--dependency=afterok:<jobid>` (e.g. preprocessing
  with `--until compose_network`, then solving), or use `--array` with
  `%A_%a` in the output names for independent scenarios.
- Downloads: compute nodes have internet. Verify large files against the
  server (size and, for data.pypsa.org, the multipart ETag; the cutout uses
  500 MiB parts) before use; a
  resumed download once left a corrupt cutout with the right size.
- Ask before downloading large datasets.

## Results
- Report numbers, explain deviations, never tolerate them away. Equal
  objective with different dispatch is LP degeneracy; say so.
