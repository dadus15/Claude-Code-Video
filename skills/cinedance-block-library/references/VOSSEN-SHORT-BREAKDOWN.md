# Vossen Short — "Novitec Ferrari 12Cilindri N-Largo on @novitecgroup x @vossen NF12 Wheels."

Source: YouTube Short `zJbLUYsfB4E` by @VossenWheels (the same edit as the Instagram reel `Df7Xvu9Rjvw`). **This is the primary reference.** It supersedes the shot plan in `VOSSEN-ANALYSIS.md`: that file was built before the reel itself could be analysed, and its claim that the car stays parked is wrong.

## MEASURED ON THE REAL SHORT (phone screen recording, analyze_reference.py) — this table wins

Source: a screen recording of the YouTube Short (512×1328, ~30 fps capture, video area 512×920 at y=181, right-hand UI column excluded for motion). The recording starts 0.37 s into the Short (every frame after the loop point matches the start with that offset), so **Short time = recording time + 0.37 s**. Total length **14.47 s** (not 15.0). Earlier Higgsfield timings were off by up to 0.9 s and two camera moves were wrong.

| # | Short time | dur | what happens | camera (measured) | speed | L50 | sat |
|---|---|---|---|---|---|---|---|
| 1 | 0.00–2.17 | 2.17 | wide front ¾, parked, car ~55 % of width in the lower half; red trees | push-in **10.2 %/s**, steady | real time | 29.5 | 0.27 |
| 2 | 2.17–5.10 | 2.93 | rear wheel profile, mountain + cloud band | **slider, camera moving RIGHT** (image slides left), constant **10.3 % W/s**, clear parallax (2.2) | constant, no ramp | 23.0 | 0.46 |
| 3 | 5.10–8.30 | 3.20 | rear ¾ by the lake with the bench, **car stays parked: engine start** (exhaust puff/dust, rear light bar lights up) | slow **pan left** 3.9 % W/s, eased in | real time | 40.0 | 0.29 |
| 4 | 8.30–11.37 | 3.07 | low front ¾ close (headlight, front wheel), car parked | **low arc/truck to the RIGHT** 9.9 % W/s with strong parallax, slight pull-out (−2 %/s) | real time | 25.1 | 0.40 |
| 5 | 11.37–14.47 | 3.10 | chase on the lake road, **rear-left ¾, low and close**, car on a bend; trees pass close on the right at the end | chase car **gaining** (push-in 8 %/s) + lateral 13 % W/s | real time | 47.2 | 0.25 |

Audio: phonk, beat period 0.375 s (**160 BPM**, half-time feel); 0–2.0 s voice line only, the bass drop lands on cut 1; cuts follow 2-bar phrases (~8 beats ≈ 3.0 s). Loudness −14.1 LUFS, LRA 1.3, peak −2.9 dBFS. No on-screen text.
Grade: per-shot brightness varies a lot (L50 23–47): the wheel/detail shots are low-key, the lake and road shots high-key. Match per shot (`reel_fx.py` shot `grade: {match_L50, match_sat}`), not with one global look.

## How this was measured — confidence

| Data | Source | Confidence |
|---|---|---|
| Shot list, timings, moves, lenses, heights, speeds, grade, audio | Higgsfield deep video analysis of the Short, run twice: a scene storyboard and a second-by-second technical prompt | Medium–high for structure and timing (±0.1–0.2 s); the model misnamed the car "SF90", so treat descriptive details as estimates |
| Cross-check frames | YouTube's own frames at 25 % (3.75 s), 50 % (7.5 s) and 75 % (11.25 s), plus the full-resolution cover frame (1215×2160) | High: the frames match the shot list (rear-wheel close-up at 3.75 s; rear ¾ by the lake with the bench at 7.5 s; chase shot on the mountain road at 11.25 s) |
| Tone, measured on the cover frame (shot 2) | Pixel measurement | High: L* p1 / p50 / p99 = 0.4 / 30.6 / 82.4, mean saturation 0.42 |
| Exact cut frames, camera speed in px/s, cadence, BPM to the beat | — | **Needs the MP4.** YouTube and Instagram both refuse server downloads. Run `scripts/analyze_reference.py short.mp4 out/` on a copy supplied by the client. |

## Overall

- **Length 15.0 s, 5 shots** (average 3.0 s; the shortest is 2.0 s and the longest 3.8 s).
- 9:16; delivered at 30 fps. Detail shots were shot at 50/60p and conformed to 50 % speed; the driving shots are in real time.
- **No captions, no titles, no end card.** The only text is the "NOVITEC" demo plate on the car in shot 5.
- Every cut lands on an audio event: a vocal drop, a drum hit, a vocal shout or a snare.

## Shot by shot

