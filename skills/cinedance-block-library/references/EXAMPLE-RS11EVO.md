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

## Shot plan v2: 1:1 with the Vossen Short (`VOSSEN-SHORT-BREAKDOWN.md`)

| # | In edit (s) | Keyframe | Generate | Speed | Camera |
|---|---|---|---|---|---|
| 1 | 0.0–2.0 | K1v2 (new): wide front ¾, eye level 1.5 m, 35 mm | 6 s | real time | gimbal push ~1 m + slight tilt down |
| 2 | 2.0–4.9 | K2 (exists: modelled on the reference cover frame) | 6 s | **SPEED-HFR ½** | lateral track L→R ~0.5 m at hub height |
| 3 | 4.9–7.4 | K3v2 (new): rear ¾ by the lake, bench on the left, 1 m, 35 mm | 6 s | real time | static, slight follow-pan; car drives off right→left |
| 4 | 7.4–11.2 | K4v2 (new): ground-level front ¾, 20 cm, 26 mm | 6 s | **SPEED-HFR ½** | ultra-slow push + rise |
| 5 | 11.2–15.0 | K5v2 (new): chase from behind on the mountain road, plate "TURISMO" | 6 s | real time | chase car at matched speed, 70 cm |
| card | 15.0–17.0 | — | — | — | Turismo CTA (required by the account rules; the reference has none) |

The shared CAR-LOCK + WHEEL-LOCK, WORLD + LIGHT + GRADE, REALISM, AUDIO and NEGATIVE texts above go into every prompt. **v2 grade change** for all shots: *"clear autumn morning, low sun through the canopy as back- and side-light, high contrast with deep, nearly crushed blacks under the car, rich saturated paint, cyan-blue sky, golden leaves, a subtle vignette"*. This replaces "natural and restrained".

### 1: Hook wide (K1v2) · 6 s · real time
> A cinematic commercial shot. The dark blue Ferrari 12Cilindri is parked on the gravel lakeshore under autumn trees, front three-quarter to the camera.
> FIRST FRAME: the start image exactly. The car spans from 20 % to 80 % of the frame width, its body between 35 % and 60 % of the frame height; gravel with fallen leaves fills the bottom 40 % of the frame; tree trunks and golden canopies frame the sides and the top; the lake with low mist lies behind the car.
> OPTICS: 35 mm full-frame look, about 54 degrees horizontal field of view, one constant focal length, deep focus.
> CAMERA: a 3-axis motorised gimbal at eye level (1.5 m), operated by a real operator walking slowly forward: one smooth push-in of about one metre toward the car with a slight tilt down, easing in from the first frame and easing out at the end, then holding. Horizon level; faint organic float, no shake.
> ACTION: 0:00-0:02 the push begins; dappled sunlight flickers on the roof as the canopy moves in a light breeze. 0:02-0:04 the push continues; tree reflections slide across the bonnet; mist drifts low over the lake. 0:04-0:06 the push settles and holds; a leaf drops onto the gravel.
> LOCKS: one car, parked and still, wheels not turning. One continuous gimbal push of about one metre, then hold.

### 2: Rear wheel profile (K2) · 6 s · slow motion
> A cinematic commercial close shot of the rear RS11 EVO wheel, the rear haunch and the ducktail of the parked car; the mountain peak with its white cloud band above the roofline; an autumn branch across the top of the frame.
> FIRST FRAME: the start image exactly. The rear wheel occupies 40–85 % of the frame width and 25–65 % of the height.
> OPTICS: 50 mm full-frame look, about 40 degrees horizontal field of view; the rim and the fender razor-sharp, the mountain soft.
> CAMERA: a real camera slider at hub height (45 cm) tracking slowly left to right, about 50 cm over the shot, constant speed, soft start, soft stop. The wheel stays prominent; the background slides slowly behind it with true parallax.
> SLOW MOTION, constant for the whole shot: everything moves at half of real speed, as from a real camera at 48 frames per second conformed to 24: the cloud band drifts slowly, the leaves on the branch sway in slow motion, a falling leaf floats down.
> ACTION: 0:00-0:02 the slide begins; a highlight runs along the brushed spokes. 0:02-0:04 the yellow caliper shows between the spokes as the angle changes. 0:04-0:06 the slide settles; the highlight rests on the rim lip.
> LOCKS: the wheel is still and identical to @wheel_rear; half-speed slow motion throughout; one slow lateral slide, then hold. *(Drop "real time" from the shared REALISM line for this shot.)*

