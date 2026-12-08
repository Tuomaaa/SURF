# M1 front-camera labeling log

## Grasp onset and release review on 2026-12-07

I reviewed 66 episodes using only front-camera video: all ten episodes in each of the six other grasp datasets and solder episodes 4 to 9. Solder episodes 0 to 3 use the eight event rows from Thomas's reviewed CSV. The confirmed dice episode 2 onset is 138 to 140.

The onset interval goes from the last frame before the moving jaw settles into an opposed hold to the first frame where the object is visibly held against the fixed pad. The release interval goes from the last visible hold to the first clear loss of the opposed clamp. Hand placement and one-sided contact fall outside this definition. During grasp trials the hand is assumed to stay off the tactile sensor.

Across the seven grasp datasets, 68 episodes have an onset and a release, including one release with an open endpoint. Two episodes show no qualifying grasp. The median interval width is 4 frames for onset and 4 frames for release. Widths are `t_b_frame - t_a_frame` and the open release is omitted from the median. The tap and negative dataset entries describe the earlier front-camera review.

## Touch manual review on 2026-12-07

The seven touch CSVs use Thomas's exported manual labels for all 35 episodes. The touch sections below record the exported intervals and notes. Touch MCU uses the export with the `(1)` suffix.

## Review first

- `grasp_dice_1206_2150` episode 5. A brief opposed hold precedes ejection. The die turns behind the distal jaw corner, so the release spans 103 to 115.
- `grasp_dice_1206_2150` episode 8. The video ends during jaw opening. The release starts at 240 and has no upper endpoint.
- `grasp_chess_flat_1206_2153` episodes 4 and 5. The piece is ejected before the jaw settles into a hold. Both are valid episodes with no grasp rows.
- `grasp_paper_1206_2132` episodes 4 and 6. The paper compresses gradually. The onset intervals span 335 to 344 and 139 to 151.
- `grasp_solder_1206_2119` episodes 6, 8, and 9. The hand partly obscures seating in episode 6. The reel rotates during slow closure in episodes 8 and 9. The pickup hand shadows episode 8 release.
- The documented stalls in `grasp_chess_flat_1206_2153` episodes 6 and 9, `grasp_chess_up_1206_2144` episode 0, and `grasp_sauce_1206_2128` episode 9 could not be placed on a specific frame from the video.

### Earlier review

- `tap_none_1206_2205` episode 0. The shaded seam makes the first separation at 188 to 198 and recontact at 200 to 205 hard to distinguish during repositioning.

## tap_none_1206_2115

- Episode 0. Onset 111 to 120 (9 frames). Release 123 to 128 (5 frames). Onset 162 to 168 (6 frames). Release 188 to 193 (5 frames). Two visible presses with a gap during thumb repositioning. Shadow obscures the first approach and makes intermediate near-touches ambiguous.
- Episode 1. Onset 77 to 87 (10 frames). Release 118 to 122 (4 frames). Thumb presses then slides toward the base before lifting. The thumb-pad seam is in shadow.
- Episode 2. Onset 59 to 69 (10 frames). Release from 121 with no later endpoint. Thumb presses while the hand slides toward the base. Thumb remains on the pad at the cut.

## tap_none_1206_2205

- Episode 0. Onset 122 to 129 (7 frames). Release 188 to 198 (10 frames). Onset 200 to 205 (5 frames). Release 245 to 249 (4 frames). Onset 262 to 265 (3 frames). Release 271 to 275 (4 frames). Three visible presses. The first separation and recontact have the weakest visibility because the thumb travels along the shaded pad. The thumb stays visibly off after the third release.
- Episode 1. Onset 48 to 56 (8 frames). Release 111 to 115 (4 frames). The hand approaches with motion blur, then the thumb presses near the pad base. The index finger shifts during the hold while the thumb stays beside the pad.
- Episode 2. Onset 39 to 44 (5 frames). Release 105 to 109 (4 frames). One thumb press. The thumb lifts onto the white box while the index remains over the jaw.

