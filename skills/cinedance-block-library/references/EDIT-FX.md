# EDIT-FX — post-production effects for commercial reels (`scripts/reel_fx.py`)

One JSON EDL in → one 1080×1920 H.264 picture master out (+ `<out>.timeline.json` with every segment's start, length and transition for the sound mix). Picture only: mux the mixed audio afterwards with ffmpeg.

```bash
python3 scripts/reel_fx.py edit/edl.json renders/name_PICTURE-LOCK.mp4
```

## EDL structure

```json
{
  "fps": 24, "crf": 18,
  "finish": {"grain": 0.035, "halation": 0.3, "vignette": 0.25, "ca": 0.8,
             "contrast": 1.03, "saturation": 0.95,
             "letterbox": {"ratio": 0.8, "in": [0.0, 0.6], "out": [1.6, 2.2]}},
  "shots": [
    {"name": "hook", "src": "src/s1.mp4", "src_in": 2.0, "dur": 2.4,
     "push": {"from": 1.0, "to": 1.05, "anchor": [0.5, 0.55], "ease": "inout_sine"},
     "speed": [[0, 1.0], [1, 1.0]], "shutter": 180,
     "shake": {"amp": 12, "hz": 13, "decay": 0.14},
     "caption": "Ferrari 12Cilindri. Not on factory wheels.",
     "title": {"text": "RS11 EVO", "sub": "TURISMO FORGED", "y": 250, "size": 96,
               "style": "track_in", "at": 0.2, "accent": "#0AF0F0"},
     "trans_out": {"type": "whip", "dir": "left", "frames": 8, "blur": 260}}
  ],
  "card": {"dur": 2.5, "brand": "TURISMO WHEELS", "logo": "assets/logo.png",
           "navy": "#0A1B2B", "red": "#C7222A", "contact": "contact.local.json"}
}
```

Paths are relative to the EDL's folder. Keep phone/email in a git-ignored `*.local.json` referenced by `card.contact`.

## Effects catalogue

### EDIT-RAMP — shutter-accurate speed ramp
`speed`: list of `[u, speed]` keys, `u` = 0…1 across the shot's output time; speed = source frames per output frame (1 = native).
- Speed-ups (>1) average the source frames a virtual 180° shutter would see (`shutter`, degrees): real motion blur instead of the strobing "fast-forward" look.
- Slow-downs (<1) cross-blend neighbour frames — soft, no optical-flow warping of spokes. Prefer generating the shot slow (SPEED-HFR) and ramping **up**.
- Standard curve for an HFR (½-speed) shot that snaps to real time on a beat: `[[0,1.0],[0.55,1.0],[0.75,2.0],[1,2.0]]`.
- Don't ramp parked-car beauty shots (the reference never does).

### EDIT-WHIP — whip-pan transition
`trans_out: {"type":"whip","dir":"left|right|up|down","frames":8,"blur":260}`. Both shots are laid edge to edge and swept with a quintic ease; directional blur peaks mid-way. 6–10 frames at 24 fps. Match `dir` to the camera move of the outgoing and incoming shots. Sound: soft air whoosh, peaking on the middle frame; never under text.

### EDIT-ZOOM — zoom-blur through
`trans_out: {"type":"zoom","frames":8}`. Outgoing shot accelerates into a 1.5× radial-blur zoom, the incoming shot decelerates out of 1.35×. Use into the macro / product reveal.

### EDIT-LEAK — warm light-leak dissolve
`trans_out: {"type":"leak","frames":12,"strength":0.38}`. Cross-dissolve with a warm screen-blended light sweep left→right. Once per reel, into the calm "breath" shot. Keep strength ≤ 0.45 (higher reads as a flash).

### EDIT-SLIDE — push-slide
`trans_out: {"type":"slide","dir":"left","frames":12}`. For entering the white end card.

### EDIT-HIT — impact shake
`shake: {"amp":12,"hz":13,"decay":0.14}` on the shot that lands on the music drop: decaying shake with a 2.5 % punch-in. One or two per reel.

### EDIT-PUSH — product-anchored push
`push: {"from":1.0,"to":1.05,"anchor":[x,y]}` — sub-pixel digital push around the product. Adds life to a static lock-off; ≤ 6 % on 1080p sources, ≤ 3 % on upscaled ones.

### EDIT-TITLE
- `style: "track_in"` — letters arrive with wide tracking and blur and settle tight and sharp (expo ease, ~1.1 s). Current product-title standard.
- `style: "mask"` — rises out of a mask (cubic ease-out, 0.72 s).
Both get a short accent hairline and an optional tracked subtitle. Keep titles above y≈1450 and clear of the right 120 px (TikTok/Reels UI).

### EDIT-CAPTION
`caption`: one line, DM Sans 700/50, y≈1330, fade in 0.4 s, out 0.35 s before the cut.

### EDIT-FINISH — the film layer (global)
| key | default | what it does |
|---|---|---|
| `grain` | 0.03–0.04 | per-frame organic grain, strongest in mid-tones |
| `halation` | 0.25–0.35 | red-orange glow bleeding from highlights (film halation) |
| `vignette` | 0.2–0.3 | soft radial falloff |
| `ca` | 0.6–1.0 | lateral chromatic aberration toward the edges (‰ scale) |
| `contrast` | 1.0–1.05 | linear contrast around mid-grey |
| `saturation` | 0.92–1.0 | tame AI over-saturation |
| `letterbox` | — | animated bars to `ratio` (e.g. 0.8 = 4:5 window) between `in` and `out` times |
The card is left clean unless `"finish_card": true`.

### EDIT-CARD
White card: logo (PNG with alpha, `logo`, width `logo_w`) or the brand name typeset, "UNLOCK YOUR STYLE" (STYLE in red), red rule, "CUSTOM FORGED WHEELS", phone, email; elements rise from masks; one slow light sweep at 1.2–2.2 s.

## Rhythm template (15–20 s product reel)

| Beat | Shot | Treatment |
|---|---|---|
| 0–2.4 s | hook: wide, product legible | caption, slow push; hard cut |
| 2.4–6 s | 2 details paired by direction | hard cuts on beat; one whip |
| 6–8.8 s | hero detail | zoom-through in, title track-in |
| 8.8–11 s | drop | EDIT-HIT |
| 11–14.8 s | stance / profile / rear | hard cuts; leak out of the last |
| 14.8–16 s | motion (HFR roll-away) | EDIT-RAMP 1→2× |
| 16–18.5 s | card | slide in |

## QC after every render
- `ffprobe -count_frames`: frames = duration × fps; 1080×1920; yuv420p.
- `blackdetect`: no black frames; no single-frame flashes (leak strength ≤ 0.45).
- Cadence: no repeated frames on moving shots (a frame identical to its neighbour on a moving shot = speed < 1 on real-time footage → regenerate as HFR).
- Stills at every transition midpoint and at every title — look at them at full size.
- Product check: spoke count and centre cap on every wheel shot, frame 1 and last frame.


## EDIT-SMOOTH — `scripts/smooth_motion.py` (run before reel_fx)

AI video has a hidden defect: at each temporal-chunk boundary (every 24 frames for Seedance
at 24 fps) the virtual camera jumps by a fraction of a percent in scale and a pixel or two
in position. It is invisible on a contact sheet but the eye reads it as "not a real camera".
Measured on the RS11 EVO drafts: motion deviation on frames 24/48/72/96/120 was 3–8× that of
the other frames.

```bash
# trim to the used window with 0.5 s of handle, then:
python3 scripts/smooth_motion.py trimmed.mp4 smooth.mp4 --sigma 3 --margin 1.04 --phase 36 --report
```

- `--sigma` (frames): 2.5–3.5 for pushes/slides, up to 5 for chase shots. Too high and it
  flattens intended ease-ins (the report warns when the correction exceeds the overscan).
- `--margin`: fixed overscan (1.03 = 3 %). Use 1.05–1.06 for moving-camera shots.
- `--phase`: number of frames cut off the start of the original clip, so the report measures
  the real chunk boundaries.
- Target: hitch ratio ≈ 1.0 (or below) for both scale and translation.

## EDIT-FLOW and EDIT-WHEEL — measured lessons (RS11 EVO, Dec 2026)

- `scripts/smoothness.py` splits optical flow into near (bottom third) and far (top third) layers and reports speed, jitter and relative jitter. Reference slider shot: 0.03 / 0.03.
- Raw Seedance clips: 0.04. Our v3 edit with a reel_fx 2× speed curve: 0.10 near / 0.18 far — the judder was ours, not the generator's.
- Fix: `path_lock.py --speed 2.0 --fps 30 --no-correct` (constant retime, DIS flow in-betweens) → 0.04 / 0.03.
- Do not "correct" the camera path with a global warp on parallax shots: RANSAC flips between layers and injects jitter (0.22).
- What post cannot fix: true parallax. Reference near/far 2.40, generated 0.77 — that has to come from the generation (lower camera, closer foreground, lateral slider move in the prompt).
- `wheel_replace.py`: rim ellipse fitted per frame (radial edge search + robust fitEllipse), smoothed, affine-mapped from the render ellipse; L* gain/offset and half the a/b shift matched; synthetic grain at 0.55× the shot's noise. Never copy the original's high frequencies into the composite (ghost spokes). Spinning wheels need a different method.

### v4 round (same project) — what else held
- **Pick the take by layer speed, not by the global motion number.** `match_motion.py` mixes layers; on parallax shots the near/far speeds from `smoothness.py` are the truth. A take whose near/far matches the reference at 1× needs no retime.
- **Wrong camera direction, right everything else → play it backwards** (`ffmpeg -vf reverse`) when nothing in the frame has an arrow of time (parked car, static leaves). Keeps the car un-mirrored, unlike a flip. Zoom sign flips with it.
- **Too fast → slow it with flow in-betweens** (`path_lock.py --speed 0.55`), matching the *far* layer to the reference; a parked car tolerates it.
- **Tripod pans can be topped up digitally** (pan = 2D shift). Do it with a sub-pixel warp (cv2.warpAffine), never with an ffmpeg `crop` x-expression: crop snaps to whole pixels and stutters (jitter 0.66 vs 0.02).
- **wheel_replace:** choose the ellipse-to-ellipse map with the least rotation, or the wheel turns 90° (caliper moves); prefilter the render (σ = 0.5/scale) before shrinking it, or the drilled disc aliases into a speckled mesh; cap the grain level (small wheels).
- Text prompts still do not pin direction reliably: 3 of 8 v4 takes moved the wrong way; budget 2 takes per shot.
