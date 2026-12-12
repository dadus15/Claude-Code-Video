---
name: cinedance-block-library
description: CINEDANCE — BLOCK LIBRARY v2 (Karima/Kaye method + automotive/product module + post-production FX). Assembles a full Seedance / Higgsfield video prompt from a short brief (TRICK, FORMAT, ASSETS, MAIN, FAIL, COUNT, TASK, ACTING) plus block codes: character, CAM-*, OPT-*, GRADE-*, world, rules, acting, sound, STOP-*, the Kaye shot skeleton (FIRST-FRAME, POSITION-REF, ACTION-TC, REALISM-DOC, LIGHT-BREATH, LOCKS) and the automotive module (CAR-LOCK, WHEEL-LOCK, CAR-PHYSICS, PAINT-REFLECT, CAM-MOTOR-PUSH, CAM-SLIDER, CAM-ARC, SPEED-HFR, AUTUMN-LAKE). Renders the edit with reel_fx.py: shutter-accurate ramps, whip / zoom / light-leak transitions, impact shake, track-in titles, film finish, brand end card. Use WHENEVER the user sends a brief in this format, lists block codes, mentions Karima or Kaye, asks for a Seedance / Higgsfield prompt from blocks, or wants a commercial car, wheel or product reel (e.g. "like the Vossen reel"), even written roughly, in Russian or Polish.
---

# CINEDANCE — BLOCK LIBRARY v2

> v2 = the original v1 library (Parts 1–6, unchanged except where marked **v2**) + Part 7 (the Kaye shot skeleton), Part 8 (automotive / product module), Part 9 (post-production FX with `scripts/reel_fx.py`), Part 10 (lessons from real failures). References: `references/VOSSEN-SHORT-BREAKDOWN.md` (primary reference, shot by shot), `references/VOSSEN-ANALYSIS.md`, `references/EDIT-FX.md`, `references/EXAMPLE-RS11EVO.md`.

Working document. You write a short brief and a list of codes — I assemble the full prompt. The full block texts are also here if you want to assemble something yourself or insert a passage manually.

---

## PART 1. HOW TO USE THIS

Send me a message like this:

```
TRICK: one sentence — what the technique is
FORMAT: duration, number of shots, cuts, aspect ratio
ASSETS: @1 = what, @2 = what ... and what NOT to take from each
MAIN: 1–2 rules that cannot be broken
FAIL: what is most likely to go wrong
COUNT: exactly how many of each thing are in frame
TASK: the character's small task that she does not abandon
ACTING: what she is playing internally, in one sentence
BLOCKS: codes from the library
```

You can write roughly and in Russian. I expand everything.

The minimum that works: TRICK + FORMAT + ASSETS + BLOCKS.

---

## PART 2. EIGHT RULES THAT HOLD EVERYTHING TOGETHER

1. **One trick per video.** The video is built around one technique; everything else serves it. Not "Karima paints in a field", but "the camera is attached to the brush and the world sways around the stationary brush". Without a trick, there will be a beautiful background with nothing happening.

2. **The rule, then its consequences.** Do not describe the picture — give a mechanical rule and derive 3–4 consequences from it. "The device is never visible" → so there is no outside view, no table with a phone, no hand holding a phone.

3. **Set priorities.** State explicitly: "THESE TWO RULES ARE THE MOST IMPORTANT IN THE SHOT". The model will understand what cannot be sacrificed.

4. **Numbers instead of adjectives.** "Beautiful", "slightly", "a little" — the generator cannot execute these. Replace them with a number or a comparison to the human body. Not "a small folder", but "one-twentieth of the frame width / slightly smaller than her head / would fit in her palm" — three independent measurements of the same thing.

5. **Describe the failure.** "IF THE FOLDER IS THE SIZE OF HER TORSO — THE SHOT IS WRONG." Address the failure in advance, rather than after generation.

6. **The negative is the inverse of your own idea.** General hygiene is needed, but half the ban list should concern this specific video: "the brush does not move within the frame", "the world does not stay still while the brush moves", "the folder does not grow when dragged".

7. **Ban contamination from assets.** Not just "do not take the people". Do not take the lighting, depth of field, colour scheme, sheet layout, or objects from the reference frame.

8. **Give the character a small task.** A task she does not abandon during the event. A giant hand lifts the girl — she keeps scrolling on her phone. This makes the character feel more alive than any description of her face.

---

## PART 3. BLOCK LIBRARY

### CHARACTER

#### FACE — Karima's face lock

KARIMA — FACE LOCK, EXACT FEATURES

References control the frontal face and the profile 100%. Zero drift. The same individual in every panel and every frame. If any feature listed below contradicts what the generator wants to produce, the reference and this description win.

**Ethnicity and overall read.** A young Kazakh woman of Central Asian appearance, 20 years old. Softly built features — nothing sharp, nothing chiselled, nothing angular. The face reads gentle and rounded, with the visual weight sitting low, in the cheeks and the mouth.

**Face shape.** A soft oval tending toward round. Widest across the cheekbones, which are broad, high-set and softly padded rather than sculpted. From the cheekbones the face tapers smoothly to a narrow lower face. The jawline is soft and unemphatic with a gently rounded angle — not a defined V, no hollow under the cheekbone. The chin is small, short and softly rounded, no cleft, no point.

**Forehead and hairline.** Moderately high, gently rounded, smooth even curve, no strong brow ridge. The hairline is softly rounded with fine baby hairs feathering at the temples and above the centre of the forehead.

**Eyes.** Almond-shaped, moderately spaced, sitting fairly level. The eye opening is modest in height and elongated horizontally. A clear but shallow upward tilt to the outer corners — the outer canthus sits slightly higher than the inner. A soft partial epicanthic fold covers the inner corner of each eye, so the inner canthus is gently hooded rather than open and pointed. The upper lid has only a shallow, low, partially hidden crease that disappears toward the inner corner — close to a low double lid, never a deep Western crease. The lid surface between crease and lashes is smooth and slightly full. A soft fullness sits directly beneath each lower lash line — a natural low-key under-eye pad, giving warm youthful softness rather than a hollow. Irises deep warm brown, nearly black-brown at the pupil edge, lifting to slightly lighter brown at the outer ring, with a defined dark limbal ring. Lashes dark, thick, long, naturally upward-curling, denser on the upper lid, thinner visible lower lash line. No eyeliner, no mascara clumps, no extensions.

**Brows.** Full, thick, naturally dense, dark brown with a slightly cooler tone than the hair. They sit LOW, close to the eye, which contributes strongly to her calm, level expression. Nearly straight with only a gentle rise toward the outer third — no high arch, no sharp peak. Inner ends fuller, slightly diffuse, softly feathered upward; the tail tapers and thins just past the outer corner. Individual hairs visible, growing in irregular directions. Unshaped, ungroomed, no drawn or filled outline.

**Nose.** Small to medium and soft. The bridge is LOW and broad, sitting close to the plane of the face with only a slight rise between the eyes — the nasal root is shallow and wide. From the front the dorsum reads as a wide, gently defined soft column rather than a narrow ridge, broadening toward the tip. The tip is rounded, softly bulbous and slightly upturned, with a small amount of definition but no point. Nostrils moderately wide with rounded, slightly flared alae and a soft alar crease. In true profile the line from brow to tip is nearly straight with a very shallow, barely perceptible depression at the bridge, then a gentle convex curve into the tip, which sits at a slightly upward-rotated angle. Short columella, slightly open nasolabial angle.

