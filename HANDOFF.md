# Handoff: SURF tactile project (updated 2026-12-05)

Read CLAUDE.md first. Pin map and CubeMX settings are in firmware/README.md.

## Start here: Ubuntu recording machine (2026-12-05)
Work moves from the Windows laptop to the Ubuntu laptop that drives the robot. The Windows session is not needed for recording. Code reaches the Ubuntu machine through GitHub (Tuomaaa/SURF). Data (`data/`, datasets) is never committed.

Status:
- Hardware done: pad superglued on the fixed jaw, readout board on the gripper body, F103 hangs on its Dupont wires (hot glue on the pin ends). Idle preload is small and stable (see the 12-05 entry below).
- Front camera: on the wall, top-down; sees arm, gripper, box entrance and bowl, not the box interior (intended). Wrist camera mounted. Box lies on its side, opening toward the arm; dark inside on purpose.
- USB: laptop USB-C goes to the dock, charger into the dock's PD port. Cameras on the laptop's USB-A ports where possible; arms and tactile on the dock.
- Cluster ready: `policy/cluster/train_smolvla.sbatch` (copy at ~/surf/cluster/), smoke test passed.
- Not written yet: contact ground-truth labeling tool, M1 analysis (TacVLA threshold / improved threshold / Bayes filter), async inference config for eval.
- Email to Yu She: hard deadline 12/7 (Mon). Claude proposed moving it to 12/10; Thomas has not decided.

Next steps, in order:
1. Serial ports: use `/dev/serial/by-id/...` paths for both arm boards and the tactile CH343 (ttyACM numbers change on replug). Tactile: CH343, 2 Mbaud, frames 0xAA 0x55 + 512 bytes (16 rows x 32 cols, uint8). Use rows r0-r11 and cols c0-c30 only.
2. Cameras: `lerobot-find-cameras opencv`, fix the index or path of front and wrist. Keep the names `front` and `wrist` (the sbatch RENAME maps them to camera1 / camera2).
3. One teleop pass through the whole task: front view keeps the bowl visible at place, nothing hits the camera, wrist view inside the box shows the jaw/object contact after offline brightening (needed for ground truth). Webcams auto-expose; check the real image.
4. Tap test for the camera vs tactile offset: press the pad in view of the wrist camera, compare the video frame of first contact with the tactile rise. Pass the result to `tactile/align_tactile.py --offset_ms`.
5. Two test episodes with `tactile/record_with_tactile.py` (same args as lerobot-record plus `--tactile.port`), then `python tactile/align_tactile.py <dataset_root>`. Check the tactile rate (~41-48 Hz), lag, and that no `[tactile] WARNING` appeared. This wrapper has never run on the real robot: expect to debug it.
6. 50 demos. Dataset root suggestion: ~/surf/data/inbox_v1, repo_id thomas/inbox_v1. Re-record an episode if the tactile warning appears.
7. The Ubuntu machine cannot reach the cluster (no VPN). The Windows (Rose laptop) session relays the dataset with `scp -3` to `~/surf/data/inbox_v1`, checks md5, then runs `DS=inbox_v1 sbatch ~/surf/cluster/train_smolvla.sbatch`. Use only the GPU Slurm assigns. Cluster rules: `docs/03_cluster注意事项.md`.
8. Ground-truth labels + M1 offline; baseline eval x20 with async inference.

Tactile handling rules (from the tests below):
- After a press about 30% of the signal stays for >30 s, and the idle baseline shifts between sessions. Re-baseline at the start of each episode (gripper open, first ~0.5 s). Raw frames are all kept, so this is done in analysis, not in the recorder.
- Do not touch or re-mount the pad stack until the demos and eval are done.
- `tactile/heatmap.py` window does not close with its X button: kill the python process.

## Verified
- Build: VS Code STM32 bundle tools in `~/AppData/Local/stm32cube/bundles` (gnu-tools-for-stm32 14.3.1, cmake, ninja). `cmake --preset Debug && cmake --build --preset Debug` in firmware/.
- Flash: `STM32_Programmer_CLI -c port=SWD mode=UR -w build/Debug/firmware.elf -v -rst`. ST-Link is plugged in only while flashing; its absence is normal.
- Serial: CH343 = COM13, 2 Mbaud. Mode 0 stream: 514-byte frames, no misalignment.
- 595 chain works after the CLK short fix (mode 4, meter readings all correct).
- Column mapping: U2 QA -> c0, U3 QA -> c8, U3 QB -> c9. Columns are in SC1..SC32 order, no remap.
- Row 0 (4067 I0) verified. The other 15 mux channels were never verified on the board itself.