## grasp_solder_1206_2119

- Episode 0. Onset 189 to 191 (2 frames). Release 312 to 314 (2 frames). Thomas reviewed both endpoints. Moving jaw seats the reel against the fixed pad. Occluded by reel flange or pickup hand.
- Episode 1. Onset 182 to 184 (2 frames). Release 364 to 366 (2 frames). Thomas reviewed both endpoints. Moving jaw seats the reel against the fixed pad. Occluded by reel flange or pickup hand.
- Episode 2. Onset 167 to 172 (5 frames). Release 310 to 312 (2 frames). Thomas reviewed both endpoints. Moving jaw seats the reel against the fixed pad. Occluded by reel flange or pickup hand.
- Episode 3. Onset 130 to 134 (4 frames). Release 287 to 289 (2 frames). Thomas reviewed both endpoints. Moving jaw seats the reel against the fixed pad. Occluded by reel flange or pickup hand.
- Episode 4. Onset 217 to 220 (3 frames). Release 375 to 379 (4 frames). Moving jaw seats the reel against the fixed pad. Moving jaw opens and the reel is visibly outside the clamp.
- Episode 5. Onset 133 to 135 (2 frames). Release 289 to 293 (4 frames). Moving jaw seats the reel against the fixed pad. Moving jaw opens and the reel is visibly outside the clamp.
- Episode 6. Onset 132 to 136 (4 frames). Release 234 to 237 (3 frames). Occluded by the placement hand during final seating of the reel. Moving jaw opens and the reel is visibly outside the clamp.
- Episode 7. Onset 121 to 124 (3 frames). Release 245 to 249 (4 frames). Moving jaw seats the reel against the fixed pad. Moving jaw opens as the hand approaches the reel.
- Episode 8. Onset 255 to 261 (6 frames). Release 396 to 400 (4 frames). The reel rotates during slow closure before the jaw reaches the hold position. Occluded by the pickup hand's shadow as the jaw opens.
- Episode 9. Onset 178 to 181 (3 frames). Release 288 to 292 (4 frames). The reel rotates during slow closure before the jaw reaches the hold position. Moving jaw opens and the reel is visibly outside the clamp.

## grasp_sauce_1206_2128