**Mouth — a defining feature.** Notably full lips, prominent in the face. The lower lip is markedly fuller and deeper than the upper, with a rounded, softly everted body and a well-padded centre. The upper lip is shorter in height but still full, with a soft, low, gently defined cupid's bow — two low rounded peaks with a shallow notch, never sharp, never overdrawn. The vermilion border is soft and slightly diffuse rather than crisply outlined. The philtrum is short with two shallow ridges. Mouth width moderate — it does not extend past the pupil lines. Corners sit level at rest, tucking in with small soft indentations. Natural warm rose-pink, deeper toward the centre, more diffuse at the edges, with a faint natural sheen on the lower lip only. Fine vertical lip texture. No lipstick, no gloss, no liner, no filler-look overinflation.

**Mid-face and profile.** The mid-face is relatively flat and soft in profile, with modest forward projection of the mouth region and only slight projection at the nose tip. The lips sit a little forward of the chin line, so the lower face reads gently convex. Short distance from nose base to upper lip, and from lower lip to chin — a compact, youthful lower third.

**Ears.** Small, close-set, rounded helix, small attached-to-slightly-free lobe. Multiple piercings: several small thin silver hoops in the lobe and lower helix, worn together on each ear. Present but never emphasised.

**Skin.** Warm light-to-medium tone with a neutral-to-slightly-olive undertone and a genuine soft flush across the cheekbones and nose. Real texture throughout: visible pores across the nose, inner cheeks and chin; slight natural unevenness in tone; a scatter of small faint freckle-like marks across the cheeks and the bridge of the nose; one or two very small blemishes, low-contrast; faint fine down on the outer cheek and along the jaw catching backlight. Slight natural shine on the nose tip, the centre of the forehead and the chin — never a full matte finish, never a plastic gloss. No airbrushing, no skin smoothing, no digital blur, no porcelain surface, no dewy filter.

**Neck and shoulders.** Slender neck of moderate length with a soft sternocleidomastoid line visible only when the head turns, and a shallow hollow at the base of the throat. Narrow, sloping shoulders, no visible muscularity.

**Expression at rest.** Level, quiet, unperformed. The low brows and modest eye aperture give a naturally calm, slightly serious neutral, with the fullness of the mouth keeping it soft rather than stern. Any smile is closed-mouth and very small — a few millimetres of lift at the corners at most, more readable in a slight narrowing of the eyes than in the lips.

**FACE BANS.** No Westernised features: no high narrow nasal bridge, no deep double eyelid crease, no large round wide-open eyes, no sharp chiselled jawline, no high sculpted cheekbones with a hollow beneath. No K-pop or idol styling: no thin over-plucked high-arched brows, no aegyo-sal exaggeration, no pointed V-line chin, no doll eyes, no glass skin. No age drift — she is 20, not a teenager and not thirty. No thinning of the lips, no cartoonish over-inflation. No makeup of any kind. No face-slimming, no eye-enlarging, no nose-narrowing, no jaw-sharpening. No AI-typical symmetry — her face is slightly asymmetric and must stay that way: one brow marginally higher, one eye marginally narrower, the mouth's corners not perfectly matched. No changed ethnicity, no ambiguous mixed-European read, no generic Asian model face.

#### BODY — proportions

Karima, 20 years old, Kazakh-Asian, 163 cm, slim slender build with real adult proportions — head roughly one-seventh of total height, legs roughly half total height, long thigh and long shin, narrow shoulders, natural waist. Not a doll, not chibi, not elongated, not stretched. Weight always readable through her points of contact with the ground or the seat.

#### MODEST — coverage

The neckline stays high and fully closed in every frame. No décolletage, no cleavage, no bare shoulders, no off-shoulder line, no cut-outs, no crop top, no bare midriff, no sheer fabric over skin, no visible undergarments, no body outline showing through the cloth, no suggestive framing. Hems never rise above the knee.

#### TASK — a small activity

The character has one small ongoing physical task that she does not abandon at any point, including during the main event of the shot. She continues it while looking, while reacting, while being interrupted. The task is mundane and unglamorous, and it is never the subject of the shot — it simply keeps running underneath everything else. Her reaction to the event is smaller than her commitment to the task.

*(the specific task comes from the brief — mixing paint, scrolling on her phone, twirling a brush between her fingers)*

---

### CAMERA

#### CAM-HANDHELD — handheld filming that can be felt

CAMERA — HANDHELD, AND IT MUST BE FELT

Every frame is shot by a real person holding a real camera in their hands. No tripod, no gimbal, no stabiliser, no rig, no dolly, no crane, no drone. The handheld character must be clearly and continuously visible — if any second looks locked off or smoothly stabilised, it is wrong.

Baseline, present in every frame:

- Continuous low-frequency wander of roughly 8–14 pixels in both axes, drifting in slow irregular arcs, never repeating and never returning to exactly the same position.
- On top of it, a fine high-frequency tremble of 2–4 pixels at roughly 6–9 Hz — the constant micro-shake of muscle holding weight.
- A slow breathing cycle: a 3–5 pixel vertical rise and fall on roughly a four-second period.
- A slow roll: the horizon drifts one to two degrees off level and back, never sitting perfectly straight.
- The frame never holds still for longer than about half a second before something moves it.

Operator behaviour that must be visible:

- Weight shifts — two or three per shot, each producing a 10–15 pixel lateral drift and a correction back. One is bigger and comes with a slight dip.
- Late reframes — the camera responds a beat AFTER the subject moves, overshoots slightly, pulls back. It never anticipates.
- Footstep bounce — during any walking move, each step gives a small vertical jolt and a brief tilt, so the move carries a walking rhythm rather than a glide.
- Imperfect starts and stops — every move begins with a small hesitation, has an uneven middle with one brief stall, and ends with a settle that takes a moment to stop wobbling.
- Breath-holds — during the most important beat the operator holds their breath: the wander drops to about half amplitude while the fine tremble slightly increases, then a released breath produces a visible small vertical drop.
- Focus that hunts — a human focus puller. Racks arrive a fraction late and make one correction past-and-back, passing through a real transitional beat where nothing is sharp.
- Wind or impact on the camera — two or three sharper 5–8 pixel jolts across the piece.

Forbidden: no zooms, no whip pans, no dolly track, no crane, no orbit, no drone, no digital-stabilisation look, no perfectly smooth arc, no locked-off frame, no snap focus, no camera move that arrives exactly on the beat.

#### CAM-LIVING-TRIPOD — a tripod shot with subtle life

A single fixed camera position, locked, level horizon. The framing does not change — no zoom, no push, no pan, no tilt, no dolly, no crane, no orbit.

The camera is not dead-still but barely alive: a very faint slow organic drift of roughly 2–3 pixels of low-frequency wander with an almost imperceptible micro-tremble, plus a slow breathing rhythm in the vertical. A locked-off tripod shot with a tiny amount of real-world life in it, never handheld, never calling attention to itself. Focus holds and breathes only a hair.

#### CAM-RIG — camera attached to an object

THE RIG — THIS IS THE WHOLE IDEA OF THE SHOT: the camera is CLAMPED PHYSICALLY TO [OBJECT] itself, on a short arm, WIDE-ANGLE LENS, mounted just behind it and looking forward past it. IT MOVES WITH [OBJECT] AS ONE RIGID BODY.

Therefore: [OBJECT] DOES NOT MOVE WITHIN THE FRAME AT ALL. It sits in EXACTLY the same position in the frame for every single frame of the shot — locked, nailed, immobile. The hand gripping it is ALSO LOCKED IN FRAME, entering from the same corner and never shifting.

