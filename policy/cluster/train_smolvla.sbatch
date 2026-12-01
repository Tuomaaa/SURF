#!/usr/bin/env bash
# Fine-tune SmolVLA (lerobot/smolvla_base) on one LeRobot dataset. lerobot 0.4.4.
# Copy to the cluster: scp policy/cluster/train_smolvla.sbatch slurm.csse.rose-hulman.edu:~/surf/cluster/
# Usage (on the cluster):
#   smoke test:  STEPS=50 DS=sisyphus_2a sbatch ~/surf/cluster/train_smolvla.sbatch
#   real run:    DS=inbox_v1 sbatch ~/surf/cluster/train_smolvla.sbatch
#   camera names: RENAME='{"observation.images.front": "observation.images.camera1", "observation.images.wrist": "observation.images.camera2"}'
# Dataset is read from ~/surf/data/$DS (fall back to ~/so101/data/$DS).
# Use only the GPU Slurm gives you: GPUs are not isolated by cgroup, so never set CUDA_VISIBLE_DEVICES yourself.
#SBATCH -J smolvla
#SBATCH -p gpu
#SBATCH --gres=gpu:nvidia_l40s:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 12:00:00
#SBATCH -o %x-%j.out

set -e
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate lerobot
export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$LD_LIBRARY_PATH"
echo "CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES"
nvidia-smi -L

STEPS=${STEPS:-20000}
DS=${DS:?set DS=<dataset folder name>}
BS=${BS:-64}
RENAME=${RENAME:-'{"observation.images.front": "observation.images.camera1", "observation.images.wrist": "observation.images.camera2"}'}
ROOT="$HOME/surf/data/$DS"
[ -d "$ROOT" ] || ROOT="$HOME/so101/data/$DS"
SAVE=$(( STEPS < 5000 ? STEPS : 5000 ))
OUT="$HOME/surf/outputs/smolvla_${DS}_${SLURM_JOB_ID}"
mkdir -p "$HOME/surf/outputs"

lerobot-train \
  --policy.path=lerobot/smolvla_base \
  --policy.device=cuda \
  --policy.push_to_hub=false \
  --dataset.repo_id="thomas/$DS" \
  --dataset.root="$ROOT" \
  --rename_map="$RENAME" \
  --output_dir="$OUT" \
  --job_name="smolvla_$DS" \
  --steps="$STEPS" \
  --save_freq="$SAVE" \
  --batch_size="$BS" \
  --num_workers=6 \
  --wandb.enable=false

echo "done -> $OUT"