### 3: Drive-off (K3v2) · 6 s · real time
> A cinematic commercial shot. Rear three-quarter view of the dark blue Ferrari 12Cilindri on the lakeside gravel, a wooden bench and fence on the left, the lake behind. The car pulls away and drives off from right to left along the gravel toward the lake road.
> FIRST FRAME: the start image exactly: the car stands in the lower centre of the frame (30–70 % of the width, 40–65 % of the height), its full-width rear light bar lit.
> OPTICS: 35 mm full-frame look, about 54 degrees horizontal field of view, medium depth of field, the rear of the car in focus.
> CAMERA: a locked tripod at waist height (1 m); in the second half the operator pans slightly to follow the car, smooth and a fraction late. No travel, no zoom.
> ACTION: 0:00-0:01 the car is still; faint exhaust haze at the tailpipes. 0:01-0:03 it pulls away gently: a few millimetres of squat, the rear tyres roll on the gravel at road speed with no slip, a little dust and a few leaves are kicked up behind them. 0:03-0:06 it drives off right to left at about 15–20 km/h, getting smaller, the dust settling behind it.
> CAR-PHYSICS: the wheels rotate exactly at road speed, the spokes soften with natural rotational motion blur and never spin backwards; the wheel design stays identical while turning; the car moves only forward along its own axis.
> AUDIO: the V12 pulling away at low revs, tyres crunching on the gravel, a few leaves skittering. No music.
> LOCKS: one car, driving off right to left along the gravel; static camera with a slight follow-pan; real time.

### 4: Ground-level front ¾ (K4v2) · 6 s · slow motion
> A cinematic commercial low beauty shot from ground level: the front RS11 EVO wheel, the headlight and the front bumper of the parked car dominate the frame; the golden canopy and blue sky above.
> FIRST FRAME: the start image exactly. The front wheel and bumper fill 15–85 % of the frame width and 25–75 % of the height; out-of-focus gravel at the bottom edge.
> OPTICS: 26 mm full-frame look, about 70 degrees horizontal field of view; the front wheel face and the headlight sharp, the foreground gravel soft.
> CAMERA: a motorised gimbal starting 20 cm above the ground: an ultra-slow push-in of about 30 cm combined with a slow rise of about 25 cm, eased in and out.
> SLOW MOTION, constant: half of real speed, as from a real camera at 48 frames per second conformed to 24: sunlight flickers slowly through the canopy, a leaf falls in slow motion across the frame.
> ACTION: 0:00-0:02 the push and rise begin; specular highlights glint on the fender and the polished wheel lip. 0:02-0:04 the canopy light flickers over the bonnet. 0:04-0:06 the move settles; the wheel holds the centre of attention.
> LOCKS: the wheel is still and identical to @wheel_front; half-speed slow motion; one slow push + rise, then hold.

### 5: Chase on the mountain road (K5v2) · 6 s · real time
> A cinematic commercial tracking shot from directly behind the dark blue Ferrari 12Cilindri as it drives along a two-lane alpine road beside the lake, mountains with a cloud band ahead, conifers and autumn trees beside the road. Its rear demo plate reads exactly "TURISMO" in black bold sans-serif on a white plate: the only text in the shot.
> FIRST FRAME: the start image exactly; the car spans 20–75 % of the frame width and 45–80 % of the height, the road's dashed centre line on the left.
> OPTICS: 35 mm full-frame look, deep focus, the car locked sharp.
> CAMERA: a real camera car (chase vehicle) follows at exactly the car's speed, about 6 m behind, lens 70 cm above the road. The car stays at the same place in the frame; the road surface and the roadside trees stream past with heavy motion blur; slight lateral drift of the chase car and fine road vibration.
> ACTION: 0:00-0:06 the car drives at 60–80 km/h along the road, through one gentle bend, the body rolling slightly into it; the wheels rotate at road speed with natural rotational blur; the rear light bar glows softly.
> AUDIO: wind rush, the V12 at mid revs, tyre roar on asphalt. No music.
> LOCKS: one car, driving away from the camera at constant speed; one continuous chase shot from directly behind; the plate reads "TURISMO" and nothing else; the wheel design stays identical while turning.

## Edit v2 (picture): `templates/edl_vossen_style.json`
Hard cuts at 2.0 / 4.9 / 7.4 / 11.2 s, each on an audio event (vocal hook → drop → hit → shout → snare); no captions or titles over the reference part; grade to median L* ≈ 31 with deep blacks and a subtle vignette; light grain only; CTA card 15.0–17.0 s. Music: phonk/hip-hop at ~130 BPM with a clean vocal hook in place of the profanity (the client's rule).

## Cost (Higgsfield, Seedance 2.5, 9:16, Dec 2026 prices)
- Draft 480p: 8 s = 24 credits per shot.
- Final 1080p: 8 s = 128 credits per shot (6 s ≈ 96).
- Keyframe (GPT Image 2.6, 752×1344): ≈ 1 credit.