INSTEAD, THE WORLD MOVES. Every movement of the arm is expressed as the environment SWINGING, SLIDING and RUSHING behind the stationary object. When she moves it across the room, the entire room WHEELS AND RUSHES ACROSS THE FRAME. When she lowers it to a surface, the SURFACE COMES RUSHING UP TO MEET IT from below and stops dead beneath it.

THE LOOK: wide-angle, roughly 18 mm, held very close. The object is HUGE in the near foreground and slightly stretched by the lens. DEEP FOCUS: everything sharp from the near object to the far wall. The opposite of a macro — no shallow depth, no dissolved background, no isolation.

BANS SPECIFIC TO THIS RIG: no object moving within the frame, no object drifting in frame, no object leaving frame, no shifting grip position in frame, no camera following the object from outside, no handheld coverage of the object, no orbiting it, no macro, no shallow depth, no blurred background, no isolated object on a soft background, no telephoto, no static background, no still world behind the object, no world staying still while the object moves.

#### CAM-POV — camera = object

THE ONE ABSOLUTE RULE: NO DEVICE IS EVER VISIBLE IN FRAME.

We are not filming [OBJECT]. We are seeing through one. There is no [OBJECT], no rectangle, no glowing thing anywhere in the picture. Nobody is filmed holding it. There is no third-person angle, no shot from outside. The lens IS the object: it lies where the object lies, it is picked up, it is looked into — and we only ever see the results of that, never the thing itself. If it appears anywhere in the picture, the shot is wrong.

Everything that happens to the object happens to the frame: when it is knocked, the WHOLE FRAME JUDDERS; when it vibrates, the whole view creeps sideways a few millimetres at a time; when it is lifted, the whole world swings in a fast motion-blurred arc and settles.

BANS: no device visible, no product shot, no third-person view, no shot from outside, no wide shot of the space, no cutaway, no reverse angle, no camera leaving the point of view.

#### CAM-PULLBACK-TURN — macro → pull-back → turn to the face

One continuous handheld take in three stages, no cut between them.

**Stage one — macro hold.** The frame is filled by the detail, shallow depth, heavy breath-hold character in the handheld.

**Stage two — the pull-back.** The camera draws back, a short modest retreat with visible walking bounce, revealing in stages: the whole object, then its edges, then its support, then the environment blooming into frame around it in soft bokeh. Focus stays on the near plane; the background resolves out of bokeh as the camera retreats.

**Stage three — the turn.** Without cutting, the camera ROTATES — a pan, the operator pivoting on the spot rather than travelling, swinging off the object and around onto her. Her shoulder comes in, then her arm, then her FACE arrives and the camera settles. The pan is not mechanical: a small hesitation at the start, an accelerating middle, a brief overshoot of a few degrees past her, and a correction back. Focus racks with it through a genuine transitional beat where neither plane is sharp, arriving on her eyes a fraction late and settling with one small hunt.

#### CAM-OVER-SHOULDER — over the shoulder, focus racking into the distance

A reverse angle from directly behind and slightly above her, close in, with the depth order fully legible in one frame: the back of her head and shoulder sharp in the near foreground occupying roughly the left third; the object she is looking at in the middle; and the thing beyond it in the distance.

Held on the near plane first. Then the camera drifts slowly sideways — the operator sidestepping, uneven, with a small pause halfway — while the focus racks off her head and the middle object and back into the distance. The middle object slides toward the frame edge and dissolves into a soft blurred vertical shape. The rack is not instant: there is a real transitional second where nothing is sharp. Her blurred head stays in the corner of frame for the whole beat.

#### CAM-HIGH — high viewpoint

Camera high above, looking steeply down across the whole space, taking in the full geography of the room or the field at once. The figure is small in the middle of all of it. Locked and level, with only the faintest drift. Everything in the space reads as a plan — the relationships between objects are the subject, not any single object.

#### CAM-MANUAL-ZOOM — hand-operated zoom

At a set moment, A HAND-OPERATED ZOOM PUNCHES IN on the detail she is working — the move is fast, slightly uneven, overshoots the intended framing by a few percent and corrects back, then holds. The zoom is mechanical and human, not a smooth digital push, and the handheld tremor increases visibly at the longer focal length.

---

### OPTICS

#### OPT-ANAMORPHIC

STRONG anamorphic lens character: horizontal squeeze and compression, oval elliptical bokeh, horizontally stretched highlights, curved barrel edge distortion, chromatic aberration toward the edges. NO lens flares, NO light streaks, NO floating bokeh circles. 2.39:1. Fine organic film grain. Mild natural vignetting at the corners.

#### OPT-PENTAX

Pentax 645 medium-format look: creamy rendering with beautiful natural roll-off into the highlights, gentle painterly colour separation, circular bokeh, shallow-but-not-extreme depth of field with a smooth transition into softness, mild natural vignetting, fine organic film grain. No anamorphic squeeze, no oval bokeh, no horizontal streak flares, no barrel distortion. Focus breathes slightly with the movement — real focus pulling with tiny imperfections, never snapping.

#### OPT-WIDE

Wide-angle, roughly 18 mm, held very close. The near subject is huge in the foreground and slightly stretched by the lens, with correct wide-angle stretch near the frame edges. DEEP FOCUS: everything sharp, from the nearest object to the far wall. No shallow depth, no dissolved background, no isolation, no telephoto compression.

#### OPT-MACRO

True macro rendering with very shallow depth of field. Focus travels along the surface as the camera drifts, only a few millimetres in focus at any moment. Surface texture is the subject — weave, ridges, grain, fibre, all readable at a scale the eye does not normally see.

#### OPT-NORMAL

Normal lens, roughly 45–50° horizontal field of view — natural perspective, no wide-angle stretch, no distortion. Sharp with a natural falloff into the background. Fine organic film grain, mild vignetting.

---

### GRADE

#### GRADE-BRIGHT

The whole piece sits in a bright, light, clean high-key register — luminous mid-tones, open shadows full of bounced ambient colour, clean whites in the highlights. Vivid but natural. Real modelling everywhere, nothing flat. No orange-teal grade, no heavy filter, no dark moody grade, no grey washed veil, no lifted milky blacks, no oversaturation.

#### GRADE-COOL-GREEN

Cool and faintly green, but BRIGHT. This is a light-filled space and it reads that way — normal to slightly airy exposure, the whites luminous and open, the shadows soft and shallow, no gloom. But the WHITE BALANCE STAYS COLD: the daylight is blue-grey, never golden, and the walls, cloths and her skin all lose their yellow. A light green tint sits through the midtones and the soft shadows — the character of the light, never a filter. Overall desaturated and quiet.

BUT THE FOLLOWING KEEP THEIR FORCE: [list the exceptions — the one saturated object, the costume colour, whatever must not go grey]. HER SKIN STAYS HUMAN: cooled and slightly dulled, never blue, never grey, never sickly.

Fine film grain, lifted milky blacks, very slight vignette.

#### GRADE-WARM-DARK

A low-key warm interior: umber, russet, oxblood and dull gold, with one clean cool note in the key light. Deep shadow occupies more of the frame than light does, but every textile and surface must still hold readable detail inside it — no crushed black silhouettes. True blacks in the deepest corners only. One saturated accent. No orange-teal grade, no sepia flattening, no grey veil, no flat evenly lit look.

#### GRADE-LOCK

