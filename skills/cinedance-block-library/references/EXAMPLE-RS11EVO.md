# Worked example — Turismo Forged RS11 EVO × Ferrari 12Cilindri (Vossen-style reel)

Brief: a 9:16 reel as close as possible to the Vossen/Novitec lakeside reel (see `VOSSEN-ANALYSIS.md`), with the client's dark-blue Ferrari 12Cilindri on Turismo Forged RS11 EVO Brushed Silver wheels and yellow calipers.

## Assets (Higgsfield media IDs from the job)

| Ref | What | Take ONLY | Never take |
|---|---|---|---|
| start image | per-shot keyframe (GPT Image composite, 752×1344) | the whole frame as frame 1 | — |
| @wheel_front | crop of the front wheel from the client side render | spoke design, finish, cap, caliper | lighting, background |
| @wheel_rear | crop of the rear wheel | same | same |
| @car_side | client side render | car identity: body, colour, glazing | studio light, grey floor, reflections |

Keyframes: K1 wide between trees · K2 rear-wheel hero · K3 macro · K4 profile · K5 rear ¾ under branches · K6 headlight + front wheel. (K7 dead-on front still to be made.)

## Brief in block form

```
TRICK: a parked car beauty film where only the camera and the world move — slow mechanical moves, real time
FORMAT: per shot 6–8 s, one continuous shot, 9:16, no music; edit takes 2–3 s from the middle
ASSETS: start image = keyframe; @wheel_front/@wheel_rear = design only; @car_side = identity only
MAIN: the wheels are identical to the crops in every frame; the car never moves (except shot 8)
FAIL: a logo appears on the centre cap; spokes change; the camera floats like AI; the clip looks sped up
COUNT: exactly one car, four wheels, five double-arm spokes per wheel, zero people
BLOCKS: CAR-LOCK WHEEL-LOCK CAR-PHYSICS PAINT-REFLECT CAM-MOTOR-PUSH|CAM-SLIDER|CAM-ARC OPT-* AUTUMN-LAKE
        LIVING-BACKGROUND LIGHT-BREATH GRADE-LOCK REALISM-DOC SHUTTER-180 AUDIO-CAR NO-FREEZING COUNT
        CONTAMINATION STOP-INVERSION STOP-BASE LOCKS
```

## Shared texts (paste into every shot)

**CAR-LOCK + WHEEL-LOCK**
> THE CAR is a dark metallic blue Ferrari 12Cilindri, exactly as in @car_side and the start image: the same body lines, proportions, deep blue paint with fine metallic flake, black glazing, ride height and lights. Nothing is added or removed: no extra badges, no stickers, no number plates, no text. THE WHEELS ARE THE PRODUCT AND ARE IDENTICAL TO @wheel_front AND @wheel_rear IN EVERY FRAME: five spokes, each splitting into two thin arms that meet the rim as a narrow V, forming a sharp five-point star; brushed silver-titanium finish with fine directional grain; a small silver centre cap with a small dark "GT" logo — never a horse, never a shield, never a crest, never any car-maker emblem; bright yellow brake calipers behind the spokes; low-profile black tyres with soft unreadable sidewall lettering. COUNT: exactly five double-arm spokes on every wheel. IF ANY WHEEL SHOWS A DIFFERENT SPOKE COUNT, A DIFFERENT SPOKE SHAPE OR ANY LOGO OTHER THAN THE SMALL GT ON THE CAP — THE SHOT IS WRONG.

**WORLD + LIGHT + GRADE (identical in every shot)**
> An alpine lake in late autumn, early morning. Calm water with fine ripples and a soft shimmer; a low band of white cloud hangs on the far mountain, its upper edge slowly shifting. Beech and maple trees in rust, amber and gold; leaves lie on the grey gravel and dark asphalt; a single leaf falls slowly through the frame about every two seconds, with real flutter. Real low morning sun from camera left and slightly behind the trees, soft fill from the open sky over the lake; as thin clouds pass, the daylight drifts slightly brighter and dimmer, the way real weather breathes. The grade is natural and restrained: low-key mid-tones, soft highlight roll-off with nothing clipped, true blacks under the car, the blue paint, the yellow calipers and the autumn leaves as the only saturated colours against grey gravel and slate water. The same white balance, contrast and black level in every shot.

