# CLAUDE.md

Study repo for pumping at existing reservoir hydro (carrier `hydro`) with
PyPSA-Eur. Model code: submodule `pypsa-eur` (fork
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
  to PyPSA/pypsa-eur; I write upstream posts myself.
- In the own repos Claude posts without my review, and names every post
  (issue, comment, PR, with link) in the session right after posting.
- Posts are precise and easy to scan. Before posting, run the prose through
  the `humanizer` skill (embedded mode); headings, tables, numbers, code,
  links and the bug-issue structure stay as they are.
- Issues, comments and PRs on GitHub only carry what matters for the
  development: findings on code, data, configs and results. Problems of
  the local environment (solver licences, cluster, accounts, credentials)
  are clarified with me in the session and never posted.
- AI content is marked, following PyPSA-Eur `doc/contributing.md` (AI-based
  Contributions): issue and PR descriptions stay short and human; longer generated parts (tables, derivations,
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
- Snakemake runs in `pypsa-eur`; config paths there are
  `../configs/...`, including `run: scenarios: file:`.
- The submodule pins the model version. Update it only on purpose, commit the
  new pointer and say which fork commit a result was computed with.
- Notebooks are committed with outputs; network files (`*.nc`) never.

## Cluster (SLURM)
- Login node: editing, git, `gh`, `snakemake -n`, notebooks, small solves
  (synthetic networks that finish within minutes).
- Workflow runs go through `sbatch`, partition `normal` (account
  `vivaorg_18040237`, time limit 24 h, large nodes). Solver threads in the
  run config must match `--cpus-per-task`.
  Follow with `squeue`/`sacct`, read `jobs/<job>_<id>.out/.err` and the
  Snakemake logs.
- Job header: only `--job-name`, `--partition=normal`,
  `--account=vivaorg_18040237`, `--cpus-per-task`, `--mem`, `--time`, `--output=%x_%j.out`, `--error=%x_%j.err`; no mail, no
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
  512 MiB parts) before use; a
  resumed download once left a corrupt cutout with the right size.
- Ask before downloading large datasets.

## Results
- Report numbers, explain deviations, never tolerate them away. Equal
  objective with different dispatch is LP degeneracy; say so.