THE GRADE — IDENTICAL IN EVERY SHOT, NO DRIFT ANYWHERE. The same white balance, the same contrast, the same saturation and the same black level from the first frame to the last. No lighting change at a cut, no grade drifting between shots, no style drift.

EXCEPTIONS THAT KEEP THEIR FORCE regardless of the grade: [list].

---

### WORLD

#### WIND

Strong wind, not a breeze, and every organic surface reacts on its own layer and its own timing.

- Grass is laid over in travelling gusts: waves race across whole fields, flattening blades in a moving band that crosses the frame in under a second, springing back behind.
- Trees bend as whole masses — trunks flexing, canopies shoved sideways and shivering, leaf clusters flipping to show pale undersides in a rippling flicker. Willow and hanging branches whip and lag hard, trailing, never still.
- Bushes shudder at a faster, tighter frequency than the trees.
- Wildflowers whip and nod violently on thin stems, at their own frequency again.
- Loose material rides the air: seed fluff, pollen, torn grass, dust and scattered leaves streaking past close to the lens at real speed.
- Clouds are sheared — edges tearing and re-forming, thin veils pulled off their tops, whole shapes deforming as they move.
- Fabric on the character lags her body by several frames, always.
- Wind noise bleeds into the audio — a constant pressure hiss rising and falling with the gusts.

Nothing gigantic moves quickly. Nothing distant moves at the speed of something near.

#### WATER

The water has a real current, flowing in one consistent direction, and this must be readable: long smooth glassy bands broken by fine ripple texture, with two or three places where the water rises over a submerged stone into a low standing riffle that holds position while the water passes through it. Small debris travels downstream at a consistent speed. Along the near bank the water laps and slides against the edge with a thin travelling line of tiny bubbles.

Across the middle, a broad band of intense glittering specular sparkle — hundreds of small brilliant points appearing and vanishing in fractions of a second as the surface tilts, travelling with the current, the band shifting slowly. Reflections on the surface are broken and trembling, never mirror-clean.

#### RAIN

THE RAIN IS THE DOMINANT ELEMENT OF THIS SHOT, NON-NEGOTIABLE. It falls across the entire location for the entire duration, in five depth zones:

- Directly at the lens — a few large out-of-focus drops streaking past, some striking and running on the glass.
- Near foreground — individual visible drops with real length and direction, lit hard where they cross a light source.
- Mid-ground — a dense readable curtain, drops still individually visible.
- Far ground — a grey haze of falling water softening everything behind it.
- Impact zone — the ground everywhere is wet, running, splashing, throwing up a low mist of bounce spray, with puddles taking rings continuously.

Every surface in the location is wet, streaming and reflective. Cloth is soaked, heavy and clinging in weight, not just damp.

BAN: no rain that exists only as water running down the character's body while the background stays dry. No dry ground. No dry architecture. No rain that stops between shots.

#### LIVING-BACKGROUND

Every layer of the background is alive, and each moves at its own correct speed for its distance.

- Birds: one or two designated events only — a loose group of five or six crossing the middle distance with real wing-beat speed, banking once together and catching a flash of light; or a single larger bird gliding high on flat wings. Small in frame, clearly distant, never crossing in front of the subject. No flock, no swarm.
- Cloud shadows travel slowly across distant slopes, dimming a whole area and releasing it.
- Atmospheric layers shift almost imperceptibly, so the far distance slowly changes density.
- Dust, pollen and small insects drift through any shaft of light and are visibly disturbed into small vortices by movement near them.
- The most distant elements — mountains, horizon, the moon — do not move at all. They are the still anchor in a frame full of motion.

#### INTEGRATION

INTEGRATION LOCK. The character is physically in this place.

- Her cast shadow falls on the real ground and on the objects around her, correctly angled to the fixed key light, and it moves when she moves.
- The ground is compressed, splayed or marked where her weight presses into it, and it stays marked.
- Architecture, foliage and foreground objects OVERLAP HER where the geometry demands it — she is occluded, not pasted in front.
- She is reflected in every reflective surface present.
- Bounce light from the nearest bright surface fills her shadow side.
- Airborne dust, spray, pollen and haze pass in FRONT of her as well as behind.
- She shares the shot's exposure, grain, haze and lens softness at her depth plane.

If any frame shows her sharper, brighter, cleaner or flatter than her depth plane — that frame is wrong.

#### SCALE

SCALE — WORLD AS HUGE. Do not describe her as small. Describe the world as enormous, measured in units of her body.

Give at least THREE independent cross-checks against her body, e.g.: the object is taller than her torso; it is wider than three of her shoulder-widths; its edge sits at her mid-thigh.

Plus ONE physical contact test: where she touches something, describe exactly what happens — her fingers wrap it and the tips do not meet, her palm compresses against it, the surface dents under her weight.

BAN SIZE DRIFT IN BOTH DIRECTIONS: she never becomes larger and never becomes smaller than the locked measurements at any point in the piece.

---

### RULES

#### PEOPLE-LAW — a global rule overriding assets

THERE IS ONLY ONE PERSON IN THIS ENTIRE PIECE, AND SHE COMES ONLY FROM [asset]. All other references supply framing, staging, location and camera position ONLY. TAKE NO PEOPLE FROM THEM — no faces, no heads, no bodies, no hands, no arms, no fingers, no clothing, no skin. Every hand and every arm seen in the piece is hers.

#### COUNT

CONTINUITY / COUNT LOCK: exactly [N] of [X], exactly [N] of [Y], exactly one of [Z]. These counts hold in every single frame. No duplicates, no second copy appearing in the background, no extra appearing at a cut, no crowd, no swarm, no herd. If more than the stated number is visible at any point, the shot is wrong.

#### FAIL

FAIL CONDITION: IF [the predicted failure] HAPPENS, THE SHOT IS WRONG.

*(write one line for each weak point — size, pose, count, direction of movement, emotion)*

#### NO-FREEZING

NOBODY FREEZES. In every shot there is continuous movement from its first frame to its last — hands, breathing, weight shifting, fabric moving, hair moving. No shot begins or ends on a still figure. No frozen poses, no motionless hands, no dead frames. The last second of the piece has as much life in it as the first.

#### CONTAMINATION — a ban on carrying over elements from assets

For every reference: take ONLY what is named, and take nothing else. Specifically DO NOT inherit from any reference image: its people, its hands, its clothing, its lighting, its colour temperature, its grade, its depth of field, its framing, its aspect ratio, its background, its studio backdrop, its sheet layout, its props, or any object visible in it that is not explicitly requested.

#### TEXT-ON — when text is needed

The text reads exactly "[WORDS]" — [how many] words, [case], correctly and legibly spelled, no other words, no numbers, no extension, no punctuation.

IT SITS [exact position relative to the object], separated by [gap]. It is [weight, colour, case, typeface] with [treatment], sized to match [reference scale] — subordinate to the object, never a headline, never a title card.

IT IS NEVER ON the object, NEVER INSIDE it, NEVER ACROSS its face, NEVER ABOVE it, NEVER BESIDE it, NEVER OVERLAPPING it, and never floating free of it. It travels with the object as one unit.

THIS IS THE ONLY TEXT ANYWHERE IN THE PIECE. No other words, no file names, no captions, no subtitles, no watermarks, no gibberish or misspelled lettering.

#### ANATOMY

ANATOMY — CRITICAL. Every hand has exactly five correct fingers with real knuckles, nails and creases and correct thumb opposition, holding its shape throughout. Two arms, two legs, correct joint directions. No melting, no fusing, no extra digits, no backwards joints, no morphing.

