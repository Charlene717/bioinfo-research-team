# Compute environment — {{PROJECT_NAME}}

Read by every agent before running heavy work. Fill in once; update when the setup changes.

## Where analyses run
| Machine | Use for | RAM / cores / GPU | Notes |
|---|---|---|---|
| _laptop_ | small tests, plots | | |
| _workstation_ | | | |
| _cluster (e.g. NCHC Taiwania)_ | integration, alignment, large jobs | | |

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