- Episode 0. Onset 164 to 169 (5 frames). Release 307 to 314 (7 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 1. Onset 136 to 139 (3 frames). Release 267 to 271 (4 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 2. Onset 160 to 164 (4 frames). Release 274 to 282 (8 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 3. Onset 243 to 247 (4 frames). Release 370 to 377 (7 frames). Jaw reaches held angle after staged approach. Moving jaw opens and the cup is no longer clamped.
- Episode 4. Onset 156 to 161 (5 frames). Release 243 to 248 (5 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 5. Onset 232 to 238 (6 frames). Release 332 to 336 (4 frames). Lid partly occludes the pad tip as the moving jaw settles. Moving jaw opens and the cup is no longer clamped.
- Episode 6. Onset 154 to 158 (4 frames). Release 261 to 265 (4 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 7. Onset 142 to 146 (4 frames). Release 274 to 278 (4 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 8. Onset 254 to 258 (4 frames). Release 345 to 350 (5 frames). Moving jaw holds the cup against the fixed pad after seating. Moving jaw opens and the cup is no longer clamped.
- Episode 9. Onset 190 to 195 (5 frames). Release 341 to 345 (4 frames). Lid occludes part of the interface during final seating, documented stall timing unresolved. Moving jaw opens and the cup is no longer clamped.

## grasp_paper_1206_2132

- Episode 0. Onset 180 to 185 (5 frames). Release 282 to 289 (7 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and paper unfolds out of the clamp.
- Episode 1. Onset 230 to 234 (4 frames). Release 317 to 325 (8 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and the paper springs outward.
- Episode 2. Onset 258 to 263 (5 frames). Release 340 to 348 (8 frames). Moving jaw clamps the second paper placement against the fixed pad. Moving jaw opens and paper unfolds out of the clamp. The first placement falls out while the jaw is open.
- Episode 3. Onset 148 to 153 (5 frames). Release 305 to 313 (8 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and paper unfolds out of the clamp.
- Episode 4. Onset 335 to 344 (9 frames). Release 416 to 423 (7 frames). Slow compression obscures the exact frame the jaw reaches its hold position. Moving jaw opens and paper unfolds out of the clamp.
- Episode 5. Onset 163 to 167 (4 frames). Release 296 to 303 (7 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and paper unfolds out of the clamp.
- Episode 6. Onset 139 to 151 (12 frames). Release 238 to 244 (6 frames). Paper compresses in stages before the jaw reaches its hold position. Moving jaw opens and paper unfolds out of the clamp.
- Episode 7. Onset 122 to 126 (4 frames). Release 188 to 194 (6 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and paper unfolds out of the clamp.
- Episode 8. Onset 139 to 143 (4 frames). Release 232 to 238 (6 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and paper unfolds out of the clamp.
- Episode 9. Onset 201 to 205 (4 frames). Release 260 to 267 (7 frames). Moving jaw holds the compressed paper against the fixed pad. Moving jaw opens and paper unfolds out of the clamp.

## grasp_mcu_1206_2140

- Episode 0. Onset 191 to 194 (3 frames). Release 256 to 259 (3 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 1. Onset 159 to 164 (5 frames). Release 323 to 326 (3 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 2. Onset 150 to 154 (4 frames). Release 217 to 221 (4 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 3. Onset 150 to 154 (4 frames). Release 302 to 307 (5 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 4. Onset 189 to 193 (4 frames). Release 284 to 289 (5 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 5. Onset 174 to 178 (4 frames). Release 278 to 283 (5 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 6. Onset 151 to 155 (4 frames). Release 203 to 207 (4 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 7. Onset 138 to 143 (5 frames). Release 207 to 211 (4 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 8. Onset 152 to 156 (4 frames). Release 293 to 297 (4 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.
- Episode 9. Onset 150 to 154 (4 frames). Release 228 to 233 (5 frames). Moving jaw reaches its held angle with the board seated against the pad. Moving jaw opens and unloads the board.

## grasp_chess_up_1206_2144

- Episode 0. Onset 243 to 247 (4 frames). Release 419 to 423 (4 frames). Jaw finishes the staged closure, documented stall timing unresolved. Moving jaw clears the upright piece.
- Episode 1. Onset 101 to 104 (3 frames). Release 232 to 236 (4 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 2. Onset 136 to 140 (4 frames). Release 265 to 270 (5 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 3. Onset 94 to 97 (3 frames). Release 162 to 166 (4 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 4. Onset 145 to 149 (4 frames). Release 201 to 206 (5 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 5. Onset 227 to 231 (4 frames). Release 293 to 297 (4 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 6. Onset 227 to 231 (4 frames). Release 292 to 299 (7 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 7. Onset 157 to 160 (3 frames). Release 222 to 227 (5 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 8. Onset 125 to 129 (4 frames). Release 235 to 241 (6 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.
- Episode 9. Onset 125 to 129 (4 frames). Release 274 to 278 (4 frames). Moving jaw reaches its held angle and traps the upright piece against the pad. Moving jaw clears the upright piece.

## grasp_dice_1206_2150

- Episode 0. Onset 144 to 147 (3 frames). Release 309 to 312 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.
- Episode 1. Onset 90 to 93 (3 frames). Release 263 to 266 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.
- Episode 2. Onset 138 to 140 (2 frames). Release 272 to 275 (3 frames). Jaw reaches held angle and die stops shifting, Thomas confirmed onset. Die is free as the jaw opens.
- Episode 3. Onset 170 to 173 (3 frames). Release 268 to 271 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.
- Episode 4. Onset 104 to 107 (3 frames). Release 269 to 272 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.
- Episode 5. Onset 88 to 91 (3 frames). Release 103 to 115 (12 frames). Die is briefly held at the distal pad corner before slipping. Occluded at the distal corner while the die turns and escapes the jaw tip.
- Episode 6. Onset 78 to 81 (3 frames). Release 225 to 228 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.
- Episode 7. Onset 179 to 183 (4 frames). Release 306 to 309 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.
- Episode 8. Onset 106 to 110 (4 frames). Release from 240 with no later endpoint. Moving jaw reaches its held angle with the die against the pad. No video for release.
- Episode 9. Onset 133 to 136 (3 frames). Release 255 to 258 (3 frames). Moving jaw reaches its held angle with the die against the pad. Die is free as the jaw opens.

## grasp_chess_flat_1206_2153

- Episode 0. Onset 322 to 327 (5 frames). Release 515 to 523 (8 frames). Moving jaw reaches its held angle with the piece trapped against the pad. Piece rolls clear while the moving jaw opens.
- Episode 1. Onset 156 to 162 (6 frames). Release 345 to 351 (6 frames). Moving jaw reaches its held angle with the piece trapped against the pad. Moving jaw clears the flat piece.
- Episode 2. Onset 82 to 86 (4 frames). Release 216 to 220 (4 frames). Moving jaw reaches its held angle with the piece trapped against the pad. Moving jaw clears the flat piece.
- Episode 3. Onset 106 to 110 (4 frames). Release 203 to 209 (6 frames). Moving jaw reaches its held angle with the piece trapped against the pad. Jaw releases the piece, subsequent pad-side bump has no closing jaw.
- Episode 4. The piece flies out while the jaw is still closing, before an opposed hold forms. No grasp event.
- Episode 5. The piece flies out while the jaw is still closing, before an opposed hold forms. No grasp event.
- Episode 6. Onset 155 to 160 (5 frames). Release 283 to 288 (5 frames). Jaw settles after the piece rotates, documented stall timing unresolved. Moving jaw clears the flat piece.
- Episode 7. Onset 89 to 94 (5 frames). Release 233 to 237 (4 frames). Moving jaw reaches its held angle with the piece trapped against the pad. Piece rolls clear, subsequent pad-side bump has no closing jaw.
- Episode 8. Onset 115 to 121 (6 frames). Release 234 to 239 (5 frames). Moving jaw reaches its held angle with the piece trapped against the pad. Moving jaw clears the flat piece.
- Episode 9. Onset 168 to 173 (5 frames). Release 275 to 280 (5 frames). Jaw settles after the piece rotates, documented stall timing unresolved. Moving jaw clears the flat piece.

## touch_solder_1206_2124

- Episode 0. Onset 274 to 284 (10 frames). Hand seats reel against pad, partly occluded by reel flange. Release 434 to 437 (3 frames). Motion blur and occluded seam.
- Episode 1. Onset 127 to 134 (7 frames). Hand seats reel against pad, partly occluded by reel flange. Release 283 to 287 (4 frames). Motion blur and occluded seam.
- Episode 2. Onset 79 to 85 (6 frames). Hand seats reel against pad, partly occluded by reel flange. Release 279 to 283 (4 frames). Motion blur and occluded seam.
- Episode 3. Onset 111 to 120 (9 frames). Hand seats reel against pad, partly occluded by reel flange. Release 232 to 242 (10 frames). Motion blur and occluded seam.
- Episode 4. Onset 96 to 98 (2 frames). Hand seats reel against pad, partly occluded by reel flange. Release 212 to 216 (4 frames). Motion blur and occluded seam.

## touch_sauce_1206_2126

- Episode 0. Onset 93 to 100 (7 frames). Hand pushes cup toward pad, rear edge partly occluded. Release 395 to 406 (11 frames). Occluded during withdrawal.
- Episode 1. Onset 212 to 214 (2 frames). Hand pushes cup toward pad, rear edge partly occluded. Release 360 to 365 (5 frames). Occluded during withdrawal.
- Episode 2. Onset 47 to 63 (16 frames). Hand pushes cup toward pad, rear edge partly occluded. Release 307 to 314 (7 frames). Occluded during withdrawal.
- Episode 3. Onset 247 to 251 (4 frames). Occluded by lid at distal tip during placement and repositioning. Release 420 to 426 (6 frames). Occluded during withdrawal.
- Episode 4. Onset 94 to 106 (12 frames). Hand pushes cup toward pad, rear edge partly occluded. Release 322 to 324 (2 frames). Occluded; clip ends during withdrawal.

## touch_paper_1206_2135

- Episode 0. Onset 99 to 127 (28 frames). Hand presses paper folds onto the pad, seam partly occluded. Release 411 to 418 (7 frames). Occluded during lift.
- Episode 1. Onset 82 to 96 (14 frames). Hand presses paper folds onto the pad, seam partly occluded. Release 292 to 298 (6 frames). Occluded during lift.
- Episode 2. Onset 95 to 102 (7 frames). Hand presses paper folds onto the pad, seam partly occluded. Release 301 to 307 (6 frames). Occluded during lift.
- Episode 3. Onset 93 to 100 (7 frames). Hand presses paper folds onto the pad, seam partly occluded. Release 244 to 247 (3 frames). Occluded during lift.
- Episode 4. Onset 89 to 95 (6 frames). Hand presses paper folds onto the pad, seam partly occluded. Release 263 to 269 (6 frames). Occluded during lift.

## touch_mcu_1206_2137

- Episode 0. Onset 230 to 233 (3 frames). Hand moves the board rail onto the pad, partly occluded by hand shadow. Release 370 to 372 (2 frames). Occluded during pickup.
- Episode 1. Onset 89 to 92 (3 frames). Hand moves the board rail onto the pad, partly occluded by hand shadow. Release 289 to 296 (7 frames). Motion blur during pickup.
- Episode 2. Onset 92 to 97 (5 frames). Visible gap closes along the board rail. Release 190 to 194 (4 frames). Occluded during pickup.
- Episode 3. Onset 100 to 106 (6 frames). Hand moves the board rail onto the pad, partly occluded by hand shadow. Release 254 to 260 (6 frames). Motion blur during pickup.
- Episode 4. Onset 123 to 131 (8 frames). Hand moves the board rail onto the pad, partly occluded by hand shadow. Release 315 to 318 (3 frames). Occluded during pickup.

## touch_chess_up_1206_2147

- Episode 0. Onset 176 to 204 (28 frames). Occluded by fingers as the upright piece reaches the pad. Release 341 to 344 (3 frames). Occluded during pickup.
- Episode 1. Onset 109 to 113 (4 frames). Occluded by fingers as the upright piece reaches the pad. Release 289 to 293 (4 frames). Piece moves into visible gap.
- Episode 2. Onset 114 to 123 (9 frames). Occluded by fingers as the upright piece reaches the pad. Release 223 to 225 (2 frames). Occluded during pickup.
- Episode 3. Onset 102 to 109 (7 frames). Occluded by fingers as the upright piece reaches the pad. Release 266 to 270 (4 frames). Occluded during pickup.
- Episode 4. Onset 94 to 107 (13 frames). Occluded by fingers as the upright piece reaches the pad. Release 242 to 254 (12 frames). Occluded during pickup.

## touch_dice_1206_2148

- Episode 0. Onset 78 to 87 (9 frames). Pips emerge beside the distal pad, seam occluded by fingers. Release 204 to 208 (4 frames). Occluded during pickup.
- Episode 1. Onset 103 to 109 (6 frames). Hand picks the die up from a visible gap and brings it to distal pad. Release 340 to 343 (3 frames). Occluded during pickup.
- Episode 2. Onset 79 to 91 (12 frames). Occluded during placement until die becomes visible beside distal pad. Release 188 to 190 (2 frames). Occluded briefly by fingers.
- Episode 3. Onset 113 to 140 (27 frames). Release 317 to 330 (13 frames).
- Episode 4. Onset 86 to 93 (7 frames). Occluded during placement until die becomes visible beside pad base. Release 232 to 235 (3 frames). Occluded during pickup.

## touch_chess_flat_1206_2157

- Episode 0. Onset 143 to 157 (14 frames). Occluded by fingers as the flat piece reaches the pad. Release 377 to 380 (3 frames). Occluded during pickup.
- Episode 1. Onset 121 to 132 (11 frames). Fingertips partly occlude first press, documented stall during hold. Release 276 to 280 (4 frames). Occluded during withdrawal.
- Episode 2. Onset 197 to 212 (15 frames). Occluded by fingers as the flat piece reaches the pad. Release 371 to 375 (4 frames). Hand pulls the piece away.
- Episode 3. Onset 127 to 141 (14 frames). Occluded by fingers as the flat piece reaches the pad. Release 144 to 146 (2 frames). Piece pivots away. Onset 218 to 224 (6 frames). Occluded by fingers as the flat piece reaches the pad. Release 347 to 354 (7 frames). Occluded during pickup.
- Episode 4. Onset 67 to 71 (4 frames). Occluded by fingers as the flat piece reaches the pad. Release 191 to 194 (3 frames). Occluded during pickup.

## empty_none_1206_2158

- Episode 0. No contact, width does not apply. Empty box. Jaw shifts slightly with the pad clear.
- Episode 1. No contact, width does not apply. Empty box. Jaw opens and remains away from the pad.
- Episode 2. No contact, width does not apply. Empty box. Jaw closes partway with a broad gap to the pad.
- Episode 3. No contact, width does not apply. Empty box. Jaw repeatedly changes angle with a visible gap to the pad.
- Episode 4. No contact, width does not apply. Empty box. Jaw closes partway and cycles; the pad stays clear.
- Episode 5. No contact, width does not apply. Empty box. Jaw cycles repeatedly. Close-up shows the jaw tip beside the pad with a small gap.
- Episode 6. No contact, width does not apply. Empty box. Jaw closes once and reopens. Close-up shows a narrow seam at full closure.
- Episode 7. No contact, width does not apply. Empty box. Jaw cycles several times and ends at full closure; no pad contact visible.
- Episode 8. No contact, width does not apply. Empty box. Jaw cycles from full closure through open positions; no pad contact visible.
- Episode 9. No contact, width does not apply. Empty box. Jaw closes, briefly backs off, and reopens; no pad contact visible.

## jawblock_none_1206_2202

- Episode 0. No contact, width does not apply. Hand restrains the moving jaw well away from the pad.
- Episode 1. No contact, width does not apply. Hand restrains the moving jaw from below with the pad clear.
- Episode 2. No contact, width does not apply. The hand restrains the moving jaw close to the pad in projection. The trial is negative as confirmed by Thomas.
- Episode 3. No contact, width does not apply. The hand restrains the moving jaw close to the pad in projection. The trial is negative as confirmed by Thomas.
- Episode 4. No contact, width does not apply. The hand restrains the moving jaw close to the pad in projection. The trial is negative as confirmed by Thomas.
- Episode 5. No contact, width does not apply. The hand restrains the moving jaw close to the pad in projection. The trial is negative as confirmed by Thomas.
- Episode 6. No contact, width does not apply. Thumb remains on the moving jaw with visible clearance to the pad.
- Episode 7. No contact, width does not apply. Hand grips the moving jaw below the white box. The pad has a clear gap.
- Episode 8. No contact, width does not apply. The hand restrains the moving jaw close to the pad in projection. The trial is negative as confirmed by Thomas.
- Episode 9. No contact, width does not apply. The setup shifts during the hold. A strip of white box remains between the pad and jaw, and the thumb stays on the outside of the moving jaw.