## Old board: row FPC fault
- Wire from U2 QA touched to the row FPC electrodes: only r5, r7, r8, r9, r10 conduct. Not a contiguous group, so FPC thickness / loose fit does not explain it.
- User's diagnosis: FPC1 connector solder joints. The corners were soldered first, the middle lifted, cold joints.
- User is soldering a NEW readout board. All Mouser parts are used up; reorder is on the schedule (todo td-5mnf).

## New board status (2026-11-21)
- Soldered, Dupont wires fixed (A0, D4/D5 swapped, D7). Mux side OK: rows r0-r11 pass the leg test. Sensor row FPC has only 12 pins, so r12-r15 are unused.
- 32-pin connector: about 1/3 of the legs were open after each rework. In the last rework two legs came off. No FPC connectors are left.
- Suspected root cause (NOT verified): the board footprints are for the LCSC parts in BOM_32x16.csv (FFC05001-16SBB124W5M C2856801, THD0515-32CL-SN C283153). The parts used were Mouser Hirose FH12. Board FPC2 pads: 0.3 x 1.2 mm, 0.5 mm pitch, mounting pads 1.5 x 1.8 mm, 2.7 mm behind the signal pad row (from gerber_x paste layer). I could not get the FH12 datasheet (Hirose 403, Arrow mirror timed out), so the land patterns were not compared.
- FH12 vs board footprint (KiCad lib vs gerber): mounting tab is 3.25 mm from the signal row on FH12, 2.7 mm on the board (32-pin); about 0.85 mm off on the 16-pin. Partial explanation for the open legs. No DigiKey/Mouser part in the KiCad lib matches the board footprint.
- I later withdrew the footprint-offset theory: a uniform offset cannot cause scattered opens. The likely cause is height (mounting-tab solder lifts the body) or dry pads after solder wick.
- Decision (2026-11-22): JLC PCBA rejected (cost). FH12 reordered from Mouser as spares. Meanwhile the column sensor FPC is soldered directly to the FPC2 pads. If that works, keep it; do not swap to FH12.
- JLC order files stay in `reference/readout_board_32x16/jlc_order/` in case they are needed.
- Pad goes on the fixed jaw (changed 2026-11-22, see CLAUDE.md). Jaw-to-jaw contact at full close is real signal: label it "no object contact" (gripper position tells it apart).

## Week plan to 2026-11-30 (in the IIIITTTTI schedule)
- Replanned 11/25: Mouser parts arrive Fri 11/27 (USPS).
- 11/26-27 before parts: capture setup, recording script with vision (tactile hook left open), cluster smolvla extras + async inference, tactile encoder + gating code.
- 11/27 actuator on + bench imaging. 11/28 mount on fixed jaw, tactile alignment in the recording script, 50 demos with tactile, submit SmolVLA vision-only training at night.
- 11/29 camera ground truth, milestone 1, online p_t. Replanned 11/30: email hard deadline moved to Mon 12/7 (see docs/01).
- `tactile/legtest.py [PORT] cols|rows [TH]` logs which legs light during a leg test.

