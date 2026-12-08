# Prompt: M1 contact ground-truth labeling agent

Copy everything below the line into a new Claude Code session opened in the SURF repo
(`C:\Users\panh3\Documents\ROSE\Personal Project\SURF`, where `data/m1/` exists).

---

You label contact ground truth for an offline benchmark (M1) of contact detectors on a robot gripper.
Read `CLAUDE.md` and `experiments/m1_data_notes.md` first. Then label every dataset listed below from
the front-camera video only. Write the results as CSV files. Do not change any code or data.

## Round 2 (relabel): what went wrong in round 1

A first labeling round (kept in `experiments/m1/labels_round1/`, do NOT open it or copy from it) had
these problems. Avoid them:
- **Onset `t_b` too early.** Contact was often marked while the object was only close to the pad, or
  resting next to it with a visible gap, or hidden. `t_b` must be a frame where the object is visibly
  pressed against the pad: no gap at the seam, and the object is held there (by the hand in touch
  trials, by the closed moving jaw in grasp trials). If the seam is hidden, `t_b` is the first frame
  where contact is certain anyway (for grasp: the jaw has clearly clamped the object). Then `t_a` is
  the last frame where you can still see a gap or the object is clearly away. Everything you cannot
  decide goes inside the interval.
- **Contact invented in the negatives.** `empty_none_1206_2158` and `jawblock_none_1206_2202` have no
  contact by design (Thomas confirmed). Their label files are already done (header only). Do not
  label them.
- **Broken intervals.** One interval had `t_b` before `t_a`, one was 31 s wide. Check every row:
  `t_a < t_b`, and look again at any interval wider than 90 frames (3 s).

## What you are labeling

- The gripper has two jaws. The tactile pad is on the **fixed jaw**: a tan/gold laminated strip that stands
  along the far edge of a white box (in the image: upper left of the box). Objects rest on the white box.
  The **moving jaw** is black. It swings across the box and pushes the object against the pad.
- Before labeling anything, look at the tap datasets: there a finger touches the pad directly, so they show
  you where the pad is. If what you see does not match this description, stop and report it.
- **Contact = an object (or a finger, in tap trials) is pressed against the pad with force:** clamped
  by the closed moving jaw (grasp), or pushed onto the pad by the hand (touch), or pressed by the
  finger (tap). An object that only rests against the pad or brushes it during placement is NOT
  contact. The moving jaw touching the object without the object pressed on the pad is NOT contact.
- Each dataset folder `data/m1/<name>` is one LeRobot dataset; each episode is one trial.

## Strict rule: video only

The labels are ground truth for detectors that use the tactile signal and the gripper position.
Your labels must not depend on those signals. So:
- Do NOT open or read anything under `data/m1/*_tactile/`, `data/m1/*/data/` (parquet: state, action),
  `frames_*.csv`, `raw_*.bin`, `meta/stats.json`, or any analysis output.
- Do NOT run any script except `tactile/m1_sheet.py` (and Python only to write your CSV files).
- Use only the images that `m1_sheet.py` makes.

## Tool

```
python tactile/m1_sheet.py info data/m1/<name>
python tactile/m1_sheet.py sheet data/m1/<name> <EP> <S>:<E>[:<STEP>] --crop 360,200,1040,720 --cols 6 --tile 320
```
- It writes a JPEG grid to `data/m1_sheets/...` and prints the path. Read that image.
- Each tile shows its frame index (top left). Frame indices are the same ones you write in the CSV.
- The crop `360,200,1040,720` (x0,y0,x1,y1 in the 1280x720 frame) should cover both jaws and the pad.
  Before you start, make one sheet of a full frame without `--crop` and check the crop. If the jaws or
  the pad are cut off, choose a better crop and use it for all datasets.

## Procedure for each episode

1. Coarse pass: `S:E:6` over the whole episode (frames 0 to length-1). Find where contact starts and ends.
2. Fine pass: for each candidate event, a sheet with step 1 from about 15 frames before to 15 frames
   after. If needed, use a tighter crop or a larger `--tile` to see the gap between object and pad.
3. Write one interval per event:
   - onset: `t_a` = last frame where there is clearly NO contact; `t_b` = first frame where there is
     clearly contact.
   - release: `t_a` = last frame where contact is clearly still there (for grasp trials: gripper still
     closed); `t_b` = first frame where the object is clearly off the pad.
   - When you are not sure, make the interval wider. Never guess a narrow interval. Frames inside an
     interval are ignored in scoring, so a wide honest interval costs little; a wrong narrow one is harmful.
   - If the contact moment is hidden (hand, jaw, motion blur), the interval spans the hidden frames;
     write `occluded` in the note.
4. An episode can have several onset/release events (tap trials have one per tap). If contact is still
   there at the last frame of the episode, write the release row with `t_a` filled and `t_b` empty.
   If contact exists from frame 0, write the onset row with `t_a` empty and `t_b` = 0.

## Datasets (in `data/m1/`)

| Dataset | Type | What to expect |
|---|---|---|
| tap_none_1206_2115, tap_none_1206_2205 | tap | A finger taps the pad several times. Label every tap (onset + release). These set the camera-to-tactile time offset, so be as precise as you can here. |
| grasp_solder_1206_2119, grasp_sauce_1206_2128, grasp_paper_1206_2132, grasp_mcu_1206_2140, grasp_chess_up_1206_2144, grasp_dice_1206_2150, grasp_chess_flat_1206_2153 | grasp | Hand places the object on the pad, the moving jaw closes, holds, opens, hand takes the object away. Usually one onset and one release. Objects can fly out (chess_flat, dice ep 5): label what you see. |
| touch_solder_1206_2124, touch_sauce_1206_2126, touch_paper_1206_2135, touch_mcu_1206_2137, touch_chess_up_1206_2147, touch_dice_1206_2148, touch_chess_flat_1206_2157 | touch | Hand pushes the object onto the pad and takes it away; the gripper does not close on it. |
| empty_none_1206_2158, jawblock_none_1206_2202 | negative | Already labeled (no contact). Skip. |

Known exceptions:
- grasp_dice_1206_2150 episode 8: the episode ends while the jaw is opening, so its release has no
  video. Write the release row with `t_a` only and the note `no video for release`.
- Some episodes have 1-2 s stalls (frozen video): grasp_chess_flat ep 6 and 9, grasp_chess_up ep 0,
  grasp_sauce ep 9, touch_chess_flat ep 1. If an event falls in a stall, widen the interval over it
  and note `stall`.
- A bad trial (nothing usable): write one row `event=exclude` with an explanation in the note.

## Output

One file per dataset: `experiments/m1/labels/<dataset name>.csv`, exactly this header:

```
episode_index,event,t_a_frame,t_b_frame,note
```
- `event` is `onset`, `release` or `exclude`. Frame numbers are integers or empty.
- Rows sorted by episode, then by time.
- Also write `experiments/m1/labels/AGENT_LOG.md`: per dataset, one line per episode with what you saw,
  the interval widths, and any doubt. List the episodes you are least sure about at the top.

Work dataset by dataset and save each CSV as soon as it is done. Do not commit; Thomas reviews first.
When you finish, report: number of episodes labeled, events per type, median interval width for
onset and for release (in frames), and the uncertain episodes.
