#!/usr/bin/env bash
# Teleop dry run with front (C270) + wrist cameras. Close Cheese first.
# Usage: bash policy/teleop_test.sh [exposure] [gain]   (passed to cam_lock.sh, defaults 250 / 192)
set -e
bash ~/so101/cam_lock.sh "${1:-250}" "${2:-192}"

source ~/miniforge3/etc/profile.d/conda.sh
conda activate lerobot

lerobot-teleoperate \
  --robot.type=so101_follower \
  --robot.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79015576-if00 \
  --robot.id=my_follower \
  --robot.cameras="{ front: {type: opencv, index_or_path: /dev/v4l/by-id/usb-046d_0825_84DD86C0-video-index0, width: 640, height: 480, fps: 30, warmup_s: 3}, wrist: {type: opencv, index_or_path: /dev/v4l/by-id/usb-lihappe8_Corp._USB_2.0_Camera-video-index0, width: 640, height: 480, fps: 30, rotation: 180, warmup_s: 3}}" \
  --teleop.type=so101_leader \
  --teleop.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B8E112511-if00 \
  --teleop.id=my_leader \
  --display_data=true
