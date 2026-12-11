# Vossen × Novitec 12Cilindri N-Largo — background analysis (same shoot)

> **Superseded for the shot plan by `VOSSEN-SHORT-BREAKDOWN.md`** (analysis of the reel itself). This file stays for the measured look and the camera vocabulary of the shoot. Sections 4–5 below were written before the reel could be analysed: the reel *does* contain driving (a drive-off at 4.9 s and a chase shot from 11.2 s) and 50 % slow-motion details. Use the Short breakdown for structure and timing.

Reference: Instagram reel by @vossen, post `Df7Xvu9Rjvw` — Novitec Ferrari 12Cilindri N-Largo (Rosso red) on Vossen/Novitec NF12 forged wheels (21" front / 22" rear, centre-lock, brushed silver), parked at an alpine lake in autumn.

## What this analysis is built from (read first)

| Source | What it gave | Limit |
|---|---|---|
| Two frames of the reel itself (cover frames, 640×1136 and 720×1280) | Framing, lens, camera height, depth of field, grade, measured tonal values | Stills only: no timing and no motion |
| Higgsfield deep video analysis of the Novitec launch film "Novitec Ferrari 12Cilindri N-Largo / Redefining Perfection" (YouTube `gDCB86m1Ud0`), lakeside section 3:22–7:56 | Shot-by-shot camera moves, lenses, heights, light and grade of the **same shoot** (same car, same lake, same trees, same morning) | The launch film is dialogue-paced (5.7–24 s shots); the reel is a short cut-down of this material, so shot *lengths* differ; the move vocabulary and look are the same |
| The reel file itself | — | Instagram blocks anonymous downloads. **For a true frame-by-frame pass (cut list, BPM, ramp curves), the reel must be supplied as an MP4.** Then: `analyze_motion.py` (youtube-edit skill) for cuts and motion, `ffprobe` for cadence. |

## 1. Look (measured on the reel frames)

| Measure | Wide frame | Rear-wheel frame | Our 6 keyframes (v1 job) | Target for AI shots |
|---|---|---|---|---|
| Luminance L* p1 / p50 / p99 | 0.4 / 31.4 / 73.3 | 0.4 / 31.0 / 82.4 | 0–2.7 / 29–38 / 83–89 | p1 ≈ 0.5, **p50 ≈ 30–32, p99 ≤ 82** |
| Mean saturation (HSV) | 0.25 | 0.42 | 0.27–0.41 | 0.25 (overcast wide) – 0.42 (sunny detail) |
| a* / b* mean | +2.4 / +2.6 | +5.5 / +1.9 | — | neutral-warm |

Reading:
- **Low-key mid-tones** (median L* ≈ 31): the image sits darker than a typical AI render; the red car and the leaves glow out of it.
- **Soft highlight roll-off**: nothing clips; p99 stays at 73–82. AI keyframes run 5–7 L* hotter in the highlights and ~6 L* brighter in the mids → in the edit pull mids down ~10 % and compress highlights (EDIT-FINISH contrast ≤ 1.04, or a curve).
- **True blacks** under the car and in the tyres, but no crushed shadows on the bodywork.
- Two weather states in one reel: a muted overcast/teal-sky wide (sat 0.25, cloud on the far shore) and clear-sky sunny details (sat 0.42, blue sky, low cloud band on the mountain). Keep that pairing — it is part of the reference.
- Palette: rust/amber/gold leaves, slate-blue lake, grey gravel and asphalt, one saturated subject (the car). No teal-orange push, no HDR, no glow.

## 2. Framing and optics (reel frames)

**Wide hook (frame 1).** Car ≈ 62 % of frame width, its body centre at ≈ 52 % of frame height. The bottom 45 % of the frame is wet-looking asphalt and gravel with scattered leaves: a low camera (≈ 1 m) on a ~24–28 mm lens, deep focus. Two trees frame the car left and right; their canopies fill the top 40 %. The lake and the far shore sit behind the car on a level horizon at ≈ 44 % height. Native vertical capture.

**Rear wheel hero (frame 2).** Camera at hub height (≈ 45 cm), ~35–50 mm, deep-ish focus (the mountain stays legible). The car fills the left ~70 %; the rear wheel sits at x ≈ 53 %, y ≈ 62 % of frame. A branch with leaves frames the top edge; a mountain peak with a low cloud band sits in the gap above the rear deck. Gravel with leaves fills the bottom quarter.

