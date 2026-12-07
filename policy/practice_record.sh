#!/usr/bin/env bash
# Practice / test recording with the live tactile view (record_with_tactile.py), throwaway dataset.
# Close Cheese first. Usage: bash policy/practice_record.sh [NUM_EPISODES=3] [EPISODE_S=86400]
# EPISODE_S defaults to 24 h, i.e. no time limit: end each episode with the Right arrow.
# Videos are encoded while recording (streaming, h264), so saving an episode is near-instant.
# Default libsvtav1 encoded after each episode took ~1 min per 100 s on this laptop.
# Output: ~/surf/data/practice_<time> and ~/surf/data/practice_<time>_tactile (delete when done).
# Keys during recording (lerobot): Right arrow = end episode early, Left arrow = re-record, Esc = stop.
set -e
cd "$(dirname "$0")/.."
bash ~/so101/cam_lock.sh

source ~/miniforge3/etc/profile.d/conda.sh
conda activate lerobot

NAME=practice_$(date +%m%d_%H%M)
python tactile/record_with_tactile.py \
  --tactile.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B7E007322-if00 \
  --robot.type=so101_follower \
  --robot.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79015576-if00 \
  --robot.id=my_follower \
  --robot.cameras="{ front: {type: opencv, index_or_path: /dev/v4l/by-id/usb-046d_0825_84DD86C0-video-index0, width: 640, height: 480, fps: 30, warmup_s: 3}, wrist: {type: opencv, index_or_path: /dev/v4l/by-id/usb-lihappe8_Corp._USB_2.0_Camera-video-index0, width: 640, height: 480, fps: 30, rotation: 180, warmup_s: 3}}" \
  --teleop.type=so101_leader \
  --teleop.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B8E112511-if00 \
  --teleop.id=my_leader \
  --display_data=true \
  --dataset.repo_id=thomas/$NAME \
  --dataset.root=$HOME/surf/data/$NAME \
  --dataset.single_task="Pick the object out of the box and place it in the bowl." \
  --dataset.num_episodes="${1:-3}" \
  --dataset.episode_time_s="${2:-86400}" \
  --dataset.reset_time_s=20 \
  --dataset.streaming_encoding=true \
  --dataset.vcodec=h264 \
  --dataset.encoder_threads=2 \
  --dataset.push_to_hub=false