For animals: build the limb as a real skeleton — shoulder, upper limb, elbow, forearm, wrist, paw or hoof — with separate digits, pads and claws where they exist. The limb bends ONLY at real joints. No blob, no rubber, no fused toes, no shapeless mass of fur.

---

### ACTING

#### ACTING — the full acting-task block

ACTING TASK — HER (the whole performance is in the eyes; the task produces the emotion, it is not the absence of one):

SCENE DIRECTION (unspoken, played for herself): [what she is trying to do in these seconds]
MOTIVE (her fuel): [why it matters to her right now]
GOAL: [the concrete thing she wants from this moment]
OBSTACLE: [what stops her]
TACTIC: [how she works around it — this is what we actually see]

Moment to moment: [beat by beat, mapped to the timecodes, describing what the EYES are doing at each point — the face is a side effect of the eyes, never the point of the beat]

(Safety: gaze never into the lens; eyes always mid-task — searching, checking, receiving, refusing — never a blank hold, never a locked glassy stare.)

#### RESTRAINED

EMOTIONAL REGISTER — restrained throughout. Every peak reads through the BODY, not the face: a tightened grip, a caught step, a hand on a surface, a held stillness. Calibrated substitutions: a shout becomes a quiet exhale; a scream becomes a closed-mouth flinch; shock becomes a physical recoil that happens BEFORE any expression; delight becomes a two-millimetre brow lift and a slow blink.

Banned completely: wide grins, open mouth, gasps, hands over the mouth, theatrical shock, giggling, tears, trembling lip, eyebrow acting, hair-flip posing, any expression larger than a real person would actually make alone.

#### GAZE

She never looks into the lens — except at the designated moments listed below, which are deliberate events with exact timecodes: [list of moments]. Outside those moments, not for a single frame.

Her head and her eyes always agree: when her head turns, her EYES GO THE SAME WAY. No over-the-shoulder glance into the lens, no head rotation past 90 degrees.

Real gaze behaviour throughout: small involuntary micro-movements, irregular blinks at uneven intervals, smooth tracking when following something, brief downward glances. Never a fixed stare.

---

### SOUND

#### SOUND

AUDIO — SFX ONLY, NO MUSIC. No music of any kind, no score, no ambient pads, no swells, nothing melodic, no dialogue.

Only real diegetic sound, layered by distance: the room tone or open ambience of this specific space with its correct reverb; the near sounds of the character's body, clothing and contact with objects; the mid sounds of the location; the distant sounds at the edge of audibility. Her breathing present throughout. Every physical impact in the picture has its sound, and no sound exists without a visible cause.

#### SOUND-SWITCH

The soundscape changes perspective with the camera: when the point of view is lifted, moved or turned, the whole sound field swings with it — near sounds recede, new near sounds arrive, the reverb changes. At a hard cut or a wipe, the sound flips instantly and completely to the new space, on the exact frame, with no crossfade.

---

### NEGATIVE

#### STOP-BASE — general hygiene

No painterly or brushstroke rendering, no oil-painting look, no varnish sheen, no craquelure, no canvas weave, no aged-artwork colour cast, no illustration, no anime, no cartoon, no comic style, no 3D or CG look, no game-engine surfaces, no fur shader, no plastic or waxy skin, no beauty filter, no AI-smooth face, no smoothed pores, no glow overlay, no bloom, no glowing particles, no magical sparkles, no lens-flare graphics, no light streaks, no HDR, no teal-and-orange grade, no heavy colour filter, no oversaturation, no crushed blacks, no grey washed veil, no style drift.

No text, no letters, no numerals, no readable handwriting, no inscriptions, no captions, no subtitles, no watermarks, no logos, no brand names, no visible clothing labels.

No extra people, no crowds, no second face, no other hands entering frame, no extra limbs, no warped hands, no missing fingers, no six fingers, no morphing face, no glitch.

No slow motion, no speed ramp, no freeze frame, no fisheye, no visible rig, no visible camera arm.

**v2:** when SPEED-HFR is used, drop "no slow motion" from this line — the shot is deliberately generated slow so it can be ramped in the edit. Speed ramps are never asked of the generator; they are made in post (Part 9).

#### STOP-INVERSION — tailored to the specific video

Automatically: I take the TRICK line from your brief and ban 8–10 ways of reversing it. You do not need to write this separately.

Principle: if the rule is "the object stays still, the world moves", we ban "the object moves", "the world stays still", "the camera follows the object from outside", "the camera orbits the object", "the object leaves the frame", "the hand changes its grip in frame". One idea — ten negative formulations.

---

## PART 4. BLOCK ORDER IN THE FINISHED PROMPT

I always assemble the blocks in this order — it has been tested:

1. SCENE CONTEXT — one sentence about the trick
2. FORMAT — in numbers: duration, shots, cuts with timecodes, aspect ratio, music
3. PEOPLE-LAW — a global rule overriding assets
4. THE MOST IMPORTANT RULES — 1–2 unbreakable rules + FAIL
5. ACTIVE REFERENCES — the role of each asset + CONTAMINATION
6. BODY / SCALE — dimensions and cross-checks
7. FACE
8. SPATIAL LAYOUT — the order of objects by depth
9. ACTION TIMING — moment by moment, with timecodes
10. ACTING — as a separate block
11. CAMERA
12. OPTICS
13. WIND / WATER / RAIN / LIVING-BACKGROUND
14. PHYSICS + ANATOMY
15. LIGHTING
16. INTEGRATION
17. MATERIALS
18. GRADE + GRADE-LOCK
19. NO-FREEZING + COUNT + MODEST
20. SOUND
21. STOP-INVERSION + STOP-BASE

---

## PART 5. EXAMPLE OF YOUR MESSAGE

```
TRICK: the camera sits on the palette and looks up at Karima
FORMAT: 8 sec, one shot, 16:9, no music
ASSETS: @1 meadow location, @2 female artist sheet, @3 face
MAIN: palette stays still in the lower third; brush enters from above
FAIL: the camera starts flying around the palette
COUNT: 1 Karima, 1 palette, 3 brushes
TASK: she keeps mixing paint while looking at the mountains
ACTING: it is not working, but she has not given up yet
BLOCKS: FACE BODY CAM-RIG OPT-WIDE GRADE-BRIGHT WIND LIVING-BACKGROUND
 INTEGRATION NO-FREEZING COUNT FAIL ACTING RESTRAINED SOUND STOP-BASE
```

---

## PART 6. CHECKLIST BEFORE SENDING THE PROMPT

- [ ] There is one trick, stated in one sentence
- [ ] The format is specified in numbers in the opening lines
- [ ] 1–2 unbreakable rules are named
- [ ] There is at least one line saying "if X — the shot is wrong"
- [ ] All "beautiful / slightly / a little" are replaced by numbers or body comparisons
- [ ] There is a global rule about people and hands
- [ ] Each asset states what NOT to take from it (including lighting, DOF, colour)
- [ ] There is a COUNT line
- [ ] The character has a small task she does not abandon
- [ ] Half the ban list consists of inversions of this specific trick
- [ ] There is a NO-FREEZING block
- [ ] One grade applies to all shots, with named exceptions

---

## PART 7. THE KAYE SHOT SKELETON (v2)