## 3. Camera language (same shoot, Novitec launch film, 3:22–7:56)

14 lakeside shots were logged. The vocabulary is very disciplined:

| Move | Share | Notes |
|---|---|---|
| Static tripod lock-off | ~40 % | wide profile, rear ¾, side profile; "subtle locked-off frame with minor stabiliser breathing" |
| Slow linear motorised push-in | ~35 % | dead-on front (0.8 m height, ~35 mm), along the rear deck, toward the rear louvres; very slow, linear, gentle ease-out |
| Slow lateral slider / small arc | ~15 % | exhaust detail (0.2 m, ~85 mm), front wheel (0.4 m, ~28–35 mm, truck right while panning left = parallax arc) |
| Slow tilt / pedestal | ~10 % | bumper → bonnet window |
| Whip pans, snap zooms, handheld shake | **0** | — |
| Speed ramps / slow motion on parked shots | **0** | all real time, 180° shutter |

Wheels: never orbited 360°. Shown (a) in full side profile for stance and stagger, (b) low ¾ at hub height with a slow tracking arc.

Light: early-morning low sun, side/back light through the trees from camera left/rear, soft fill from the open lake sky; mist on the lake; low fog bank at the foot of the mountain; ripples and shimmer on the water; tree reflections gliding over the paint as the camera moves.

Transitions: hard cuts throughout.

## 4. What this means for our reel (Turismo RS11 EVO × Ferrari 12Cilindri, blue)

1. ~~The car is parked.~~ **Corrected:** the reel mixes parked details (50 % slow motion) with two driving shots in real time. See `VOSSEN-SHORT-BREAKDOWN.md`.
2. **Every move is slow, linear and mechanical** (CAM-MOTOR-PUSH, CAM-SLIDER, CAM-ARC at hub height). No AI "floating" camera.
3. **Real time, 180° shutter.** Our v1 preview sped clips up 2.4–2.6× by skipping frames — this is the main reason it read as fake.
4. **Generate 8 s, use the middle 2–3 s.**
5. **Grade down**: mids −10 %, highlight roll-off, one shared light text for every shot (GRADE-LOCK).
6. **Effects only at seams** (see `EDIT-FX.md`): mostly hard cuts on beat; one whip, one zoom-through into the macro, one leak, a hit on the drop, a track-in title, film finish, white card.

## 5. (Outdated) first shot plan: replaced by the 5-shot plan in VOSSEN-SHORT-BREAKDOWN.md / EXAMPLE-RS11EVO.md

| # | Reference equivalent | Our shot | Move | In edit |
|---|---|---|---|---|
| 1 | Wide between two trees, low camera | Blue 12Cilindri between autumn trees, lake behind | CAM-MOTOR-PUSH, 40 cm, 1 m height, 24 mm | 0.0–2.4 s, hook + caption |
| 2 | Low ¾ front wheel, parallax arc | Front RS11 EVO at hub height | CAM-ARC 20° | 2.4–4.4 s |
| 3 | Dead-on front push | Nose, headlights, front splitter | CAM-MOTOR-PUSH, 0.8 m, 35 mm | 4.4–6.0 s |
| 4 | Detail tilt / slide | RS11 EVO macro: spokes, brushed grain, yellow caliper | CAM-SLIDER 40 cm, macro | 6.0–8.8 s, zoom-through in, title "RS11 EVO" |
| 5 | Rear wheel hero (reel frame 2) | Rear wheel under the branch, mountain + cloud | CAM-MOTOR-PUSH 30 cm at hub height | 8.8–11.0 s, hit on the drop |
| 6 | Side profile lock-off | Full profile, stance | static + LIVING-BACKGROUND | 11.0–12.8 s |
| 7 | Rear ¾ push along the deck | Rear ¾, deck, quad exhaust | CAM-MOTOR-PUSH, 1.4 m | 12.8–14.8 s, leak out |
| 8 | (our addition) | Slow roll-away toward the mountain | CAM-TRACKING-CAR or static, SPEED-HFR ½ | 14.8–16.0 s, ramp 1→2× |
| 9 | — | White Turismo card, CTA | — | 16.0–18.5 s |