**REALISM**
> REAL LIVE-ACTION FOOTAGE shot on location by a real crew on an ARRI Alexa 35 with real spherical primes: fine organic sensor grain, edges a touch softer than the centre, natural motion blur from a 180-degree shutter, real time — no slow motion, no speed-up. The paint is a real clear coat that mirrors the trees and the sky, distorted along the body curves, and those reflections slide across the panels as the camera moves. Fine dust on the lower sills, a few grains of gravel in the tyre tread, slightly uneven brushed grain on the spokes. Tactile, imperfect, physical and true.

**AUDIO**
> The soundtrack contains exactly this and only this: light wind in the trees, a few leaves ticking on the gravel, distant water lapping on the shore. No music.

**NEGATIVE**
> No change of the wheel design between frames, no extra or missing spokes, no logos or horse on the centre caps, no wheels turning on the parked car, no body morphing, no second car, no people, no text, no number plate, no studio reflections, no plastic CG paint, no HDR, no glow, no time-lapse clouds, no fast-forward look, no camera shake, no floating AI camera, no zoom.

## Shot prompts (shot-specific part; append the shared texts above, then LOCKS)

### 1 — Hook wide (start K1) · CAM-MOTOR-PUSH · 8 s
> A cinematic commercial shot. The dark blue Ferrari 12Cilindri stands parked on the gravel lakeshore between two autumn trees, the lake and the mountain behind it.
> FIRST FRAME: the start image exactly. The car sits in the middle of the frame, its body about three-fifths of the frame width, its roofline at about half the frame height; the two tree trunks frame it left and right, their canopies fill the top of the frame; asphalt and gravel with fallen leaves fill the bottom 40 %.
> OPTICS: 24 mm full-frame look, about 74 degrees horizontal field of view, one constant focal length, deep focus from the leaves at the bottom edge to the far mountains.
> CAMERA: a slow, perfectly linear push straight toward the car on a real motorised dolly at a constant height of one metre, about 40 cm over the whole shot. It eases in over the first half second, travels at one even speed, eases out over the last second and holds. Level horizon, no pan, no tilt, no shake.
> ACTION: 0:00-0:03 the push begins; a leaf drifts down in front of the left tree; ripples shimmer on the lake. 0:03-0:06 the push continues evenly; tree reflections slide slowly across the bonnet and the doors; a thin cloud shadow crosses the far slope. 0:06-0:08 the push settles and holds; the car is still; leaves stir on the gravel.
> LOCKS: one car, parked and completely still, wheels not turning. One continuous shot: one slow linear push at one metre height, then hold. The wheels stay identical to the references.

### 2 — Front wheel arc (start K6) · CAM-ARC · 8 s
> A cinematic commercial shot of the front RS11 EVO wheel of the parked dark blue Ferrari 12Cilindri, at hub height, with the headlight above it.
> FIRST FRAME: the start image exactly; the front wheel fills about the lower half of the frame, the headlight and the front fender curve above it.
> OPTICS: 35 mm full-frame look, about 54 degrees horizontal field of view, focus on the spokes, the rear of the car and the lake falling gently soft.
> CAMERA: the camera travels a slow arc of about 20 degrees around the front wheel on a real curved track at hub height, about 40 cm above the ground, from slightly in front of the wheel toward the side, keeping the wheel centre at the same place in the frame. Constant slow speed, soft start, soft stop, then hold. The background swings slowly behind the wheel; the wheel only changes angle.
> ACTION: 0:00-0:03 the arc begins; sunlight glints along the brushed spokes. 0:03-0:06 the arc continues; the lake and the trees slide behind the wheel; the yellow caliper shows between the spokes. 0:06-0:08 the arc settles and holds; a leaf lands on the gravel beside the tyre.
> LOCKS: the wheel is still and identical to @wheel_front; five double-arm spokes; small silver cap with the small GT logo. One continuous arc at hub height, then hold.

