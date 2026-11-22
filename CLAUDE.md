# SURF Tactile Project

Full decision log and per-chat process notes: `docs/` (start with `docs/00_决策总表.md` and `docs/01_现状与下一步.md`).

Personal project for a Purdue SURF application (target lab: Yu She). Owner: Thomas Pan (RHIT ECE '28).

## Goal
Replace the TacVLA-style **binary contact gate** with a **learned Bayes filter** on tactile + proprioceptive signals, and show it helps a tactile manipulation policy on SO-101.
- Event-triggered re-inference of the action chunk is an existing method, NOT the contribution.
- All comparisons are against our own baseline on the same gripper, not TacVLA's numbers.
- Everything must be done before emailing Yu She; no work deferred to the SURF period.

## Milestones
1. Contact detection (offline): TacVLA-style threshold vs improved threshold vs 2-state Bayes filter. Ground truth from a camera.
   - States: contact / no contact. Observations: total tactile pressure + gripper position error.
2. Policy: feed log p_t into the policy as a soft gate.
3. If time: more filter states; CNN vs MLP tactile encoder (expected to matter only on the larger FPC array).

## Task
TacVLA-style in-box picking: pull a single object out of a large cardboard box and place it in a bowl. One fixed task description, no object/color discrimination.

## Hardware
- Arm: SO-101 (LeRobot). Gripper: LeFlexiTac (Moving Jaw + Wrist Roll), designed for the FlexiTac FPC pad. Do NOT assume stock jaw. Pad on ONE jaw only: the FIXED jaw (changed 2026-11-22 from the moving jaw, because the column FPC is soldered directly to the board and must not flex with the gripper). TPU finger dropped.
- Tactile: FlexiTac FPC + official FlexiTac control board (arrived and soldered, Nov 2026). Readout MCU: STM32F103, jumper-wired into the Arduino Nano header (no Nano on hand; F411 dropped, replaced by F103). Board handles analog front end.
- Handmade copper/Velostat pad: skipped.
- Sensor row FPC has 12 pins (board connector FPC1 is 16-pin). Only rows r0-r11 carry electrodes; r12-r15 are unused, crop them in software. Board FPC1 pins 13-15 are open on the new board; this does not matter.

## Readout board (32x16, from FlexiTac guide; files in `reference/readout_board_32x16/`)
- Parts: 4x SN74HC595 (chained, drive 32 columns SC1-32), 1x CD74HC4067 (selects 1 of 16 rows SR1-16 -> A0), R1 pull-down on A0 (schematic says 20k, BOM says 10k; check board). Nothing else active.
- VCC net = Nano header +5V pin. Plan: feed it 3.3V from the F103 so logic levels and ADC range match.
- Nano header signals used: D2 = 595 SER, D3 = 595 SRCLK+RCLK (tied), D4-D7 = mux S0-S3, D8 = mux E# (active low), A0 = analog out. D9 unused on this board. #OE tied GND, #SRCLR tied VCC.
- F103 board: generic minimum board (C6T6 or C8T6, confirm; C6 = 32KB flash), USB-C wired to PA11/PA12 via 22R (native USB, no CH340), 8 MHz HSE, LED PC13, SWD header for ST-Link. Firmware in `firmware/`: USART1 (PA9) -> CH343 (COM13), 2 Mbaud, F103 powered via CH343 3.3V; link verified 2026-11-20. Toolchain: CubeMX (CMake) + VS Code. Bring-up status: see HANDOFF.md.
- Official firmware: `reference/FlexiTac-main/32_16_fast.ino`, 2 Mbaud, frame = 0xAA 0x55 + 512 bytes (8-bit).

## Compute / Policies
- Training + inference on the school GPU cluster (remote inference ~300 ms, spikes ~1 s). Local machine: CPU-only HP laptop.
- Cluster: `ssh slurm.csse.rose-hulman.edu` (needs GlobalProtect VPN off campus). Env `~/miniforge3/envs/lerobot` (lerobot 0.4.4; smolvla extras not installed as of 2026-11-22). Partition `gpu` has L40S. GPUs are not isolated by cgroup: use only the GPU in CUDA_VISIBLE_DEVICES.
- Policy comparison (decided 2026-11-22): three SmolVLA versions that differ in one variable: vision only (baseline), + binary gate, + soft gate (log p_t). ACT dropped.
- Tactile policy: SmolVLA + reimplemented tactile encoder & gating (TacVLA code is unreleased).
- Record tactile during every demo, so one dataset serves the baseline, milestone 1, and milestone 2.
- Metric that matters: task success rate. Smoothness/stutter is secondary.

## Outreach / application
- SURF recommender: Dr. Berry (non-Purdue applicants submit exactly ONE letter; upload link arrives after submitting the application). Georges Adam declined (does microrobotics). Rahman: keep connecting, for MS letter later.
- Priority deadline 2027-01-15.

## Conventions
- Communicate with Thomas in Chinese, English for technical terms. No em dashes.
- Folder layout (create as needed): `firmware/` (F103), `tactile/` (readout, logging, filter), `policy/` (ACT/SmolVLA configs, cluster scripts), `data/` (raw logs, gitignored), `experiments/` (results + notes), `docs/`.
