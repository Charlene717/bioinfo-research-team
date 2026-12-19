#!/bin/bash
# Template SLURM job. Copy per step (e.g. 03_integrate.sbatch); set resources explicitly.
# Test first on a subsample with a short --time, then size the real job from `seff <jobid>`.
#SBATCH --job-name=STEP_NAME
#SBATCH --account=ACCOUNT
#SBATCH --partition=PARTITION
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --output=results/logs/%x_%j.out
#SBATCH --error=results/logs/%x_%j.err
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
# module load ...            # or: apptainer exec image.sif ...
echo "job $SLURM_JOB_ID on $(hostname) started $(date -Is)"
Rscript analysis/NN_step.R   # or: python analysis/NN_step.py
echo "finished $(date -Is)"