### 3 — Dead-on front push (start K7, to be made) · CAM-MOTOR-PUSH · 8 s
> Dead-centre front view of the parked car at grille height (80 cm), 35 mm, deep focus; a slow linear push of about 50 cm toward the nose, ease-in, constant speed, ease-out, hold. The lake and the mountain stay centred behind the car; reflections of the trees slide symmetrically across the bonnet. LOCKS: car still, symmetrical framing, one push then hold.

### 4 — RS11 EVO macro (start K3) · CAM-SLIDER · 8 s
> A cinematic macro commercial shot of the RS11 EVO wheel: the spokes, the brushed grain, the small silver cap and the yellow caliper.
> FIRST FRAME: the start image exactly; the wheel centre slightly above the middle of the frame, spokes reaching to the frame edges.
> OPTICS: 100 mm macro look, about 20 degrees horizontal field of view; focus razor-thin on the spoke faces, the caliper slightly soft, the background a soft wash of gold and slate.
> CAMERA: a real 1.2 m slider moves left to right at a slow constant speed, about 30 cm over the shot, at hub height. Focus travels slowly along the spoke surfaces. Soft start, soft stop, hold.
> ACTION: 0:00-0:03 light rakes across the brushed grain, a fine highlight runs along one spoke edge. 0:03-0:06 the next spoke catches the sun; the yellow caliper glows between the arms. 0:06-0:08 the slide settles; the highlight rests on the cap.
> LOCKS: the wheel is still; the design is identical to @wheel_front at macro scale; the cap shows only the small GT logo.

### 5 — Rear wheel hero (start K2) · CAM-MOTOR-PUSH · 8 s
> Rear wheel under an autumn branch, the mountain with its cloud band above the rear deck (the reference's signature frame). Hub height (45 cm), 40 mm, deep-ish focus. A slow linear push of about 30 cm toward the rear wheel, ease-in, constant, ease-out, hold. Leaves on the branch at the top edge move gently in the breeze; one leaf falls past the lens; the cloud band shifts slowly. LOCKS: car still, rear wheel identical to @wheel_rear, one push then hold.

### 6 — Profile lock-off (start K4) · static tripod with life · 8 s
> Full side profile at 90 cm height, 50 mm, the whole car sharp, trees and shoreline softly rolled off. CAM-LIVING-TRIPOD: locked, level, only a faint 2–3 px organic drift. The world moves: ripples on the lake, mist at the foot of the mountain, a leaf falling, a cloud shadow sliding along the far shore, reflections breathing on the doors as the light changes. LOCKS: car still, wheels identical, frame locked.

### 7 — Rear ¾ deck push (start K5) · CAM-MOTOR-PUSH · 8 s
> Rear three-quarter at 1.4 m, 45 mm, branches framing the top; a slow linear push of about 40 cm along the rear deck toward the rear wheel and the exhausts; tree reflections glide across the rear haunch. LOCKS: car still, one push then hold.

### 8 — Roll-away (start K5) · SPEED-HFR ½ · static camera · 8 s
> The car pulls away slowly from the camera toward the lake road and the mountain, in slow motion at about half real speed, as from a real high-speed camera at 48 frames per second conformed to 24. The camera is locked at 1 m. The wheels rotate exactly at road speed with no slip, their spokes softening with natural rotational blur, never reverse-spinning; a few millimetres of squat as it pulls away; leaves skitter up behind the tyres and fall back slowly. *(Replace the REALISM line "real time — no slow motion" with SPEED-HFR for this shot.)* LOCKS: one car, moving only forward along its own axis; the wheel design stays identical while turning.

## Edit (picture) — `templates/edl_vossen_style.json`
Hard cuts on beat; whip L between 1→2; zoom-through into 4 with the "RS11 EVO" track-in title; hit on 5 (the drop); leak out of 7; ramp 1→2× on 8; slide into the card. Finish: grain 0.035, halation 0.3, vignette 0.25, CA 0.8, contrast 1.03, saturation 0.95; mids pulled down to the reference (median L* ≈ 31).

## Cost (Higgsfield, Seedance 2.5, 9:16, Dec 2026 prices)
- Draft 480p: 8 s = 24 credits per shot.
- Final 1080p: 8 s = 128 credits per shot (6 s ≈ 96).
- Keyframe (GPT Image 2.6, 752×1344): ≈ 1 credit.