The published Kaye / Karima prompts (Higgsfield blog "Oakley | Meta") all share one skeleton. It is what makes the motion read as real footage: every second of the shot is specified, the camera is a physical machine operated by a person, and the prompt ends by restating the locks. Use it for every video prompt; the Part 3 blocks slot into its sections.

```
@refs ROLES        who/what each reference supplies, and "Every visual quality comes only from …"
                   + "The result is REAL LIVE-ACTION FOOTAGE … captured in camera on location by a real crew."
MAP LEGEND         (only with POSITION-REF) colour-coded marks on the position plate
SCENE              one sentence: "A cinematic commercial shot …" + the trick
FIRST FRAME        exactly what frame 1 shows: subject position, size as a fraction of frame height,
                   what is at the top / bottom of frame, what is already in motion
OPTICS             one constant focal length, its horizontal field of view in degrees, focus depth
CAMERA             the move as a real machine + operator: start, ease-in, pace, ease-out, end framing,
                   then "holds static on that framing to the last frame"
FINAL FRAMING      what the frame shows when the move settles
ACTION             0:00-0:03 … 0:03-0:05 … — beat by beat, every second accounted for
PHYSICS            weight, contact, gravity, wind on loose parts
LIGHT              real source + how it breathes (clouds) + the only saturated colours
REALISM            camera body, shutter, grain, edge softness, materials with flaws (REALISM-DOC)
AUDIO              "The soundtrack contains exactly this and only this: … No music."
LOCKS              the 4-6 rules restated in one paragraph: count, one continuous shot, camera path, end state
```

Rules of the skeleton:

1. **One continuous shot per generation, 8–10 s.** Never ask Seedance for a cut inside a clip. The edit takes the best 2–3 s from the middle; the first and last 0.5 s of a generation are the weakest (start-frame settle, end drift).
2. **Every move has a mechanism and a person.** Not "the camera moves forward" but "a real dolly on track pushed by a real grip … eases in softly from the first frame … settles … holds". Kaye's phrase: *"with the faint organic smoothness of a human-pushed dolly"*.
3. **Speed in units.** "Moves about 40 cm over the whole shot", "about one quarter of real speed, as from a real high-speed camera at 120 frames per second", "one gallop stride takes about two seconds".
4. **Timecodes cover the whole duration.** A gap in the ACTION timeline is where the generator invents motion.
5. **End with LOCKS.** The model weights the end of the prompt; repeat the unbreakable rules there in plain sentences.

### FIRST-FRAME

FIRST FRAME: [subject] sits [where] in the frame, [size: "about a third of the frame height" / "its rim touches the left edge"]. The top of the frame shows [ ], the bottom [ ]. [What is already in motion at frame 1 — wind in the trees, a leaf mid-fall, water rippling]. Nothing starts from a dead still.

### POSITION-REF — a colour-coded composition plate

@Image N is the POSITION REFERENCE ONLY: it gives the composition of the final framing. Every visual quality comes from the location plate, the subject references and this text. MAP LEGEND: the RED shape on @Image N is [subject]; the YELLOW circle is [key detail]; the GREEN line is [horizon / ridge / kerb]. *(Make the plate yourself: a flat grey frame with coloured shapes drawn where things must end up. It fixes framing without contaminating look, light or design.)*

### ACTION-TC

ACTION:
0:00-0:0X. [beat] … 0:0X-0:0Y. [beat] … *(no gaps; the last beat says what holds to the last frame)*

### REALISM-DOC — documentary-grade capture

REALISM, documentary-grade, everything captured in camera:
- CAMERA AND LENS: shot on ARRI Alexa 35 with a real spherical prime. Fine organic sensor grain across the whole image, the edges of the frame a touch softer than the centre, natural motion blur from a 180-degree shutter on every movement. Colour natural and slightly restrained, as in a real commercial grade.
- MATERIALS: [real materials with real flaws — fine dust on the lower sills, a few grains of gravel stuck in the tyre tread, tiny water spots, slightly uneven brushed grain on the metal].
- AIR: [dust / mist / leaves / spray at several depths, some passing in front of the subject].
- The footage looks like a real high-end commercial shot on location: tactile, imperfect, physical and true.

### LIGHT-BREATH

LIGHT: real [sun / overcast] daylight from [direction]. As clouds move, the daylight drifts slightly brighter and dimmer, the way real weather breathes; cloud shadows slide across the far slopes. [The only saturated colours are …].

### LOCKS

LOCKS: [exactly N of X]. One continuous shot. The camera makes one [move] from [A] to [B] and then holds. [The subject's identity rule]. [The end state that must hold to the last frame].

### Block order with the skeleton (replaces Part 4 for v2 prompts)

1. @refs ROLES + PEOPLE-LAW / CONTAMINATION
2. MAP LEGEND (POSITION-REF)
3. SCENE (+ the trick, MAIN rules, FAIL lines)
4. FIRST-FRAME
5. OPTICS (OPT-*)
6. CAMERA (CAM-*) + FINAL FRAMING
7. ACTION-TC (+ ACTING blocks for people)
8. PHYSICS (CAR-PHYSICS / ANATOMY / SCALE)
9. WORLD (WIND, WATER, RAIN, LIVING-BACKGROUND, AUTUMN-LAKE)
10. LIGHT-BREATH + GRADE-* + GRADE-LOCK
11. REALISM-DOC + materials (PAINT-REFLECT, INTEGRATION)
12. AUDIO (SOUND / AUDIO-CAR)
13. NO-FREEZING + COUNT
14. STOP-INVERSION + STOP-BASE
15. LOCKS

---

## PART 8. AUTOMOTIVE & PRODUCT MODULE (v2)

For cars, wheels, watches, bottles — any hero object that must come out *exactly* as in its renders. Built from the Turismo RS11 EVO × Ferrari 12Cilindri job (see `references/EXAMPLE-RS11EVO.md`) and the technical analysis of the Vossen / Novitec reference (`references/VOSSEN-ANALYSIS.md`).

### The production pipeline (do not skip stages)

1. **Design crops.** Crop the product detail (each wheel) out of the client render at full resolution and upload it as its own reference. A whole-car render at 752 px gives the model ~150 px of wheel — not enough to hold a spoke design.
2. **Keyframe first (image model), animate second (Seedance).** Composite the client's car into the reference location with an image model (one still per shot, 9:16, 1080×1920 where possible), check every keyframe for design accuracy, then animate with the keyframe as `start_image`. Animating straight from a style reference lets the reference's own product leak in.
3. **Never pass a competitor's product frame as a reference to the video model.** Its wheels, badges and caps contaminate yours (observed: yellow Ferrari centre caps and thin NF12 spokes appeared on the client's wheel). Use competitor frames only to write the prompt and to build POSITION-REF plates.
4. **Draft at 480p, 8 s; final at 1080p, same prompt and start image.** Judge motion on the draft, not on a 4 s clip.
5. **Generate long, cut short.** 8–10 s per generation; use 1.5–3 s from the middle in the edit.

### CAR-LOCK — the car's identity

THE CAR is [make model, colour name], exactly as in @[render refs]: the same body lines, the same proportions, the same paint colour and flake, the same lights, the same glazing tint, the same ride height. Nothing is added or removed: no extra badges, no stickers, no aero parts, no number plates, no text. Badges appear only where they appear on the reference, at the same size. If the silhouette, the colour or any panel differs from the reference — the shot is wrong.

### WHEEL-LOCK — the product design

