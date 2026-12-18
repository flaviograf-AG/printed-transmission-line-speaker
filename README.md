# Printed transmission-line speaker

A do-it-yourself hi-fi loudspeaker, 3D-printed and active. It aims to get as much deep, low-distortion bass as it can out of a small driver, and gives up loudness for it: about 95 dB at most. It is made for careful listening at home, not for parties ([key figures](#key-figures)). It is meant to play FLAC files, not MP3, straight from a phone over Bluetooth with aptX. aptX compresses the music again on the way, but loses little; an MP3 would be compressed twice. To play without Bluetooth's compression there is a [Wi-Fi option](#option-for-purists-lossless-over-wi-fi).

All the sound comes from one point: a 6.5-inch coaxial driver, its tweeter in the middle of the woofer, set in a waveguide with four petals. Behind the driver a bulb with a padded cage opens into a 1.5 m folded pipe that narrows towards a finned mouth at the speaker's base. One board in each speaker is amplifier, crossover and Bluetooth receiver at once: no separate amplifier is needed. The speaker prints in three large parts and a ring round the driver, and bolts together without permanent glue.

> **Status: design complete, never built.** No part of this speaker has been printed, assembled or measured yet. The geometry has been checked in the model and in a slicer. Every acoustic figure here is an **estimate** from a simulation and from the driver maker's published curves. Print the two small test pieces before you commit more than 8 kg of filament.

| | |
|---|---|
| ![Front view](docs/images/speaker_front.png) | ![Rear view](docs/images/speaker_rear.png) |

**[Look at the assembled speaker in 3D](assembly_tl_v2/TL2_Assembly_preview.stl)** (GitHub opens it in the browser)

## Contents

- **[Conclusions: the recommended setup](#conclusions-the-recommended-setup)**
- [The idea](#the-idea) · [Key figures](#key-figures) · [3D files](#3d-files)
- [Printer: size needed, and which ones fit](#printer-size-needed-and-which-ones-fit) · [Print settings](#print-settings)
- [Screws, nuts and inserts, part by part](#screws-nuts-and-inserts-part-by-part) · [Everything else to buy, with links](#everything-else-to-buy-with-links)
- [Padding](#padding) · [Sealing](#sealing) · [Amplifier, crossover and Bluetooth](#amplifier-crossover-and-bluetooth) · [Option for purists: lossless over Wi-Fi](#option-for-purists-lossless-over-wi-fi) · [How high to place it](#how-high-to-place-it)
- [Calculations](#calculations), [every chart line by line](#how-to-read-the-charts) · [Open points](#open-points) · [Rebuild the model](#rebuild-the-model) · [Licence](#licence)

Guides: [assembly](docs/assembly.md) · [padding](docs/padding.md) · [sealing](docs/sealing.md) · [electronics and crossover](docs/electronics.md) · [option for purists: lossless over Wi-Fi](docs/wifi-lossless.md) · [first test](docs/first-test.md) · [placement](docs/placement.md) · [calculations](docs/calculations.md) · [why it is shaped this way](docs/design-decisions.md)

## The idea

![Section with the absorbing material](analysis/padding/padding_1_where.png)

- **Transmission line.** The sound from the back of the cone is led through a long pipe. The pipe absorbs everything but the lowest notes and lets those out at the mouth, in step with the front of the cone. This pipe is tuned to about 43 Hz by calculation. That is lower than a plain pipe of the same 1.5 m (about 57 Hz), because it starts wide at the bulb and ends narrower. Not measured yet ([more](docs/calculations.md#tuning)).
- **Bulb and cage.** Directly behind the driver the pipe widens into a bulb. In its middle, behind the driver, stands a printed cage filled with rockwool, which soaks up sound that would come back through the cone. The air passes freely at the sides.
- **Taper.** From the third run on, the pipe narrows gently, from Ø175 to the area of a Ø140 pipe at the mouth. That shortens the line needed. How much it narrows also sets the tuning: this taper puts the line's support at 43 Hz and above, where this driver can use it ([why](docs/design-decisions.md)).
- **Coaxial driver.** The tweeter sits in the middle of the woofer, so both sound from one point.
- **Waveguide with petals.** The flare keeps the woofer's sound pointed forward from about 600 Hz, so less of it hits floor and side walls. It starts at the edge of the driver's frame, in line with the cone and at the cone's own angle, and follows one curve out to the petal tips; a separate ring over the driver's frame carries its first part and hides the screws. Its edge is cut into four petals and bent back. A round edge, equally far from the driver all the way round, would send its echo back all at once and leave a hole near 2.3 kHz ([how much the petals and the curve help](docs/calculations.md#the-waveguide)).
- **Active crossover.** There is no passive network. The amplifier board's signal processor splits the sound and corrects it; one amplifier channel drives the woofer, another the tweeter.

### The add-ons

| Add-on | What it is for |
|---|---|
| **Gel pads** (7 per speaker) | Four under the body keep vibration out of the floor and stop it sliding. **Three between head and body** (the top and the middle part) stop vibration passing from one to the other and keep them from buzzing against each other: at the front the two parts touch only through the pads. At the rear the cap bolts both together, so the separation is not complete. The pads sit in printed pockets 1 mm deep and stand 1 mm proud. |
| **Magnets and driver protector** | A removable four-arm guard keeps a hand off the cone, with one foot on each petal. Four magnets hide in the head, behind 2.0–2.4 mm of plastic; the guard's feet carry steel discs, held by a lip in each foot, without glue. Nothing shows when it is off. |
| **Hooks for the padding** | Ten hooks on the cage and 29 hooked fins in the neck of the bulb, the rear cap and run 3, each with a hole; and two plain thread eyes on the outer wall of the rear cap's dome. All padding is held twice: by the hooks, and by nylon thread laced through the holes. |
| **Liquid-gasket grooves** | A groove round each opening of the rear joint takes a bead of silicone, so the joint is airtight and can still be opened. |
| **Cable pipes** | Two oval pipes under the rear cap let the two speaker cables in; silicone closes the gap round them. |
| **Amplifier bay** | The board slides in under the rear bend from the right (seen from the front) behind printed guard bars. Two ribs on its floor carry the weight from the rear pads to the pipe. |
| **Handles** | One on each side of the rear cap. |
| **Ornament** | A Greek key, engraved: a stripe along the spine from the waveguide's back to the amplifier bay, and a ring with a name on the base. It is cut 0.5 to 1 mm deep into the outside only, and has no effect on the sound. Black acrylic paint in the grooves makes it stand out ([how](docs/assembly.md#ornament-painting-the-grooves)). To print your own name or none at all, [rebuild the model](#rebuild-the-model). |

![Ring on the base](docs/images/ornament_base.png)

![Exploded view](docs/images/speaker_exploded.png)

## Key figures

| | |
|---|---|
| Size assembled | 381 mm wide, 580 mm deep, 671 mm high on its pads |
| Driver height | 481 mm above the surface it stands on |
| Weight | about 11 kg as sliced, with driver and filling |
| Line | 1.50 m long, 40.1 L of air, mouth 280 × 65 mm (155 cm² between the fins) |
| Bass (estimate) | within about 2 dB of the midrange from 48 Hz; 2–3 dB down at 45 Hz, about 6 dB down at 40 Hz, with the crossover program loaded |
| Sensitivity (estimate) | 85 dB at 2.83 V and 1 m for the finished speaker. The bare woofer has 91 dB, as SICA says ([where the 6 dB go](docs/calculations.md#sensitivity-why-85-db-when-sica-says-91)) |
| Loudness (estimate) | about 95 dB at 1 m from 50 Hz up, 92 dB at 45 Hz, 89 dB at 40 Hz, at full volume (11 V, about 15 W). The cone then just reaches its ±4.5 mm |
| Placement | free-standing, at least 0.5 m from any wall; top of the furniture or stand at **50–65 cm** |

**Not a loud speaker.** About 95 dB at 1 m from one speaker is all it plays, by calculation, and it never goes beyond that. This is a speaker for listening closely at home, at normal levels, where an even and clean sound matters most. It is not made for parties or for filling a large room. The design puts its effort into accuracy, not loudness: one fixed level holds the whole range, from the deepest note to the highest, so the balance stays the same up to full volume ([chart 6](#chart-6-how-loud-it-can-play)).

## Conclusions: the recommended setup

**Load program 1, fill the pipe exactly as planned, set the level once, use no limiter, and put each speaker on a 60 cm stand, upright, turned half way towards you (about 15°) and 0.5 m or more from any wall.** On paper that gives an even sound from about 48 Hz up, and about 95 dB at 1 m per speaker, with the same even sound at every volume.

| What | Recommended | Why this choice |
|---|---|---|
| **Crossover** | [**program 1**](docs/electronics.md#two-crossover-programs) | the more even of the two at your seat, and the one that forgives more ([below](#why-program-1-and-not-program-2)) |
| **Filling** | [as planned](#padding): rockwool in the cage, 180 g of polyester, dense at the start of the rear cap | the most even bass. Less leaves the pipe's overtones in; more also makes the cone travel further ([below](#why-this-amount-of-filling)) |
| **Limiter** | [none](docs/electronics.md#level-no-limiter-needed) | the level in the next line already keeps the cone within its 4.5 mm, the mark where SICA's distortion reaches 10 %. A limiter would change the music; a fixed level does not |
| **Level** | **set once, so that full volume is 11 V** | about 15 W for the woofer, half of what the amplifier can give. It is also the ceiling of the volume knob. **Do not skip it:** with the amplifier's whole 15.5 V the cone would travel 6.3 mm |
| **High-pass at 33 Hz** | always on | this is what protects the cone. Without it the deepest notes swing it past 8 mm |
| **Amplifier and supply** | TinySine TSA7802B with **24 V**, one per speaker | it could give the woofer 30 W; the level uses half of that, so the amplifier never comes near its own limit |
| **Height** | stand or furniture **60 cm** high (50–65 cm) | puts the driver level with the ears of an adult in an armchair |
| **Direction** | upright, turned **half way towards you**, about 15° | no need to be exact: from pointing straight at you to 20° past you the sound is nearly the same. The waveguide's petals do that |
| **Distance to walls** | 0.5 m or more | nearer to a wall the bass gets too strong |
| **Bluetooth** | [aptX](docs/electronics.md#2-the-bluetooth-codec-aptx), phone at 90–100 % with a volume knob on the board, phone's equaliser off | loses the least; corrections belong in the board's program |

### Why program 1 and not program 2

Program 1 was made for this speaker. Program 2 starts from the crossover that SICA made for a plain box and adapts it to this speaker ([what was changed](#chart-4-the-crossover-filters)). At your seat, against a perfectly even speaker (0 dB):

| | Program 1 | Program 2 |
|---|---|---|
| 48 Hz to 5 kHz | **−2 to +2 dB**, 0.8 dB on average | −3 to +2 dB, 1.1 dB on average |
| Treble, 5 to 15 kHz | **−2 to +3 dB**, centred | 0 to +4 dB: bright |
| If SICA's other published tweeter curve is the right one | **−2.5 to +2 dB** | −4 to +1 dB, with a dip near 3.1 kHz |
| Straight in front of the speaker | **−2 to +2 dB** | −2.5 to +2.5 dB |
| Woofer and tweeter equally loud at | **2.3–2.6 kHz**; the filters cross at 3 kHz | 2.1–2.4 kHz |
| Cone travel at full volume | 4.5 mm | the same: both use the same bass filters |

(Up to 5 kHz, where not stated otherwise. "On average" is the root mean square.)

**Be fair to program 2:** program 1 was fitted to this same estimate, so it is bound to look good in it. Program 2 rests on a crossover that SICA built and measured, though in a plain box. That is why it stays as the control: [measure both](docs/first-test.md), and if the microphone prefers program 2, believe the microphone. One weak spot of program 1: if the tweeter plays 0.05 ms too early, a dip of nearly 5 dB appears near 2.2 kHz. Setting the delay (step 5 of the first test) removes it.

### Why this amount of filling

| Filling | Bass, 48–350 Hz, against an even speaker | Cone travel at full volume (11 V) |
|---|---|---|
| none | −10 to +16 dB | 7.0 mm |
| half | −3 to +2 dB | 4.4–4.8 mm |
| **as planned** | **−1 to +2 dB** | **4.4–4.5 mm** |
| twice as much | −4 to +2 dB | 5.0 mm |

Too little leaves the pipe's own overtones in the sound, too much takes away the bass at the tuning and the pipe's grip on the cone.

### First start, in this order

1. Put all the filling in and tie it, then close the speaker.
2. Measure the woofer's [impedance](docs/first-test.md): it shows whether the filling is right.
3. Load program 1 and set the level, tweeter still disconnected.
4. Connect the tweeter. Start at low volume.
5. Listen for a few days. Then adjust by taste, only these two: **220 Hz shelf** between −3 and +2 dB for your room, **tweeter level** by ±1 dB.

### How sure is this?

- **Well supported:** the pipe, its tuning near 43 Hz, the cone's travel. [Hornresp and a second program](docs/calculations.md#checked-with-two-other-programs) come to nearly the same results.
- **Less sure, 1–3 dB either way:** 250–450 Hz, and 1.3–3 kHz, where the waveguide and the crossover work together.
- **Not tested at all:** everything on a real speaker. The setup above is the best starting point, not a measured result.

## 3D files

All in millimetres (the GLB is in metres, as its standard asks).

| Use | Files |
|---|---|
| **To print**: each part separately, already turned the way it prints | [`print_tl_v2/`](print_tl_v2): [head](print_tl_v2/TL2_Head.stl), [ring round the driver](print_tl_v2/TL2_Ring.stl), [body](print_tl_v2/TL2_Body.stl), [rear cap](print_tl_v2/TL2_RearCap.stl), [driver protector](print_tl_v2/TL2_Guard.stl), [plugs that close its feet](print_tl_v2/TL2_GuardPlugs.stl), [magnet test piece](print_tl_v2/TL2_MagnetTest.stl), [driver seat test ring](print_tl_v2/TL2_SeatTest.stl), [ornament test plate](print_tl_v2/TL2_OrnamentTest.stl) |
| **Whole speaker in one file** | [`TL2_Assembly.stl`](assembly_tl_v2/TL2_Assembly.stl) (full detail), [`TL2_Assembly_preview.stl`](assembly_tl_v2/TL2_Assembly_preview.stl) (lighter, opens on GitHub), [`TL2_Assembly.glb`](assembly_tl_v2/TL2_Assembly.glb) (five named, coloured parts you can hide one by one) |
| **Each part in its place in the speaker** | [`assembly_tl_v2/parts/`](assembly_tl_v2/parts): load all five and they fit together |
| **Editable model** | [`tl_v2.blend`](tl_v2.blend) (Blender 5.3), built entirely by [`build_tl_v2.py`](build_tl_v2.py) |

![Parts as they print](docs/images/parts_print_position.png)

## Printer: size needed, and which ones fit

**You need at least 420 × 420 mm of bed and 500 mm of height.** Both limits are tight, and both are needed:

| Part | Width × depth × height as printed | What it uses up |
|---|---|---|
| Head | 381 × 381 × 388 mm | nothing: 19 mm spare on each side |
| Body | 292 × 385 × 494 mm | the height: 6 mm spare |
| Rear cap | 360 × 416 × 188 mm | the bed: 2 mm spare |
| Driver protector | 221 × 221 × 26 mm | nothing |

| Printer | Build volume (mm) | Fits? |
|---|---|---|
| [Anycubic Kobra 3 Max](https://store.anycubic.com/products/kobra-3-max)† ([review](https://www.tomshardware.com/3d-printing/anycubic-kobra-3-max-combo-review)) | 420 × 420 × 500 | **Yes. The parts were designed for it.** |
| [Anycubic Kobra 3 Max V2](https://store.anycubic.com/collections/3d-printers/products/kobra-3-max-v2-combo-3d-printer)† | 420 × 420 × 500, as reported | Yes |
| [Anycubic Kobra 2 Max](https://www.tomshardware.com/3d-printing/anycubic-kobra-2-max-review) | 420 × 420 × 500 | Yes |
| [Sovol SV08 Max](https://www.3djake.com/sovol/sv08-max) | 500 × 500 × 500 | Yes, **without** the enclosure kit, which is reported to lower the height to 450 |
| [Comgrow / Sovol T500](https://www.3djake.com/comgrow/t500) | 500 × 500 × 500 | Yes |
| [Rat Rig V-Core 4.1, size 500](https://wiki.ratrig.com/products/v-core-4-1) | 500 × 500 × 500 nominal | Yes, if your build really reaches 494 mm of height: check |
| [Modix BIG-60](https://www.modix3d.com/big60/) | 600 × 600 × 660 | Yes |
| [Elegoo OrangeStorm Giga](https://www.3djake.com/elegoo/orangestorm-giga) | 800 × 800 × 1000 | Yes, with room to spare |
| [Elegoo Neptune 4 Max](https://wiki.elegoo.com/en/faq/neptune-4-max-faq) | 420 × 420 × 480 | **No**: the body is 14 mm too tall |
| [Creality CR-M4](https://www.creality.com/products/cr-m4-3d-printer) | 450 × 450 × 470 | **No**: the body is 24 mm too tall |
| Anycubic Kobra Max (the first one), 400 × 400 × 450 | | **No** |
| Printers of 350 mm and below | | **No** |

Sizes are from the linked pages and reviews, read in December 2026. (†: the shop refuses automated checks; the size comes from the review or from search results.) Nobody has printed these parts on any of these machines yet. Before buying, check the *usable* bed: purge lines and bed clips can take a few millimetres, and the rear cap has only 2 mm to give.

## Print settings

**Material: plain, unfilled PETG.** Not PETG-CF: the fibres weaken the bond between layers, and this box has to be airtight. Keep it dry, one brand and colour.

| Setting | Value |
|---|---|
| Nozzle, layer | 0.4 mm, 0.2 mm |
| Walls | 4 |
| Infill | 15–20 % gyroid |
| Top / bottom layers | 6 / 4 |
| Temperature | 240 °C nozzle, 80 °C bed (start from your filament's own label) |

| Part | Lies on | Supports | Brim | Filament |
|---|---|---|---|---|
| Head | its rear joint face, waveguide up | **off** | none | 3.39 kg |
| Body | its mouth | **on build plate only**, tree type. They carry the part while it grows: do not switch them off | 8–10 mm, outside only | 3.78 kg |
| Rear cap | its joint face | **on build plate only** | none | 1.20 kg |
| Ring round the driver | its back, curve up | off | none | about 0.08 kg (from the model, not sliced) |
| Protector, plugs, test piece | as in the file | off | none | 0.08 kg |

The head's figures were sliced for the head of 2026-12-13; the head on the new curve will be sliced again before it is printed.

One speaker takes about **8.5 kg**: buy 10 rolls of 1 kg, or 19–20 for a pair.

- **Do not rotate the files.** Load, centre, slice.
- **The head needs no supports** (sliced for the head of 2026-12-13: slice the new one and look inside the four magnet pockets, whose ends now face the bed at a flatter angle). Your slicer may mark eight small spots in the grooves behind the petals. Each is about 2 × 3 mm and held from both sides, so it closes by itself. It may also mark the ornament's grooves: these are ledges of 1 mm at most, leave them without supports too.
- **Do not print the head solid.** The thick ribs behind the petals are meant to be infill.
- **Cut the sliced preview open** and make sure there are no supports inside the body's pipe or inside the head. If there are, the setting is on "everywhere".
- Twelve loose plates, 0.6 mm thick, print inside the body's mouth. They only keep supports out of the pipe. Throw them away.
- The body is 494 mm tall on a narrow foot. If your slicer allows it, slow the outer walls and the acceleration for the upper half.
- The head uses nearly three and a half rolls, the body nearly four: set up the automatic roll change first.

These settings were checked by slicing in PrusaSlicer 2.9.7 (supports: body 85 cm³, none taller than 101 mm; cap 71 cm³; head none). Estimated printing time at the slicer's modest default speeds: head 11 days, body 12 days, cap 4 days. Profiles and results: [`analysis/slicer_check/`](analysis/slicer_check).

**Print these two first:**
1. [`TL2_MagnetTest.stl`](print_tl_v2/TL2_MagnetTest.stl) and the protector: they decide which magnets to buy before the pockets are fixed in the head ([how](docs/assembly.md#driver-protector-and-magnets)).
2. [`TL2_SeatTest.stl`](print_tl_v2/TL2_SeatTest.stl), the driver seat cut out of the head as a ring (Ø200 × 36 mm, waveguide side up, no supports). Try an insert, the real driver and the ring in it: the driver has to sit flush, its eight holes have to line up, and the ring has to go on one way only ([what to check](docs/assembly.md#driver-seat-test)). Print the head and the ring only after this test, and only from a model rebuilt with your driver's measurements ([measure the driver first](docs/assembly.md#measure-the-driver-first)).

Before the body, if you care about the look: [`TL2_OrnamentTest.stl`](print_tl_v2/TL2_OrnamentTest.stl), the ring and the name cut out of the base as a plate. Print it upright, as it lies in the file, in the body's settings without supports and with an 8–10 mm brim on both sides. It shows how the engraving comes out and is the place to [try the paint](docs/assembly.md#ornament-painting-the-grooves).

## Screws, nuts and inserts, part by part

Quantities are for **one** speaker. Double them for a pair.

| Where | Part | Qty | Goes into |
|---|---|---|---|
| **Head**, driver seat | Threaded insert, M4 inside, M6 outside, up to 10 mm long | 8 | printed holes Ø5.0 × 14 mm on a Ø164.2 circle |
| | Screw M4 × 16, button head (ISO 7380) | 8 | through the driver's frame into the inserts |
| **Rear cap** to **head** | Screw M5 × 30, button head (ISO 7380), stainless A2 | 7 | from behind, through the cap |
| | Washer M5 | 7 | under the screw heads only |
| | Self-locking nut M5 (DIN 985) | 7 | slots in the rim of the head's collar; no spanner needed |
| **Rear cap** to **body** | Screw M5 × 30, washer M5, self-locking nut M5 | 7 of each | the same, in the body's collar |
| **Body**, amplifier bay | Heat-set insert M3, 5.7 mm long | 2 | the two rear posts, holes Ø4.0 × 6 mm |
| | Screw M3 × 6 | 2 | from above, through the board; its front edge sits on two printed pins. Not longer: an M3 × 8 reaches the bottom of the insert's hole before the board is tight |
| **Body** underside | Gel pad, oval 32 × 25 × 2 mm | 4 | pockets in the four feet |
| **Head** on **body** | Gel pad, oval 32 × 25 × 2 mm, against vibration between the two | 3 | pockets on top of the body: two at the front, one at the rear |
| **Head**, behind the petals | Magnet Ø20 × 6 mm | 4 | round pockets, glued with epoxy |
| **Protector** feet | Steel disc Ø20 × 2 mm | 4 | into the feet from the protector's front, onto a lip; a printed plug closes each foot. No glue |

**Total: 14 × M5 × 30, 14 × M5 washers, 14 × M5 lock nuts, 8 × M4 × 16, 8 × M4/M6 inserts, 2 × M3 inserts, 2 × M3 screws.**

Tools: hex keys 2, 2.5 and 3 mm, soldering iron with an insert tip, screwdriver with a shaft of at least 50 mm, calipers, kitchen scale, long blunt needle.

## Everything else to buy, with links

Links were opened in December 2026 unless marked †; those shops refuse automated checks, so only the search entry was seen. They are examples, not endorsements, and nobody paid for them.

| Item | Per speaker | Link |
|---|---|---|
| **Driver**: SICA 6,5 C 1,5 CP, 8 + 8 Ω, code **Z004102** | 1 | [SICA product page](https://sica.it/prodotto/6-5-c-1-5-cp/) · [data sheet 2023](https://sica.it/wp-content/uploads/2023/12/Z004102.pdf) · shops: [Uraltone](https://en.uraltone.com/sica-6-5-c-1-5-cp-8-ohm-6-5-8ohm-6-5-speaker.html), [BS Acoustic](https://www.bsacoustic.com/wide-range-hifi-speakers/65c15cp/), [SoundImports](https://www.soundimports.eu/en/sica-65-c-15-cp.html) (sold out when checked) · [SICA distributors](https://sica.it/distributors/) |
| **Amplifier + crossover + Bluetooth**: TinySine **TSA7802B** | 1 | [TinySine](https://www.tinysineaudio.com/products/2-x-50w-bluetooth-dsp-audio-amplifier-board-tsa7802bapt-x)† · [Audiophonics](https://www.audiophonics.fr/en/amplifier-boards/tinysine-tsa7802b-p-18865.html) |
| **Programmer** for the board's DSP: TinySine USBi | 1 per pair | [Audiophonics](https://www.audiophonics.fr/en/dsp-av-processors/tinysine-usbi-jtag-dsp-sigma-dsp-programmer-p-14836.html) |
| **Power supply** 24 V DC, 3–5 A | 1 | [Mean Well GST120A24](https://www.meanwell.com/webapp/product/search.aspx?prod=GST120A) (-P1M has a 5.5 × 2.5 mm plug). The board's jack has a 2.5 mm centre pin, plus in the centre; its outer size is not published: check that the plug fits |
| **Cable**: flat twin 14 AWG / 2 × 2.5 mm², **4 × 8 mm outside** | 2 × 1.1 m | [Adam Hall KLS 225 FLB](https://www.adamhall.com/shop/en/kls-225-flb-kls225flb) (4 × 8 mm ± 0.2; the maker now sells a successor) · [Southwire 14-2 zip](https://www.southwire.com/wire-cable/networking-audio-and-video/flat-speaker-wire-cl3/p/946146618) |
| **Capacitor** 47 µF, non-polarised, at least 63 V; protects the tweeter | 1 | [SoundImports](https://www.soundimports.eu/en/027-352.html) · [Mundorf E-Cap](https://www.audiophonics.fr/en/mundorf-ecap/mundorf-e-cap-ecap100-br100-raw-capacitor-100vdc-32vac-47f-p-4267.html) |
| **Faston receptacles** 2.8 mm and 30 cm of thin lead, for the tweeter | 2 | [RS 613-9817](https://uk.rs-online.com/web/p/products/6139817)† |
| **Magnets** Ø20 × 6 mm | 4 | [neodymium N42](https://www.supermagnete.de/eng/disc-magnets-neodymium/disc-magnet-20mm-6mm_S-20-06-N). Much weaker: [ferrite Ø20 × 5](https://www.supermagnete.de/eng/disc-magnets-ferrite/disc-magnet-20mm-5mm_FE-S-20-05) (no 6 mm one was found) |
| **Steel discs** Ø20 × 2 mm | 4 | [supermagnete PAS-20](https://www.supermagnete.de/eng/self-adhesive-metal-discs/metal-discs-self-adhesive-20mm_PAS-20) |
| **Gel pads**, oval 32 × 25 × 2 mm | 7 (14 for a pair) | [AliExpress, silicone drum-damper pads, 6 / 12 / 24 pieces](https://de.aliexpress.com/item/1005008231862037.html). **Choose blue** (32 × 25 mm in the seller's picture) or transparent (33 × 25); black and green are 34 × 26–27 and too big for the pockets (32.5 × 25.5). The seller gives no thickness: measure it. Between head and body it must be 2 mm, under the feet a little more does no harm. Otherwise cut them from [Sorbothane sheet 0.08" = 2.03 mm](https://www.dawkes.co.uk/musicmedic-sorbothane-254mm-strips/21032) (choose the 0.08" sheet). A [2.5 mm sheet](https://www.musicdirect.com/equipment/accessories/audioquest-sorbothane-6-x-6-self-stick-sheet-ea/) will do under the feet, but is too thick between head and body |
| **Rockwool**: Sonorock 035, 60 mm thick | a piece 20 × 30 cm | [Rockwool product page](https://www.rockwool.com/at/produkte/sonorock-035/) · [data sheet](https://www.rockwool.com/syssiteassets/rw-d/datenblatter/leichte-trennwand/db-sonorock-035-rockwool.pdf) |
| **Fleece to wrap the rockwool**: non-woven polypropylene landscaping fabric (Unkrautvlies, garden fleece), **50 g/m²** | 0.55 × 1.3 m | [Hornbach, Floordirekt 1.5 × 2.5 m](https://www.hornbach.de/p/floordirekt-unkrautvlies-ground-control-schwarz-verrottungsfester-unkrautschutz-rollenware-50-g-m-1-5-x-2-5-m/12344611/) · [Hornbach, 1.5 × 50 m](https://www.hornbach.de/p/unkrautvlies-1-5-x-50-m/6011756/) |
| **Light filling**: polyester fibre, about 6 denier | 180 g | [Monacor MDM-2](https://www.audiophonics.fr/en/absorbents/monacor-mdm-2-speaker-damping-polyester-130g-63x33x35cm-set-x2-p-1365.html): 130 g a pack, so 2 packs (3 for a pair). Its fibre size is not stated |
| **Thread**: braided nylon cord, **0.8 mm** (0.5–1.0) | 8 m; buy 15 | [Beadsmith 0.8 mm, about 15 m a spool](https://www.dickblick.com/products/beadsmith-chinese-knotting-nylon-cord/). To sew the fleece: [bonded nylon Tex 135, 0.4 mm](https://www.sailrite.com/Thread-Nylon-V-138-UV-Bonded-Beige-4oz-729-Yds) or any strong sewing thread |
| **Sealant**: neutral-cure (oxime) RTV silicone | about 7 ml | [Elring Dirko HT **grey**, 70 ml](https://www.akf-shop.de/en/Sealant-Dirko-HT-60-to-3150C-gray-70ml/10082035). Not the red one |
| **M3 heat-set inserts** 5.7 mm | 2 | [ruthex M3](https://www.3djake.com/ruthex/threaded-insert-m3-100-pieces) |
| **M4/M6 inserts** | 8 | [Inserts Direct, A2, 8 mm long](https://www.insertsdirect.com/product/thread-reducer-insert-stainless-m6-to-m4-452)†. This one has a plain M6 × 1.0 outside thread: cut the thread first with an M6 tap. Self-cutting M4/M6 inserts need no tap. Avoid those with a 6.5 mm outside |
| **M5 × 30 screws, M5 lock nuts** | 14 each | [Horst M5 × 30 A2](https://www.ehorst.de/en/Linsenschraube-ISO-7380-1-M-5x30-mm-Edelstahl-A2-1163333.html) · [lock nuts M5 A2](https://www.hornbach.at/p/sechskant-sicherungsmutter-selbstsichernd-reyher-din-985-m5-edelstahl-a2-100-stueck/10317052/). Standard parts: any screw shop has them, and the M4, M3 and washers too |
| Two-part epoxy, for the magnets only | a little | any |

**Optional, for purists only:** a Wi-Fi streamer and digital optical inputs instead of Bluetooth. Their parts are not in this table; they have [their own list](docs/wifi-lossless.md#parts).

SICA's data sheets and TinySine's drawing are linked or named, not copied here: they belong to their makers.

## Padding

**All padding is held by the printed hooks and by thread through the holes in those hooks**, in the cage behind the woofer too. Where there are no hooks there is no padding: the air passes the cage at its sides, and the lower half of the line stays empty. Full guide with cutting drawings: **[docs/padding.md](docs/padding.md)**.

| Where | Material | How much |
|---|---|---|
| **Cage**, directly behind the driver | Rockwool Sonorock 035, cut to shape, not squeezed, **completely wrapped in non-woven polypropylene landscaping fabric (Unkrautvlies / garden fleece, 50 g/m²)** | 1.1 L, in three parcels: together a cone, Ø195 in front, Ø15 behind, 100 mm deep |
| **Neck of the bulb**, the last 49 mm before the rear joint | polyester fibre, loose | 1.4 L, 18 g |
| **Rear cap, upper leg**: from the joint to the first hooks in the dome | polyester fibre, **packed dense**. It damps the line's peak near 270 Hz | 2.2 L, 82 g |
| **Rear cap, the rest** | polyester fibre, loose | 4.9 L, 66 g |
| **Run 3**, the first 44 mm below the rear joint | polyester fibre, loose | 1.1 L, 14 g |
| Round the magnet, beside the cage and between cage and neck, the rest of run 3, both lower bends, the tapered duct | **nothing** | – |

- **Why the fleece:** rockwool sheds sharp fibres. Loose ones would reach the voice coil and, through the mouth, the room. The fleece keeps them in and lets air through.
- **Which thread:** braided nylon, **0.8 mm thick**. The holes are 4.4 × 4.0 mm in the cage hooks and 6 × 5 mm in the fins, so the cord passes doubled, with a needle. Thinner than 0.5 mm it cuts into fleece and plastic; fishing line lets go at the knots.
- **How it holds in the cage:** the parcels are pushed onto the ten hooks until their points come out through the fleece. One thread then runs through the holes of all ten, in a star across the front.
- **How it holds in neck, cap and run 3:** the filling catches on the hooks of the fins; threads run from hole to hole across the pipe.

## Sealing

A transmission line with a leak loses bass and hisses. Full guide: **[docs/sealing.md](docs/sealing.md)**.

| Gap | Seal with | How |
|---|---|---|
| **Groove in the rear cap's face** (two rings, 3.0 wide × 1.5 deep, 609 mm each) | neutral-cure (oxime) RTV silicone, sold as *flange sealant* or *liquid gasket* | a bead 2–2.5 mm thick, unbroken, standing proud of the face; bolt up while wet; 24 h |
| **Round each speaker cable**, in the two pipes under the cap | the same silicone | push it up the pipe from below until it fills the 0.35 mm gap all round, then a collar round the cable |
| **Driver flange** | the same silicone | a bead about 1.5 mm thick into the seat's groove, the driver in at once while it is wet. No flat gasket: it would lift the driver, and the ring would rest on the screw heads |

**Do not use** silicone that smells of vinegar (acetoxy): it corrodes copper and solder. Do not use super glue (brittle, does not fill gaps). Epoxy is for the magnets only, because it never comes off again.

## Amplifier, crossover and Bluetooth

**One board does all three: the TinySine TSA7802B**, one per speaker.

| | |
|---|---|
| Amplifier | 2 × 50 W class D (TPA3116D2). One channel drives the woofer, the other the tweeter |
| Crossover | in the board's signal processor (Analog Devices **ADAU1701**). Crossover filters at 3 kHz, 24 dB per octave |
| Bluetooth | 5.1 with SBC, AAC, aptX and aptX Low Latency; two boards pair for stereo (TWS) |
| Other input | stereo 3.5 mm jack (line in) |
| Supply | 12–24 V DC; this design assumes 24 V |
| Size | 105 × 75 mm, holes 95 × 65 mm. The bay was first drawn for the larger four-channel version and keeps that shape; its pins and screw posts sit under this board's holes |

**The crossover must be programmed before the tweeter is connected.** As delivered, the board sends full bass to every output, which destroys a tweeter. The two ready-made programs, the wiring and the level setting are in **[docs/electronics.md](docs/electronics.md)**.

### Playing from an Android phone

- **Player:** [**Auxio**](https://github.com/OxygenCobalt/Auxio) (free, open source) plays FLAC and has ReplayGain, which keeps albums equally loud. Second choice: [**PixelPlayerOSS**](https://github.com/PixelPlayerHQ/PixelPlayerOSS), if you want an equaliser on the phone. Correcting the sound in the speaker's own processor is better.
- **Codec:** Android picks **aptX** by itself on most phones. Check for *HD audio: aptX* in the board's Bluetooth settings. Bluetooth compresses the music again, FLAC included.
- **Volume:** with a knob on the board, set the phone to 90–100 % and use the knob. Start with the knob at its lowest.
- **Films and games:** aptX Low Latency needs a USB-C transmitter that really has it, such as the Creative BT-W3. The BT-W5 does not.

Details, stereo pairing and antenna: [docs/electronics.md](docs/electronics.md#playing-from-an-android-phone).

### Option for purists: lossless over Wi-Fi

**Optional. Only for those who want a lossless source: the standard speaker does not need it.**

A WiiM Pro streamer receives the music over Wi-Fi and sends it through optical cables to both speakers. In each one a small optical module takes the place of the board's Bluetooth module. No Bluetooth compression, no analogue input.

| | |
|---|---|
| Extra cost | about 210 (CHF, EUR or USD) for a **pair**: 1 streamer, 2 modules, 1 splitter, 2 cables, 2 knobs |
| What changes | the module on the board, the input in the crossover program, one thin guard bar to cut out. No new prints |
| Bit-perfect | up to the speaker's optical input. There the module converts the music once to 16 bit / 48 kHz, digitally, for the processor. So CD quality is all it can use: high-resolution files bring nothing more |
| Bluetooth | still there, through the streamer: you switch in its app |
| Status | put together from makers' data, fit checked in the model, **not tried** |

Complete parts list, connections, fitting, settings and test: **[docs/wifi-lossless.md](docs/wifi-lossless.md)**.

### Traced driver data (FRD and ZMA)

SICA publishes curves but no data files, so they were read out of the data sheet's vector drawings:

| File | What it holds |
|---|---|
| [`Z004102_woofer_traced.frd`](analysis/sica_z004102/Z004102_woofer_traced.frd), [`Z004102_tweeter_traced.frd`](analysis/sica_z004102/Z004102_tweeter_traced.frd) | frequency response |
| [`Z004102_woofer_traced.zma`](analysis/sica_z004102/Z004102_woofer_traced.zma), [`Z004102_tweeter_traced.zma`](analysis/sica_z004102/Z004102_tweeter_traced.zma) | impedance |
| [`curves.json`](analysis/sica_z004102/curves.json) | all curves, SICA's own crossover included |

They load into [VituixCAD](https://kimmosaunisto.net/) and [REW](https://www.roomeqwizard.com/). **Levels are SICA's; the phase is calculated, not measured.** They describe the driver in SICA's 18-litre test box, not in this waveguide.

## How high to place it

**Put the top of the furniture or stand at 50–65 cm, ideally 60 cm.** The driver sits 48 cm above its base, and the ears of an adult in an armchair are about 1.00–1.17 m above the floor (1.08 m on average), so this brings the driver level with the ears.

![Placement](docs/images/placement.png)

- **Your own number:** sit down, have someone measure floor to ear, subtract 48 cm.
- **Turn each speaker half way towards you,** about 15°. It then points a little past your head on the outside, by about 27 cm for every metre of distance. No need to be exact: from pointing straight at you to 20° past you the sound is nearly the same ([why](docs/placement.md#angle-turn-and-tilt)).
- **Do not tilt it.** Height, turn and tilt all add to that one angle; upright is right at every height.
- **On the floor** it works too. The ears are then already 10–17° above the axis, so point it nearly at you: about 30 cm beside you. The sound will seem to come from low down.
- 0.5 m from any wall, with the mouth flush with the front edge of the furniture.

Table for other heights, and what the stand must carry: **[docs/placement.md](docs/placement.md)**.

## Calculations

Eight charts show what the simulation expects. **All of them are estimates; nothing has been measured yet.**

### How to read the charts

- **From left to right: low notes to high notes.** 40 Hz is about the lowest string of a bass guitar, 100 Hz a deep male voice, 1 kHz the middle of speech, 10 kHz the shine of cymbals.
- **From bottom to top: more.** In the sound charts the unit is the decibel: 1 dB is hardly audible, 3 dB is clearly audible, 10 dB sounds about twice as loud.
- **The line at 0 dB** (charts 1, 5 and 7) is the speaker's own midrange, the average from 600 to 1200 Hz. A perfectly even speaker would be a flat line there. +2 means "2 dB louder than the midrange", −10 means "10 dB quieter".
- **Blue, solid** is always the speaker as planned: this shape, this filling, crossover program 1. (Two charts differ. In chart 4 blue is the woofer and orange the tweeter. In chart 8 blue is your seat.)
- **Orange, dotted** is the same speaker with the effect of the filling worked out by a second method. Read the gap between blue and orange as the uncertainty. The blue one treats the fibres as rigid; the orange one uses Miki's formula of 1990. [Hornresp](docs/calculations.md#checked-with-two-other-programs), the usual program for such pipes, comes out close to the orange one.
- **Grey, dashed** is for comparison: no filters, no filling, the limit of what is possible, or an older calculation.
- **Program 1** is this project's own set of crossover filters, the one to start with. **Program 2** is the crossover that SICA, the driver's maker, designed for it, adapted to this speaker. Both run in the amplifier board's signal processor ([values](docs/electronics.md#two-crossover-programs)).

### Chart 1: how loud each bass note is

![Chart 1: bass](analysis/acoustic_tl_v2/a1_bass_response.png)

This is the woofer and the mouth of the pipe together, up to 1500 Hz, without the tweeter.

| Line | What it is |
|---|---|
| **Blue, solid:** with program 1 | what you should hear |
| **Orange, dotted:** filling worked out a second way | the same speaker, other method: the gap shows how sure the estimate is |
| **Grey, dashed:** no filters at all | the woofer in this speaker straight from an ordinary amplifier |

**What it says:** without filters the bass is 9 to 11 dB weaker than the midrange, because this driver, the narrow front and the waveguide all favour the midrange. Program 1 turns the midrange down until both are level. From about 48 Hz up everything then stays within about 2 dB of the midrange. Below that it falls away fast: 2–3 dB down at 45 Hz, 5–6 dB at 40 Hz, about 20 dB at 30 Hz. The mouth also works a little against the cone around 170 Hz; a small lift of 1.5 dB in the program fills that. The small dip near 400 Hz has the same cause. The stretch from 250 to 450 Hz is the least certain part of this chart, so check it by measurement.

### Chart 2: how far the cone moves

![Chart 2: cone travel](analysis/acoustic_tl_v2/a2_cone_travel.png)

How many millimetres the woofer's cone swings out and in from its middle position with the volume turned all the way up. Too far means distortion, and much too far means damage. SICA gives two marks: at 4.5 mm distortion reaches 10 %, at 8 mm the motor or the suspension has lost half its strength.

| Line | What it is |
|---|---|
| **Blue, solid:** program 1 | as planned: full volume, with the [level](docs/electronics.md#level-no-limiter-needed) set to 11 V |
| **Orange, dotted:** filling worked out a second way | the same, other method |
| **Grey, dashed:** level not set | program 1 with the amplifier's whole 15.5 V |
| **Yellow, dash-dot:** no program | the board without filters and without level, 15.5 V: never play loud like this |
| **Thin dark dashes, level** | SICA's two marks, 4.5 mm and 8 mm |

**What it says:** with program 1 and the level set, the cone travels 4.5 mm at most, with everything turned up. It comes that close to the 4.5 mm mark twice: near 37 Hz and near 55 Hz. The program is set that way on purpose: it uses what the cone has, and no more. So full volume ends just where the cone has had enough, and **no limiter is needed**. Without the level (grey) the amplifier would swing the cone 6.3 mm, and loud bass from 30 to 80 Hz would get dirty. Without the program (yellow) the deepest notes swing it past 8 mm: the high-pass at 33 Hz prevents that. Twice the filling gives 5.0 mm **at the tuning, 40–45 Hz**, because wool there robs the pipe of its grip on the cone; an empty pipe gives 7 mm **below the tuning, near 35 Hz**: never play loud without the filling. The dip near 45 Hz, easiest to see in yellow and grey, is the pipe at work: there it holds the cone back, and the mouth makes the sound instead (chart 7). That is why the bass boost of program 1 sits just there, at 40 Hz.

### Chart 3: the woofer's impedance

![Chart 3: impedance](analysis/acoustic_tl_v2/a3_impedance.png)

The electrical resistance the woofer shows at each note. You do not hear this. It is here because it can be measured at home with a simple adapter, and it shows **whether the right amount of filling is inside** ([how](docs/first-test.md)).

| Line | What it is |
|---|---|
| **Blue, solid:** filling as planned | what your measurement should look like |
| **Yellow, dash-dot:** too little filling | half the planned resistance to the air |
| **Green, dotted:** too much filling | twice the planned resistance |
| **Grey, dashed:** no filling | only the rockwool in the cage, the rest of the pipe empty |
| **Thin dark dashes, level, at 5.1 Ω** | the bare copper wire of the coil: no part of a curve can lie below it |

**What it says:** look at the left, near 30 Hz. A low, round hump of about 12 Ω is right. A taller one means too little filling, a plain slope without a hump means too much. A needle near 155 Hz means the filling is missing. The tall peak near 68 Hz belongs there and looks nearly the same in all four cases.

### Chart 4: the crossover filters

![Chart 4: filters](analysis/acoustic_tl_v2/a4_dsp_filters.png)

This is not sound. It is what the signal processor does to the music before it reaches each driver: 0 dB means "passed on unchanged", −10 dB "turned down by 10 dB".

| Line | What it is |
|---|---|
| **Blue, solid** | program 1, signal for the woofer |
| **Orange, solid** | program 1, signal for the tweeter |
| **Blue, dashed** | program 2, signal for the woofer |
| **Orange, dashed** | program 2, signal for the tweeter |
| **Thin dark dots** (two lines) | SICA's own crossover, made of coils and capacitors for a plain box: the starting point for program 2 |

**What it says,** from left to right along the blue line: steeply down below 33 Hz, to protect the cone; a small boost at 40 Hz, where the pipe helps; a slight lift at 170 Hz, where it works a little against the cone; a notch at 300 Hz against the pipe's own overtone; then about 5–10 dB down, because the midrange is too loud by nature, with a small hump near 1.8 kHz, where the woofer itself is weak; and out above 3 kHz, where the tweeter takes over. The two lines cross near 3 kHz: there both drivers get the same share of the signal. Program 2 sends less to the woofer between about 1 and 4 kHz and a little more to the tweeter.

**Why the dashed lines do not lie on the dots:** program 2 is a copy of SICA's crossover (within 0.4 dB over the range that matters) **plus** what this speaker needs on top:

| Added to SICA's crossover | Where | Why |
|---|---|---|
| woofer 4.5 to 5 dB down | from about 600 Hz up | this narrow front and the waveguide make the midrange louder than SICA's plain box does. Without this the bass would be about 5 dB too weak |
| woofer 7 dB down, a narrow notch | 300 Hz | the pipe's own overtone; SICA's box has no pipe |
| woofer: protection below 33 Hz, a small boost at 40 Hz and a slight lift at 170 Hz | bass | the same as in program 1 |
| tweeter 1 dB down | everywhere | the treble of program 2 is bright here; without this it would be brighter still |

### Chart 5: the whole speaker

![Chart 5: whole range](analysis/acoustic_tl_v2/a5_whole_range.png)

Woofer and tweeter together over the whole range of hearing, waveguide included. The closer to 0, the more even the sound.

| Line | What it is |
|---|---|
| **Blue, solid, thick:** program 1, 10–20° beside the axis | what you should hear at your seat, if the speakers are turned [as advised](docs/placement.md#angle-turn-and-tilt) |
| **Yellow, solid, thin:** program 1, exactly from the front | the same, if the speaker points straight at you |
| **Green, dash-dot:** program 2, 10–20° beside the axis | the second program at the same seat |
| **Thin dark dots:** SICA's crossover in SICA's test box | measured by SICA: the only line here that is not a simulation. It shows how even the maker's own version is |
| **Lower panel (5b):** program 1 at 10° beside the axis, woofer (blue) and tweeter (orange) apart; grey: the two together | where the two hand over. The dot marks where they are equally loud |

**What it says:** at your seat the blue line stays within about 2 dB of the midrange from 48 Hz to 5 kHz. So does the thin yellow line, with the speaker pointing straight at you: with a round waveguide it fell into a hole of more than 6 dB near 2.3 kHz; the petals and the curve that starts at the cone leave almost nothing of it. Program 2 is about as strong in the bass and 1 to 2 dB stronger in the treble. The small teeth above 5 kHz come from SICA's own curve of the tweeter.

**Where woofer and tweeter meet (5b):** both crossover filters are set to 3 kHz (chart 4), but at your seat the two are equally loud at 2.3 kHz. The filters set only the signal; what comes out also depends on the drivers and the waveguide. With the previous head the two met at 3.2 kHz. They meet lower now for two reasons: the tweeter no longer loses 2 to 6 dB between 2.3 and 3 kHz (chart 8, dotted line), and program 1's lift for the woofer moved from 3 kHz to 1.8 kHz to suit. Program 2's two meet at 2.1 kHz (2.0 kHz before).

### Chart 6: how loud it can play

![Chart 6: loudest level](analysis/acoustic_tl_v2/a6_loudest_level.png)

The loudest steady note one speaker can play without driving cone or amplifier too far, heard from 1 m away. Unlike charts 1 and 5 this is real loudness, not a comparison with the midrange. For orientation: conversation is about 60 dB, a lawnmower about 90.

| Line | What it is |
|---|---|
| **Blue, solid:** program 1 | as planned: full volume, with the level set to 11 V |
| **Orange, dotted:** filling worked out a second way | the same, other method |
| **Grey, dashed:** the most possible | each note alone, pushed until the cone reaches 4.5 mm or the amplifier 15.5 V. No filter can get more clean sound out of this driver in this pipe (the higher of the two ways to work out the filling) |

**What it says:** about 94–96 dB from 50 to 120 Hz, 92 dB at 45 Hz, 89 dB at 40 Hz, 74 dB at 30 Hz. Between 40 and 70 Hz blue lies only 0.4 to 1.6 dB below grey: there the speaker already gives nearly all the clean bass it has. Above 80 Hz 3 to 5 dB are left over. They stay unused on purpose: the whole range is held at the same level, so the sound keeps its balance up to full volume. A second speaker adds 3 to 6 dB, and sitting further away than 1 m takes away about as much or a little more. (SICA's 91 dB and 120 W look like more: [why this is less](docs/calculations.md#sensitivity-why-85-db-when-sica-says-91).)

### Chart 7: who makes the bass, cone or pipe

![Chart 7: cone and mouth](analysis/acoustic_tl_v2/a7_cone_and_mouth.png)

The front of the cone and the mouth of the pipe both make sound. Here they are apart, with program 1.

| Line | What it is |
|---|---|
| **Yellow, dash-dot:** the front of the cone alone | the sound if you could not hear the mouth |
| **Green, dashed:** the mouth of the pipe alone | the sound that comes out at the bottom, just above the surface the speaker stands on |
| **Blue, solid:** both together | what you hear: the blue line of chart 1 |

**What it says:** below about 67 Hz the mouth is louder than the cone, at 45 Hz by 9 dB. That is the purpose of a transmission line. Two sounds do not simply add up, though. Where blue lies **above** both others (about 40 to 145 Hz) they push together. Where blue lies **below** the yellow line (about 145 to 255 Hz) the mouth works against the cone. Below 40 Hz, where blue lies below the green line, the cone works against the mouth. The filling in the pipe is there to keep the mouth quiet above 100 Hz.

### Chart 8: what the waveguide does

![Chart 8: waveguide](analysis/waveguide/w1_rim_and_beam.png)

The difference the waveguide with its petals makes, compared with the same driver in SICA's plain test box. 0 means "no change". Left the woofer, right the tweeter. This is before any filter; the programs already take it into account.

| Line | What it is |
|---|---|
| **Blue, solid, thick:** 15° beside the axis | where you should sit |
| **Yellow, solid:** exactly from the front | the speaker points straight at you |
| **Green, solid:** 30° beside the axis | further to the side than advised |
| **Dark, dotted:** the previous head (until 17 Dec 2026), exactly from the front | the head before this one: petals already, but the earlier, deeper curve. Shown so you can see what the present curve changed |
| **Grey, dashed:** an older head with a round edge, exactly from the front | an earlier version of this head. It is shown only to explain why the edge now has petals |

**What it says:**

- **Woofer, at your seat (blue):** the waveguide makes it 1.5 to 2.3 dB louder from about 450 Hz to 1.3 kHz. The crossover takes this off again.
- **Woofer, the dip near 2.3 kHz:** from the front, an older head with a round edge cut 14 dB out of the woofer there (grey). The previous head's petals reduced the dip to 5 dB (dotted). The present head's curve starts right at the cone and leaves about 1 dB, from the front (yellow) and at your seat (blue).
- **Tweeter:** from the front, the previous head took 2 to 6 dB from it between 2.3 and 3 kHz, most at 2.8 kHz (dotted). The present head takes at most 1.6 dB there. From 3 to 4 kHz the tweeter is 1.5 to 2.8 dB weaker at every angle up to 30°.
- **Far to the side (green):** the woofer loses its upper notes.
- **With the filters**, woofer and tweeter together stay within about 2 dB either way ([chart 5](#chart-5-the-whole-speaker)).

### More

Method, assumptions, weak points and all results: **[docs/calculations.md](docs/calculations.md)**. Numbers: [`acoustic_summary.json`](analysis/acoustic_tl_v2/acoustic_summary.json) (acoustics), [`tl_v2_report.json`](tl_v2_report.json) (geometry), [`padding.json`](analysis/padding/padding.json), [`placement.json`](analysis/placement/placement.json).

## Open points

1. Nothing has been printed, assembled or measured.
2. How firmly the protector holds is calculated, not measured: the magnet test piece shows it before the head is printed ([how](docs/assembly.md#driver-protector-and-magnets)).
3. The padding's cutting pattern is worked out from the model and has not been tried.
4. The peak near 270 Hz and the trough at 1.3–2 kHz are corrected by filling and filters **on paper only**. The waveguide's share is computed, with the driver's sideways spread as SICA measured it, and is uncertain by 1–3 dB around 2–3 kHz. Measure both places and adjust ([first test](docs/first-test.md)).
5. The delay between woofer and tweeter can only be set by measurement.
6. The outer size of the board's power jack, which side each board plays in stereo pairing, and the parts' heights on the board (taken from the data sheet's drawing and photos) have to be checked on the real board: the bay leaves room for parts up to 30 mm above its top face ([step 12](docs/assembly.md#steps)).
7. The ring and the first part of the waveguide follow the driver's frame and cone, whose numbers were read off a photograph. **Measure your driver and rebuild the model before you print the head or the ring** ([how](docs/assembly.md#measure-the-driver-first)).

If you build one, please open an issue with what you found, above all if something does not fit.

## Rebuild the model

The whole speaker comes out of one script. With [Blender 5.3](https://www.blender.org/download/) and Python 3 (`numpy`, `scipy`, `matplotlib`):

```bash
blender -b --factory-startup --python build_tl_v2.py            # builds tl_v2.blend and tl_v2_report.json, about 6 minutes
blender -b tl_v2.blend --python analysis/audit_tl_v2.py         # checks the air path, adds its results to the report
blender -b tl_v2.blend --python analysis/print_check.py         # overhangs and bed fit
blender -b tl_v2.blend --python analysis/export_stl.py          # print_tl_v2/
blender -b tl_v2.blend --python analysis/export_seat_test.py    # print_tl_v2/TL2_SeatTest.stl
blender -b tl_v2.blend --python analysis/export_ornament_test.py  # print_tl_v2/TL2_OrnamentTest.stl
blender -b tl_v2.blend --python analysis/export_assembly.py     # assembly_tl_v2/
blender -b tl_v2.blend --python analysis/wifi_fit.py            # only for the Wi-Fi option: does the optical module fit the bay
blender -b tl_v2.blend --python analysis/section_outline.py     # input for the next three
python analysis/padding.py                                      # padding amounts, cutting pattern, threads
python analysis/placement.py                                    # height table and drawing
python analysis/bulb_airflow.py                                 # how freely the air passes the cage
python analysis/waveguide_gain.py                               # what the waveguide adds, at each angle
python analysis/tl_v2_acoustic.py                               # acoustic estimate and crossover programs
python analysis/check_hornresp.py                               # compares it with Hornresp's results
blender -b tl_v2.blend --python analysis/render_readme.py       # the pictures in docs/images/
blender -b tl_v2.blend --python analysis/audit_shape.py         # shape check, pictures 30-32
blender -b tl_v2.blend --python analysis/render_rib_slices.py   # pictures 24-25
blender -b tl_v2.blend --python analysis/render_wool.py         # pictures 26-28 and 37-39
```

Two slower steps are needed only if you change the head's shape or the driver: `analysis/waveguide_bem.py` (boundary-element simulation of the head, some hours, own Python environment) and `analysis/sica_polar.py` (reads SICA's data sheet). Their results are included.

Rebuilt from a clean copy on 13 December 2026, the model gave the same report values and byte-identical print files.

The cable's size is set by `CABLE_LOBE_D` and `CABLE_PITCH` in `build_tl_v2.py`: change them and rebuild **before** printing the rear cap if your cable is not 4 × 8 mm.

**The ornament** is drawn in `ornament.py`. In `build_tl_v2.py`, the line `ORNAMENT` lists its three pieces, `stripe,ring,name`: leave out what you do not want. For another name, run `python analysis/ornament_letters.py YOURNAME` (needs `fonttools` and `shapely`) and rebuild. The build stops if a letter's lines are too thin to engrave. The name is always fitted to a width of 51 mm, so four to six letters look best.

## Licence

- Design, 3D files, drawings and texts: [CC BY-SA 4.0](LICENSE-DESIGN.txt)
- Scripts: [MIT](LICENSE)

Product names belong to their owners. This project has no connection with SICA, TinySine or any shop linked here.

**Safety:** this is a hobby design without any certification. The speaker weighs about 10 kg and stands tall: secure it on furniture if children are around. Wear gloves, glasses and a dust mask when cutting rockwool.
