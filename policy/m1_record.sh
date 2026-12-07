#!/usr/bin/env bash
# M1 contact-detection data: one dataset per (type, object), one episode per trial.
# Close Cheese first. Usage: bash policy/m1_record.sh TYPE OBJECT [NUM_EPISODES]
#   TYPE   grasp     place object between the jaws by hand, close, hold a few s, open, take it away
#          touch     gripper still (a different opening each trial), push the object onto the pad by
#                    hand, hold, take it away
#          empty     close the empty gripper to a different opening each trial (like the object sizes,
#                    sometimes fully), hold 2-3 s, open; nothing touches the pad
#          jawclose  close until the jaws touch each other, open
#          jawblock  hold the moving jaw from outside by hand (not touching the pad), close the leader
#                    so the follower jaw stalls (large position error, no pad contact), hold, open
#          armmove   nothing touches the pad, move the arm / twist the wrist (one long episode)
#          tap       press the pad once with a finger in the C270 view (camera-tactile time offset)
#   OBJECT short name without spaces (e.g. block, eraser, sponge); use "none" for empty/jawclose/jawblock/armmove/tap
# Arm lock: the follower is held at the pose saved in policy/m1_arm_pose.json (2026-12-06). If any
# arm joint is more than 5 deg away at start, the script stops without enabling torque: move the arm
# there by hand and restart. Hold the arm until the
# terminal prints "[lock] follower arm held at ..."; from then on the arm stays there (torque on) and
# only the gripper follows the leader. The follower gripper starts following once the leader gripper
# is within 15 of it (the terminal says where to move it). armmove is the exception: full teleop.
# Every trial is its own episode: do the trial, then Right arrow to end it (no time limit, no reset
# phase, the next trial starts right away). Left arrow = redo this trial, Esc = stop.
# Task string: "m1 type=<TYPE> object=<OBJECT>". Output: ~/surf/data/m1/<TYPE>_<OBJECT>_<mmdd_HHMM>
# and the sibling _tactile folder. Front camera only: C270 1280x720 MJPG 30 fps.
set -e
TYPE=$1
OBJ=$2
case "$TYPE" in
  grasp) N=10 ;; touch) N=5 ;; empty|jawclose|jawblock) N=10 ;; armmove) N=1 ;; tap) N=3 ;;
  *) echo "TYPE must be grasp|touch|empty|jawclose|jawblock|armmove|tap"; exit 1 ;;
esac
[ -n "$OBJ" ] || { echo "need OBJECT (use none for empty/jawclose/jawblock/armmove/tap)"; exit 1; }
N=${3:-$N}
LOCK=true
[ "$TYPE" = armmove ] && LOCK=false
cd "$(dirname "$0")/.."
# C270: auto exposure and auto white balance, but keep 30 fps (exposure_dynamic_framerate=0).
# Do not use ~/so101/cam_lock.sh here: its WB 2800 K gives a blue cast under this light.
v4l2-ctl -d /dev/v4l/by-id/usb-046d_0825_84DD86C0-video-index0 -c auto_exposure=3,white_balance_automatic=1,exposure_dynamic_framerate=0

source ~/miniforge3/etc/profile.d/conda.sh
conda activate lerobot

NAME=${TYPE}_${OBJ}_$(date +%m%d_%H%M)
mkdir -p ~/surf/data/m1
python tactile/record_with_tactile.py \
  --tactile.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B7E007322-if00 \
  --tactile.lock_arm=$LOCK \
  --tactile.lock_pose=policy/m1_arm_pose.json \
  --robot.type=so101_follower \
  --robot.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79015576-if00 \
  --robot.id=my_follower \
  --robot.cameras="{ front: {type: opencv, index_or_path: /dev/v4l/by-id/usb-046d_0825_84DD86C0-video-index0, width: 1280, height: 720, fps: 30, fourcc: MJPG, warmup_s: 3}}" \
  --teleop.type=so101_leader \
  --teleop.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B8E112511-if00 \
  --teleop.id=my_leader \
  --display_data=true \
  --dataset.repo_id=thomas/m1_$NAME \
  --dataset.root=$HOME/surf/data/m1/$NAME \
  --dataset.single_task="m1 type=$TYPE object=$OBJ" \
  --dataset.num_episodes="$N" \
  --dataset.episode_time_s=86400 \
  --dataset.reset_time_s=0 \
  --dataset.streaming_encoding=true \
  --dataset.vcodec=h264 \
  --dataset.encoder_threads=2 \
  --dataset.push_to_hub=false