THE WHEELS ARE THE PRODUCT, AND THEY ARE IDENTICAL TO @[wheel crop] IN EVERY FRAME: [N] spokes; [describe each spoke: "each spoke splits into two thin arms that meet the rim as a narrow V, forming a sharp five-point star"]; finish [brushed silver-titanium with fine directional grain]; centre cap [small, silver, with a small dark logo — never a horse, never a shield, never a crest, never any car-maker emblem]; caliper [colour] behind the spokes; tyre [low-profile black, sidewall lettering soft and unreadable]. The design does not change when the wheel turns, when it is in motion blur, or when the camera moves. COUNT: exactly [N] spokes on every wheel, counted at frame 1 and at the last frame. IF ANY WHEEL SHOWS A DIFFERENT SPOKE COUNT, A DIFFERENT SPOKE SHAPE, A DIFFERENT CENTRE CAP OR A LOGO ON THE CAP — THE SHOT IS WRONG.

### CAR-PHYSICS

- **Parked car:** the car is completely stationary — wheels do not turn, the body does not rock, nothing on it moves. Only the world and the camera move.
- **Rolling car:** the wheels rotate exactly at road speed with no slip: the tyre contact patch never slides on the ground. Spokes carry natural rotational motion blur that grows with speed, never a reverse-spinning (wagon-wheel) look. The tyre flattens slightly where it meets the ground. The body carries its weight: a few millimetres of squat when it pulls away, a little dive when it brakes, a slow roll into a bend. Leaves and fine gravel are kicked up behind the tyres and fall back with real gravity. The car moves only forward along its own axis; it never drifts sideways.
- **Steering:** only the front wheels steer.

### PAINT-REFLECT

The paint is a real clear-coated surface: it mirrors the real surroundings — the trees, the sky, the lake — distorted along the body's curves, and those reflections SLIDE across the panels in the opposite direction to the camera move, at the correct parallax speed. Highlights sit where the sun actually is. No CG sheen, no uniform glossy gradient, no reflections of objects that are not in the scene, no studio softbox reflections outdoors.

### CAMERA — automotive moves (each one a real machine)