## Column FPC status (2026-11-22 evening)
- NOT direct-soldered. The user desoldered a connector from another board and soldered it on FPC2. The FPC is NOT plugged in yet: legtest touches the connector pins.
- 2026-11-23 result: legtest cols 31/32. Only leg 32 (U5 QH, pin 7 -> connector pin 32) is missing. Accepted: crop column c31 in software.
- Root causes found on 11-23:
  - The VCC Dupont wire (F103 3.3V -> header +5V pin) was intermittent. All 595 pin 16 read 0V, so every reading was 0. Many earlier confusing results were probably this wire. Replace it if readings drop out again.
  - U5 SER (pin 14) was floating: the DC reading drifted down (0.6V -> 0.46V) while U4 pin 9 (Q'H) read a steady 100 mV in mode 0. U5 got clocks but no data.
- Lessons: never measure resistance / continuity with power on (595 outputs that are low read as 0 ohm to GND). A beep or a 0V difference between two points does not prove a connection (the meter's 10M input pulls a floating node). In mode 0 a working column output reads about 100 mV DC, a working clock about 30 mV.
- `tactile/probe_live.py` prints hot columns on every change (legtest.py prints each column only once).
- 2026-11-30 software ready (Claude):
  - Cluster: lerobot env now has smolvla + async extras (transformers 4.57.6, grpcio 1.73.1); smolvla_base and SmolVLM2-500M weights cached. `policy/cluster/train_smolvla.sbatch` (copy at ~/surf/cluster/) passed a 50-step smoke test on ~/so101/data/sisyphus_2a (job 48060). Camera names go through RENAME (default front -> camera1, wrist -> camera2).
  - Recording: `tactile/record_with_tactile.py` = lerobot-record + tactile stream. Extra arg --tactile.port. Writes raw tactile frames and a per-frame log (same monotonic clock) to <dataset.root>_tactile/. `tactile/align_tactile.py <root> [--offset_ms]` makes episode_XXXXXX.npz aligned to dataset frames. Tested with a fake serial stream only; not yet on the robot.
  - Camera vs tactile offset: measure with a tap test (press the pad in view of the camera, compare the video frame of first contact with the tactile rise), then pass --offset_ms.
- 2026-11-30 lamination: two FPCs on laminating sheets, Velostat between, Kapton edges. Idle preload appeared (sum 1329, r0 and r7-r11 at fixed columns, max 145). `tactile/recovery_test.py`: after one press about 30% of the signal stays and does not decay in 30 s, and untouched taxels drop (the laminate acts like a stretched membrane). Plan: re-baseline at the start of every episode (gripper open); do not touch the stack again before the demos are done.
- 2026-12-05 H2 done: pad superglued (thin gel CA on the back, center only) to the fixed jaw; readout board superglued on a flat spot of its back side to the gripper body; Velostat overhang trimmed. Idle after mounting: sum about 721, preload only at c1 and c24-26 in r1-r6 (max 136), noise std < 0.5. Heatmap and an arm/wrist/gripper motion check: no false signal (user). The heatmap window cannot be closed with its X button: kill the python process.
- 2026-11-28: actuator replaced, both sensor FPCs plugged in. legtest on the sensor electrodes: rows pass, columns 31/32 (only c31 / leg 32 missing, accepted, crop in software). Velostat heatmap looks right (local response, no streaks, stable baseline) with SETTLE_US 20 / 239.5 cycles. Next: H2.
- 2026-11-23: the connector's locking actuator (lid) was lost. Plan: take one from the new Mouser FH12 parts when they arrive (fits only if same series and pin count). Until then the FPC can be held in with Kapton for bench tests only.

## Next (in order), on the new board
Steps 1-2 of the old list are done (595 chain, rows r0-r11). The user does H1 on 2026-11-22.
1. Column FPC is on a salvaged connector (see above). Get legtest cols to 32/32.
2. Mode 0 + `python tactile/legtest.py COM13 cols`: wire on 4067 pin 9 (I0), touch each column electrode on the sensor FPC. Expect r0 c(k-1), 32/32, no other row.
3. Plug the row FPC: two-FPC direct contact (no film), then with Velostat.
4. Heatmap (`tactile/heatmap.py COM13`): a press lights only near that spot, no streaks on neighbor rows/cols, stable baseline. Then tune or revert SETTLE_US / sampling.
5. H2: mount on the fixed jaw. Move arm and wrist through the workspace and open/close the gripper (not fully): no false signal. Full close: signal is expected.
6. Sync logging script (LeRobot record + tactile, timestamps aligned). Check how LeRobot takes a custom sensor first; this is the most uncertain item.

## Other pending items
- Heng Zhang XHS DM draft: `docs/drafts/2026-11-23_Heng_Zhang_小红书私信.md`. Planned for 11/23, not sent yet (as of 11/25).
- Full session notes for 11/21-22: `docs/process/08_2026-11-22_座子决定_一周计划_Heng私信.md`.

## Current firmware state (Core/Src/tactile_scan.c)
- `TACTILE_DEBUG 0` (binary stream) is flashed.
- `SETTLE_US 20` and ADC sampling 239.5 cycles (set in tactile_init). Test values, not tuned.

## Tools
- `tactile/rawview.py [PORT] [FULL_SCALE]`: live raw view, no baseline or threshold.
- `tactile/rawprobe.py [PORT] [SECONDS]`: max taxel and stats as text.
- `tactile/heatmap.py [PORT]`: official fast_32_16.py with port argument.

## User notes
- Chinese replies, English technical terms. Conclusions first, verify before claiming.
- No trivial confirmations. Do not rush; one debug step at a time. Check docs myself before asking.
