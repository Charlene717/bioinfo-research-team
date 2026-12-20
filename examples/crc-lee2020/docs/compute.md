# Compute environment — crc-lee2020

Read by every agent before running heavy work. Fill in once; update when the setup changes.

## Where analyses run
| Machine | Use for | RAM / cores / GPU | Notes |
|---|---|---|---|
| cloud session (this run) | everything | about 8 GB RAM / 2 cores / no GPU | Python 3 only (no R). scanpy 1.13, anndata 0.14, PyDESeq2 0.7, statsmodels, gseapy, leidenalg. Network: GEO (ncbi.nlm.nih.gov) is reachable; Zenodo and CELLxGENE are not. |

## Memory rules for this machine
- Never hold a dense cells x genes matrix in memory. Convert the GEO text matrices to sparse `.h5ad` in chunks; work per sample or on pseudobulk tables where possible.
- One heavy step at a time (2 cores). Save intermediate objects to `results/objects/` and reload instead of recomputing.
- Run analysis scripts non-interactively from the project root; each script reads `config/` and writes only under `results/` or `data/processed/`.

## Cluster (fill in if used)
- Scheduler: _SLURM_ · account/project code: _…_
- Partitions/queues and limits (wall time, memory, GPUs): _…_
- Software: `module load …` lines, or container image (Apptainer, pinned by digest): _…_
- Storage: home `…` (quota) · scratch `…` (purge policy) · project `…`
- Data transfer node / method: _…_

## Rules
- No heavy work on login nodes; use `sbatch`/`srun` (`workflow/slurm/job.sbatch` as template).
- Test on a small subsample with short wall time first; size the real job from `seff`/`sacct` of the test.
- Keep data on scratch/project storage; copy results back and checksum them before scratch is purged.
