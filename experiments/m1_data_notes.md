# M1 recording notes (2026-12-06, Ubuntu, ~/surf/data/m1)

One session, 21:15-22:05. Each folder has a sibling `_tactile` folder.

## Use
- tap_none_1206_2115 (session start), tap_none_1206_2205 (session end): camera-tactile time offset and drift
- grasp / touch, 7 objects: solder (grasp _2119), sauce, paper, mcu (grasp _2140), chess_up, chess_flat, dice
- empty_none_1206_2158, jawblock_none_1206_2202

## Exclude
- grasp_solder_1206_2117: aborted run, superseded by grasp_solder_1206_2119
- grasp_mcu_1206_2139: aborted run (3 episodes), superseded by grasp_mcu_1206_2140
- grasp_test_*: bring-up tests

## Not recorded, by design
- jawclose: the moving jaw never touches the pad (pad is on the fixed jaw), so jawclose is the same as empty.
- armmove: out of scope (arm stays locked in every M1 trial).

## Known issues
- Record loop ran below 30 Hz (median 27-29 Hz, solder ~24 Hz). Use t_obs from frames_*.csv, not frame_index/30.
- Stalls of 1-2 s (no video/state frames) inside: grasp_chess_flat ep 6, 9; grasp_chess_up ep 0; grasp_sauce ep 9;
  touch_chess_flat ep 1. Treat as don't-care.
- grasp_dice_1206_2150 ep 8: the episode ends while the jaw opens (8.3 s); the dice leaves the pad in the
  1.4 s gap before ep 9, so that release has no camera ground truth: don't-care. Onset and hold are fine.
- grasp_dice_1206_2150 ep 5: the dice flew out (gripper closed to 1.8, tactile barely above baseline). Keep it:
  fly-outs are real data, label from the camera as usual.
- Between episodes there is a ~1.4 s gap with no video/state (episode save); raw tactile is continuous.