#### CAM-MOTOR-PUSH — the Vossen/Novitec signature
A slow, perfectly linear push straight toward [target] on a motorised slider/dolly, about [30–60] cm over the whole shot, at constant speed. It eases in over the first half second and eases out over the last second, then holds. Level horizon, constant height of [ ] cm, no pan, no tilt, no shake. *(The analysed reference uses this along the car's main axes: dead-on front, along the deck lid.)*

#### CAM-SLIDER — lateral truck
A real 1.2 m camera slider, moving [left → right] at a slow constant speed, about [60–100] cm over the shot, lens height [ ] cm. Foreground [leaves / gravel / branch] passes faster than the car (true parallax); the mountains do not move. Soft start, soft stop, no bounce at the end of the rail.

#### CAM-ARC — slow orbit around a detail
The camera travels a slow arc of about [15–30] degrees around [the front wheel], keeping it at the same place in frame, at hub height (about 40 cm), on a real curved track. The background swings behind the wheel; the wheel itself only changes angle. Never a full orbit.

#### CAM-GIMBAL-WALK
A stabilised gimbal carried by a walking operator: smooth but alive — a faint 2–4 px float and a gentle vertical rhythm of footsteps, no hard shake, no robotic smoothness. Slow walking pace.

#### CAM-TRACKING-CAR — rolling shots
Shot from a camera car driving alongside at exactly the subject's speed, [3–5] m away, lens at [hub / door] height. The subject stays locked at the same place in frame; the road and the trees stream past in motion blur; fine road vibration in the frame, damped by the arm. One continuous tracking line.

#### CAM-DRONE
A real cinema drone: one slow continuous move ([rise / fly-over / reveal]), horizon level, gentle banking only in turns, no jerky yaw.

### SPEED-HFR — native slow motion for ramping in post
Everything moves at about [one half / one quarter] of real speed, smooth and continuous, as from a real high-speed camera at [48 / 120] frames per second conformed to 24: falling leaves drift, water ripples roll slowly, the camera move is slow and silky. *(Generate shots that will be ramped like this; the edit speeds them back up to real time with shutter blending. Never ramp a real-time AI clip by skipping frames — it looks fast-forwarded and fake.)*

### SHUTTER-180
Natural motion blur from a 180-degree shutter: anything moving across the frame smears by half a frame's travel; still objects stay crisp. No strobing, no frozen razor-sharp motion.

### AUTUMN-LAKE — world block for the reference look
An alpine lake in late autumn, early morning. The water is calm with fine ripples and a soft shimmer; a low band of cloud hangs on the far mountain, its upper edge slowly shifting. Beech and maple trees in rust, amber and gold, some branches bare. A few single leaves (not a shower — about one every two seconds) fall slowly through the frame with real flutter; leaves lie on the gravel and the asphalt. The air is cool and clean; distance is softened by a faint haze, each farther ridge paler.

### AUDIO-CAR
The soundtrack contains exactly this and only this: [parked: light wind in the trees, a few leaves ticking on the gravel, distant water lapping] / [rolling: the V12 at [idle / mid revs], tyres crunching slowly over gravel, leaves skittering]. No music. *(Music and VO are added in the edit.)*

### Automotive negatives (add to STOP-INVERSION)
No change of the wheel design between frames, no extra or missing spokes, no logos on centre caps, no car-maker emblem on the wheels, no wheels spinning on a parked car, no sliding tyres, no car drifting sideways, no body morphing, no extra cars, no people, no driver visible unless asked, no number plate text, no studio reflections outdoors, no plastic CG paint, no time-lapse clouds, no fast-forward look.

---

## PART 9. POST-PRODUCTION FX — `scripts/reel_fx.py` (v2)

The generator makes clean, continuous, physically real shots; **the edit makes them a commercial.** Effects live at the seams between shots and on top of the image, never inside the motion. Full catalogue and parameters: `references/EDIT-FX.md`; starter EDL: `templates/edl_vossen_style.json`.

```bash
python3 scripts/reel_fx.py edl.json out.mp4    # needs ffmpeg, numpy, opencv-python-headless, pillow
```

| Code | Effect | Current-standard use |
|---|---|---|
| EDIT-RAMP | shutter-accurate speed ramp (`speed` curve, `shutter`) | Slow-mo HFR shot → real time on the beat; frames are blended over the virtual 180° shutter, so speed-ups carry real motion blur |
| EDIT-WHIP | whip-pan transition with directional blur (`trans_out: whip`, dir) | Between two shots that share a move direction; on a music accent |
| EDIT-ZOOM | zoom-blur "through" transition | Push into a detail → next shot of that detail; the macro reveal |
| EDIT-LEAK | warm light-leak dissolve (screen blend) | One time per reel, into the calm "breath" shot |
| EDIT-SLIDE | push-slide | Into or out of the brand card |
| EDIT-HIT | impact shake + 2.5 % punch on the first frames of a shot | On the music drop / sub hit only (1–2 per reel) |
| EDIT-TITLE | `track_in` title (letters settle from wide and soft) or `mask` rise | Product name on the hero detail |
| EDIT-FINISH | grain, halation, vignette, chromatic aberration, contrast, saturation | Unifies AI shots into one "shot on film" look |
| EDIT-LETTERBOX | animated cinema bars | Opening/closing "film" moment |
| EDIT-CARD | white brand end card, CTA, light sweep | Last 2.5–3 s |
| EDIT-GRADE | per-shot `grade: {"match_L50": 40, "match_sat": 0.29}` (or gamma/sat/gain) | Match every shot to the reference shot's measured brightness and saturation; references vary per shot |
| MOTION-REF | Seedance `video_references` as a camera-path reference | **Tested on RS11 EVO v3:** a grayscale, σ13-blurred clip of the *competitor's* shot copies direction and composition well (3/3 directions correct) but **overrides the start image and leaks body details** (N-Largo side intake, louvered rear screen, a mid-clip cut back to the start frame) and runs at ~½ the reference speed. So never use the competitor clip itself. Use a **self motion-ref**: warp *your own* keyframe along the reference's measured camera path (`frames.csv` dx/dy/scale) and pass that clip; verify with `scripts/match_motion.py`; fix residual speed with EDIT-FLOW, never with the EDL `speed` curve |
| EDIT-SMOOTH | `scripts/smooth_motion.py` — removes the once-per-second camera "pulse" of AI clips (gimbal-style path smoothing) | **Only when `scripts/smoothness.py` or the hitch report shows a pulse.** On parallax shots the global warp *raises* far-layer jitter (measured 0.06→0.17). Trim to the used window ± 0.5 s first, then `--sigma 2.5–5 --margin 1.03–1.06 --phase <trimmed frames> --report` |
| EDIT-FLOW | `scripts/path_lock.py src out --speed X --dur D --fps 30 --no-correct` — constant retime + optical-flow in-betweens | **Every speed change and every 24→30 fps conversion.** Never speed AI clips up with frame skip/blend (reel_fx `speed` curves): that was the cause of the judder (jitter 0.10–0.18 vs reference 0.03). Raw Seedance is already smooth (0.04); flow retime keeps it there |
| EDIT-WHEEL | `scripts/wheel_replace.py shot out --render crop.png --render-ellipse CX CY R --guess CX CY R` — tracks the rim ellipse per frame and composites the wheel from the client's render (light match + grain, tyre kept) | **Every shot where the wheel is readable and not spinning.** AI regenerates wheel designs; the client's product must be the render, pixel for pixel. Check `--debug` stills (first/mid/last) |
| EDIT-REVERSE | `ffmpeg -vf reverse` on a take whose camera goes the wrong way | Parked car, nothing with an arrow of time in frame: reversing fixes direction and keeps the car un-mirrored (a flip mirrors badges and plates). The zoom sign flips too |
| QC-SMOOTH | `scripts/smoothness.py clip [t_in t_out]` — near/far layer speed, jitter, relative jitter, step size | Compare every shot with the reference shot: relative jitter ≤ 0.05 and similar near/far ratio |

Edit rules (from the reference and current product-reel practice):
- When recreating a reference, copy its shot count and cut times exactly (Vossen Short, measured: 5 shots in 14.47 s: 2.17 / 2.93 / 3.20 / 3.07 / 3.10 s, cuts on 2-bar phrases at 160 BPM). Otherwise: 5–8 shots in 15 s, 2–4 s each.
- Cut on the beat or on movement; never cut a camera move before it has visibly travelled.
- Pair consecutive shots by move direction (slide L → whip L → slide L).
- At most one whip, one zoom-through and one leak per 15 s, and **none** when recreating a hard-cut reference such as the Vossen Short: there, the "effects" are the 50 % slow motion, the beat-locked cuts and the grade.
- No speed ramps on parked-car beauty shots; ramps belong to rolling or HFR shots.
- Sound design follows the cuts: a soft whoosh on a whip (never under text), a sub hit on the drop, a riser that ends on the reveal.

---

## PART 10. LESSONS FROM REAL FAILURES (v2)

| What went wrong | Why | Rule now |
|---|---|---|
| A prancing horse appeared on the wheel centre cap | The model "knows" Ferraris and fills logos in | WHEEL-LOCK names the cap and bans every emblem explicitly; IF-WRONG line |
| Competitor's wheel design leaked into the client's wheel | Competitor frames were passed as video references | Competitor frames only for prompt text and POSITION-REF plates |
| Motion looked fake, "fast-forwarded" | 4 s clips at 480p, then 2.4–2.6× speed-ups by skipping frames | 8 s generations, SPEED-HFR for ramp shots, shutter-blended ramps, 1080p finals |
| Shot plan built from a *related* film, not the reel itself | The reel could not be downloaded; the plan guessed "parked beauty only" and was wrong (the reel has a drive-off and a chase shot) | Analyse the reference reel itself first (Higgsfield `video_analysis_create` on its YouTube copy, cross-checked against YouTube's 25/50/75 % frames; `scripts/analyze_reference.py` on an MP4), then copy its shot count, timings, speeds and cut points 1:1 |
| Captions, title and card on a reference that has no text | House style applied over the reference | When the brief says "1:1", the reference's text rules win; put the brand on the object (demo plate) and keep the CTA to a short card after the reference length |
| Inconsistent light between shots (fog vs golden hour) | No shared light description | One LIGHT-BREATH + GRADE-LOCK text pasted into every shot prompt |
| Camera "breathes" once per second; motion reads as CG even on clean, smooth shots | Seedance builds clips from temporal chunks; at every 24-frame boundary the virtual camera jumps (measured 3–8× the motion deviation of other frames, scale and position) | Run `smooth_motion.py` on every shot (trim first; keep correction inside the overscan; check the report reads ≈ 1.0). Measure with `analyze_reference.py` (`frames.csv`: scale/inlier spikes at frames 24, 48, 72 …) |
| Car stands still for the first 2 s of a drive-off | The model holds the start frame (duplicate frames, zero motion) before the action | Read `dups` and speed in the per-second table and set `src_in` where the action starts; write the action start at 0.5–1 s in ACTION timecodes |
| Timings and camera moves taken from an AI video analysis were wrong (length 15.0 vs 14.47 s, cuts up to 0.9 s off, shot 3 "drive-off" is really an engine start, shot 4 "push + rise" is really an arc right, shot 2 slider direction) | Text analysis of a video is an estimate | Get the actual file (a phone screen recording is enough), crop away the player UI, find the loop offset, run `analyze_reference.py`, and copy the measured table |
| Camera moved the opposite way / wrong move type although the prompt described it | Text alone does not pin direction and speed; Seedance defaults to eased pushes | Use a self MOTION-REF (never the competitor clip: it leaks their car) and verify with `match_motion.py` before editing |
| Polish captions rendered as boxes (ą ę ł ż missing) | The bundled DM Sans is a Latin subset | For Polish text use a full font (e.g. DejaVu Sans / Noto Sans) or a full DM Sans build; test-render "ąćęłńóśźż" before every render with Polish text |
| Drafts looked darker and moodier than the reference | The written analysis said "crushed blacks"; the reference frames measure brighter (median L* 42–44 on daylight shots) | Always build a side-by-side sheet (reference still vs own frame, same shot) with measured L*/saturation before approving drafts |
| Car too small in the hook | Wide frame with no size rule | FIRST-FRAME states the car's size as a fraction of frame width |

### Checklist additions (v2)
- [ ] Every shot prompt follows the Part 7 skeleton and ends with LOCKS
- [ ] ACTION timecodes cover the full 8–10 s
- [ ] Product shots: CAR-LOCK + WHEEL-LOCK + a wheel crop reference + an IF-WRONG line about the cap
- [ ] No competitor frame passed to the video model
- [ ] Shots that will be ramped are generated with SPEED-HFR
- [ ] Draft 480p approved before the 1080p final; credit cost quoted before generating
- [ ] Every shot passed through `smooth_motion.py`; hitch ratio ≈ 1.0, no reflected edges