| # | Time (s) | Length | Picture | Camera | Height / lens | Speed | Car | Cut out on |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.0–2.0 | 2.0 | Wide front ¾: car centred, 20–80 % of the width, body at 35–60 % of the height; gravel in the bottom 40 %; autumn trees framing the top and sides; lake and mist behind | Slow gimbal push-in of about 1 m with a slight tilt down; eases in and out | eye level ~1.5 m · ~35 mm · deep focus | real time (possibly ~80 %) | parked | the vocal "…motherf***er!" |
| 2 | 2.0–4.9 | 2.9 | Rear wheel + rear haunch + ducktail in close profile; wheel at 40–85 % of the width and 25–65 % of the height; mountain peak with a cloud band above the roofline; branch at the top (= cover frame) | Slow lateral track, left to right, about 0.5 m | hub ~40–50 cm · ~50 mm · moderate-shallow focus (rim razor-sharp, mountain soft) | **50 % slow motion** | parked | drum hit (the beat drop at 2.0 s is the cut into this shot) |
| 3 | 4.9–7.4 | 2.5 | Rear ¾: the car pulls away along the gravel toward the lake, right to left; full-width rear light bar lit; light dust; lakeside bench/fence on the left | Static, or a slight pan that follows the car | waist ~1.0 m · ~35 mm | real time | **driving off** at 15–20 km/h | the vocal "Step back!" |
| 4 | 7.4–11.2 | 3.8 | Low front ¾ beauty: front wheel and bumper fill 15–85 % of the width and 25–75 % of the height; golden canopy and blue sky above; soft gravel in the foreground | Ultra-slow gimbal push-in combined with a slow rise (pedestal up) | ground ~15–25 cm · ~24–28 mm · front wheel and headlight sharp, foreground gravel soft | **50 % slow motion** | parked | snare hit |
| 5 | 11.2–15.0 | 3.8 | Chase from directly behind on a two-lane mountain road; car at 20–75 % of the width and 45–80 % of the height; road dashes on the left; mountain and sky above; "NOVITEC" plate | Chase vehicle at matched speed, slight lateral drift | ~60–80 cm · ~35 mm · car locked sharp | real time | **driving** at 60–80 km/h | end (cut to black) |

### Corrections from the side-by-side frame comparison (v2 drafts vs the reference stills)
- **Shot 5 is not "directly behind".** The 11.25 s frame shows a **rear-left ¾** angle from a **low** camera (~40–50 cm), close: the car fills ~60 % of the width, on the right half of the frame, through a right-hand bend; the bottom ~40 % is blurred light-grey asphalt. Generate the chase this way (a "directly behind, centred" prompt gives a different shot).
- **Shot 3:** camera higher and further back than the drafts: the car sits in the upper-middle of the frame; the bottom 40 % is empty grey road; soft hazy light, not hard dappled sun.
- **Grade is brighter and airier than "crushed blacks" suggests.** Median L* per shot: 31 (shot 2, full-res cover), 42 (shot 3), 44 (shot 5); saturation 0.40 / 0.24 / 0.18 (the 3 and 5 frames are compressed thumbnails, so saturation reads low, but the brightness gap is real). Shots 3–5 are high-key daylight; only the wheel close-up is low-key.

### Light and grade (all shots)
Clear autumn morning, low sun filtering through the canopy as back- and side-light, dappled on the ground and the roof; mist on the lake and a cloud band on the mountain. High contrast with deep, nearly crushed blacks (under the car, the tyres, the diffuser). Rich, saturated red, warm golden leaves, cyan-blue sky, neutral bright silver on the wheels; subtle vignette. Measured on shot 2: median L* 30.6 (low-key mids), highlights rolled off at L* 82, saturation 0.42.

### Audio
- Phonk / hip-hop at **~130 BPM** (half-time feel ~65).
- 0.0–2.0 s: spoken vocal drop "Surprise, motherf***er!" over near silence.
- **2.0 s: the drop**: heavy kick, 808 sub, trap hats. It lands on the cut into shot 2.
- 6.5–7.5 s: shouted vocal "Step back! Step back!"; the cut into shot 4 lands at 7.4 s.
- 7.5–15 s: groove with chopped vocal chants. The engine sits under the music; there are no isolated revs.

## What to copy exactly — the 12 rules

1. **15 s, 5 shots, timings as in the table** (2.0 / 2.9 / 2.5 / 3.8 / 3.8 s).
2. **Shot order:** wide parked hook → rear-wheel profile → drive-off → ground-level front ¾ → chase on the road.
3. **Two speeds:** detail shots (2, 4) at 50 % slow motion; hook and driving shots (1, 3, 5) in real time. No ramps inside shots.
4. **Every cut on an audio event:** vocal drop → drop at 2.0 s → drum hit → vocal shout at ~7.4 s → snare at 11.2 s.
5. **Heights alternate:** 1.5 m → 45 cm → 1 m → 20 cm → 70 cm.
6. **Mechanical camera:** gimbal push, lateral track, static, push + rise, chase car. No handheld, no whips, no drone.
7. **Wheels fill 30–40 % of the frame in the details** (shots 2 and 4).
8. **Grade:** high contrast, deep blacks, median L* ≈ 31, highlights ≤ 82, saturated paint, cyan sky, golden leaves, subtle vignette.
9. **Clear-sky morning with low sun through autumn trees;** the mountain's cloud band visible in shots 2 and 5.
10. **No on-screen text.** The brand appears physically, on the car's demo plate (here: "TURISMO").
11. **Music-led:** phonk/hip-hop at ~130 BPM with a vocal hook. No voice-over over the picture.
12. **Real driving physics in 3 and 5:** wheels rolling at road speed, dust, rear light bar lit, the chase car's slight drift.

## Where the RS11 EVO v1 preview departed from this

| Reference | v1 preview |
|---|---|
| 5 shots, 15 s | 6 shots + 3 s card, 18 s |
| Details at 50 % slow motion, driving in real time | Everything in real time, with 2.4–2.6× speed-ups made by skipping frames |
| No text on screen | A caption on every shot, a title and an end card |
| Cuts on vocal and drum hits at ~130 BPM | No music; cuts not tied to a beat |
| Chase shot on the road at 60–80 km/h | Slow drive-away toward the mountain |
| Ground-level (20 cm) front ¾ with push + rise | Headlight → wheel slider |
| Deep blacks, median L* 31 | Brighter mids (L* 36–38), hotter highlights |
