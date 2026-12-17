# Calculations

> Everything here is an **estimate**. Nothing has been measured on a real speaker.

| What | Script | Result |
|---|---|---|
| Geometry: line length, 74 cross-sections, walls, masses | [`build_tl_v2.py`](../build_tl_v2.py), [`analysis/audit_tl_v2.py`](../analysis/audit_tl_v2.py) | [`tl_v2_report.json`](../tl_v2_report.json) |
| Leaks, thin and thick places | [`analysis/audit_shape.py`](../analysis/audit_shape.py) | [`tl_v2_shape_audit.json`](../tl_v2_shape_audit.json) |
| Overhangs, bed fit, footing while printing | [`analysis/print_check.py`](../analysis/print_check.py) | [`tl_v2_print_check.json`](../tl_v2_print_check.json) |
| Supports and filament, from a real slicer | PrusaSlicer, [`analysis/gcode_stats.py`](../analysis/gcode_stats.py) | [`analysis/slicer_check/`](../analysis/slicer_check) |
| Choosing the line: length, taper, filling | [`analysis/tl_model.py`](../analysis/tl_model.py), [`tl_bulb.py`](../analysis/tl_bulb.py), [`tl_taper_req.py`](../analysis/tl_taper_req.py) | below |
| The built line, the crossover programs | [`analysis/tl_v2_acoustic.py`](../analysis/tl_v2_acoustic.py) | [`acoustic_summary.json`](../analysis/acoustic_tl_v2/acoustic_summary.json), seven charts |
| SICA's curves as numbers, FRD and ZMA | [`analysis/sica_trace.py`](../analysis/sica_trace.py) (needs SICA's PDF, not included) | [`analysis/sica_z004102/`](../analysis/sica_z004102) |
| SICA's sideways spread (directivity) as numbers | [`analysis/sica_polar.py`](../analysis/sica_polar.py) (needs SICA's PDF) | [`polar.json`](../analysis/sica_z004102/polar.json) |
| What the waveguide and its edge change, for both drivers | [`analysis/waveguide_bem.py`](../analysis/waveguide_bem.py), [`analysis/waveguide_gain.py`](../analysis/waveguide_gain.py) | [`gain.json`](../analysis/waveguide/gain.json), [below](#the-waveguide) |
| Second opinion on the line: Hornresp | [`analysis/check_hornresp.py`](../analysis/check_hornresp.py) | [the speaker as Hornresp file, results, chart](../analysis/hornresp), [below](#checked-with-two-other-programs) |
| Third opinion on the line: os-lem | [`analysis/check_os_lem.py`](../analysis/check_os_lem.py) | [`os_lem_check.json`](../analysis/acoustic_tl_v2/os_lem_check.json), [below](#checked-with-two-other-programs) |
| Padding and threads | [`analysis/padding.py`](../analysis/padding.py) | [`padding.json`](../analysis/padding/padding.json), [guide](padding.md) |
| Air past the cage | [`analysis/bulb_airflow.py`](../analysis/bulb_airflow.py) | [`airflow.json`](../analysis/padding/airflow.json), [below](#air-past-the-cage) |
| Height of the stand, turn | [`analysis/placement.py`](../analysis/placement.py) | [`placement.json`](../analysis/placement/placement.json), [guide](placement.md) |

**About the weight.** [`tl_v2_report.json`](../tl_v2_report.json) says 16.3 kg because it counts the plastic as solid (only the space behind the petals at 25 %). Sliced with the recommended settings the plastic weighed 8.4 kg, with the head of 13 December. The new head and the ring add about 0.1 kg (from the model, not sliced), so about 8.5 kg; with a 1.7 kg driver, screws, board and filling that makes about 10.9 kg. The centre of gravity is then about 34 cm above the floor and well inside the four pads, and the speaker tips sideways at about 16°.

> **The eight charts are explained line by line in the [README](../README.md#how-to-read-the-charts).**

## How the acoustic model works

- A one-dimensional transfer-matrix model, the kind Hornresp uses, written in Python so that it can be fed with the 74 cross-sections measured in the 3D model.
- Driver data from SICA's sheet: Re 5.1 Ω, Bl 7.21 Tm, Mms 13.1 g, Cms 745 µm/N, Qms 6.09, Sd 122.7 cm², fs 50.8 Hz, Xmax ±4.5 mm.
- The voice coil follows SICA's measured impedance (the traced ZMA). The single value on the sheet, 0.44 mH, gives 5.5 Ω at 1 kHz where SICA measured 7.6 Ω.
- **Check:** put into SICA's 18-litre test box, these data give SICA's measured response (the traced FRD) within about 1 dB from 60 to 1250 Hz.
- The cage counts as the small resistance found [below](#air-past-the-cage), the filling as 500 Pa·s/m² from 0.27 to 0.32 m along the line (neck of the bulb), 4 000 from there to 0.41 m (start of the rear cap) and 500 from there to 0.65 m (rest of the cap and start of run 3). It is computed two ways (rigid frame; Miki 1990). The truth probably lies between them.
- Full volume is 11 V, about 15 W into 8 Ω: the fixed [level](electronics.md#level-no-limiter-needed) in the board's program. The amplifier itself gives 15.5 V, 30 W, cleanly from a 24 V supply.
- Cone travel is always the peak value, each way from the middle, as in SICA's Xmax.
- Free-standing. What the narrow front and the waveguide do to the level at each frequency comes from the [simulation of the head](#the-waveguide).
- Above 600 Hz the woofer is SICA's published curve plus the waveguide's share; below 350 Hz it is the model; blended in between. The tweeter is SICA's curve plus the waveguide's share.

## The line, and how forgiving it is

| Change | Effect |
|---|---|
| Length ± 0.10 m | cone travel ± 0.4 mm, level −1.5 to +1.2 dB |
| Mouth a fifth smaller to a quarter larger in area | cone travel +0.25 to −0.24 mm, level within 0.8 dB (1 dB at 40 Hz) |
| The whole lower half of the pipe ± 10 % in area | cone travel ± 0.15 mm, level ± 0.5 dB |
| Longer than 1.50 m | the first dip of the unfilled line moves down towards the bass: 178 Hz at 1.40 m, 166 Hz as built, 156 Hz at 1.60 m, 148 Hz at 1.70 m |
| The mouth's sound travels 3 cm more to 3 cm less than the cone's (1 m in front; at the seat) instead of the 9 cm used in all charts | 0.3 to 1.2 dB more from 30 to 150 Hz, 1 to 2 dB less near 250 Hz, 1 to 2.5 dB more near 400 Hz |

Small errors in print or assembly do no harm. A large change of the taper does matter: it moves the tuning, as the next part shows.

## Tuning

The line with no light filling has its lowest impedance, and the cone its least travel, at **43 Hz** (`rigid_0_percent` in the summary). With the filling in, the dip is at 43–46 Hz and shallow.

A plain straight pipe closed at one end and 1.5 m long would sit higher: 343 ÷ (4 × 1.5) = 57 Hz. This one is lower because it starts wide (the bulb) and ends narrower (the mouth), as with a bottle and its neck. Nothing of this has been measured; the impedance test will show the real figure.

**What the gentler taper changed.** Version 2 narrowed to 79 cm² and was tuned to 38 Hz. The loudest clean level at 1 m, each note by itself, pushed until the cone reaches 4.5 mm or the amplifier 15.5 V:

| | 30 Hz | 35 | 40 | 45 | 50 | 60 | 80 | 100 |
|---|---|---|---|---|---|---|---|---|
| Version 2, mouth 79 cm², 38 Hz | 79.9 dB | 87.7 | 92.7 | 93.4 | 93.3 | 94.1 | 97.2 | 99.1 |
| **This one, mouth 155 cm², 43 Hz** | **76.3 dB** | **82.9** | **88.9** | **93.5** | **95.4** | **96.3** | **98.5** | **100.2** |

1 to 2 dB more from 50 Hz up, where music has most of its bass; the same at 45 Hz; 2 to 4 dB less at 40 Hz and 4 to 5 dB less at 30 to 35 Hz. For the same sound the air in the mouth also moves only half as fast.

## Checked with two other programs

**[Hornresp](http://www.hornresp.net/)**, the usual program for transmission lines, was given this speaker and worked out sound level, ohms and cone travel itself, **with its own way of treating the filling**. ([The files](../analysis/hornresp) open in Hornresp, so you can try other lengths, areas and fillings.)

![Sound level and impedance from Hornresp and from this project](../analysis/hornresp/hornresp_chart.png)

- **Wide grey band:** Hornresp, filling as planned.
- **Blue, solid, and orange, dotted:** this project with the same filling, worked out the two ways used in all charts.
- **Grey, dashed:** Hornresp with an empty pipe. The spikes are what the filling is there to remove.

| Filling | Difference in sound level, 30–250 Hz, on average (largest) | Largest cone travel with program 1 at full volume (11 V): Hornresp | this project |
|---|---|---|---|
| none | 0.2 dB (0.3 dB), up to 120 Hz | 6.9 mm | 6.9 mm |
| half as planned | blue 0.9 dB (3.1 dB), orange 0.4 dB (1.3 dB) | 4.5 mm | 4.5–4.9 mm |
| **as planned** | **blue 0.8 dB (2.3 dB), orange 0.4 dB (0.8 dB)** | **4.6 mm** | **4.6 mm** |
| twice as planned | blue 0.7 dB (1.6 dB), orange 0.3 dB (0.6 dB) | 5.3 mm | 5.1–5.2 mm |

**Where the filling moves the cone more, and where less** (Hornresp, program 1 at full volume, mm):

| Filling | 30 Hz | 36 Hz | 43 Hz, the tuning | 50 Hz | 60 Hz |
|---|---|---|---|---|---|
| none | 5.5 | 6.9 | 0.7 | 4.2 | 4.4 |
| half as planned | 3.9 | 4.3 | 3.6 | 4.4 | 4.3 |
| **as planned** | 3.4 | 4.4 | 4.5 | 4.6 | 4.3 |
| twice as planned | 3.3 | 4.8 | 5.3 | 4.9 | 4.3 |

At the tuning an empty pipe holds the cone almost still; the more filling, the weaker that grip. Below the tuning it is the other way round: the empty pipe lets the cone swing, and any filling calms it. From about 55 Hz up the filling makes no difference. The planned amount is the compromise between the two.

Hornresp comes out close to the orange line. Where blue and orange part, below 50 Hz and at 220–300 Hz, the orange one is therefore the better guess. With the filling as planned all three put the cone close to SICA's 4.5 mm at full volume. The empty pipe is tuned to about 43 Hz in both programs.

**[os-lem](https://github.com/vladimir42000/os-lem)**, an independent open-source simulator, gives 43.6 Hz for the empty line, this one 43.7 Hz; the other peaks and dips of the ohms up to 400 Hz agree within 2 %. It knows only a fixed loss, not a fibre filling, so for the filled line its solver was given the two formulas used here, section by section. Level then agrees within about 0.5 dB, cone travel within 0.05 mm (4.59 and 4.61 mm there, 4.57 mm both ways here).

All these comparisons use the coil as a plain 0.44 mH, which is what both programs were given. With SICA's measured coil the cone travels a little less, the 4.4 to 4.5 mm given [below](#what-to-expect).

**What this proves and what it does not.** The pipe's arithmetic is right, and the treatment of the filling is in line with the usual program. It does not prove that the planned amount of filling has the planned resistance: that number was the same in all three. Only the [impedance measurement](first-test.md) shows it. The waveguide, the tweeter and the crossover are in neither check.

## Air past the cage

The rockwool sits in the middle of the bulb and the air goes round it. The free way round it, through the cage's bars, is about 220 cm², 0.9 times the pipe and 1.4 times the mouth. Solved as slow air flow in and around a porous body, on a 1.5 mm grid:

| Arrangement | Added resistance at 50 Hz | Cone travel at full volume (11 V) |
|---|---|---|
| **As designed: wool on the hooks, sides open** | **118 Pa·s/m³, very little** | **4.5 mm** |
| For comparison: cage packed up to its rim | about 2 300 Pa·s/m³ | about 4.4 mm |
| For comparison: cage and the space round the magnet packed full | about 12 500 Pa·s/m³ | about 4.1 mm |

(Travel by the first of the two filling models; the second gives the same within 0.1 mm.) So the wool does not brake the cone. What keeps the travel in bounds is the line around its tuning, the 33 Hz high-pass below it, and the fixed level of 11 V ([no limiter needed](electronics.md#level-no-limiter-needed)).

*An earlier version of this page assumed 29 000 Pa·s/m³ and drew the wrong conclusion from it.*

**Where filling helps in the bass.** A test amount of filling was moved along the empty line. Between 0.32 and 0.65 m (the rear cap and the start of run 3) it takes about 12 dB off the mouth's output between 150 and 250 Hz, where it works against the cone, and 7 dB at 40 Hz. Between 0.95 and 1.2 m it costs 9 dB at 40 Hz and takes off only 2 dB higher up. That is why the lower half stays empty.

**Weight of the filling.** Pelegrinis, Horoshenkov and Burnett (2015): flow resistivity σ ≈ 1.736·10⁻⁹ · ρ² / d², with fibre diameter d ≈ 10.1 µm · √denier. For 6 denier that makes 38 g/L in the dense part (4 000 Pa·s/m²) and 13 g/L in the loose part (500). Validated at 23–40 g/L, so the loose part is a stretch.

## The 270 Hz peak

The line has an overtone near 270 Hz. There the mouth plays in step with the cone, and near 400 Hz against it. Two remedies work together:

1. **Filling:** the start of the rear cap is packed dense. That is where the air moves most at this overtone and least in the deep bass.
2. **Filter:** −7 dB at 300 Hz in the woofer's program. It also levels the small rise that the 450 Hz shelf makes beside itself.

| Estimate with program 1, against the midrange | Highest, 230–330 Hz | Lowest, 340–470 Hz |
|---|---|---|
| filling spread evenly, no 300 Hz filter | +6.6 to +7.5 dB | +0.2 to −1.6 dB |
| dense start, no filter | +6.2 to +6.5 dB | +0.5 to −0.2 dB |
| filling spread evenly, with filter | +1.7 to +2.1 dB | −1.4 to −3.0 dB |
| **as designed: dense start and filter** | **+0.8 to +1.8 dB** | **−1.1 to −1.6 dB** |

The two figures are the two models of the filling. The filter does most of the work on the peak; the dense start takes off about 1 dB and keeps the dip near 400 Hz shallow. A filter mends a dip badly, because cone and mouth cancel each other there.

## The shallow dip around 170 Hz

Between about 145 and 255 Hz the mouth works a little against the cone, and the bass sank by up to 1.8 dB there. A lift of +1.5 dB at 170 Hz fills it. From 100 to 250 Hz the estimate is then 0.6 dB off on average instead of 0.95 dB, with both models of the filling and with Hornresp's. Filling it with a filter is fine here, because the mouth is about 10 dB quieter than the cone: it takes a little away and does not cancel. The amplifier has the power to spare at these notes, so it costs no loudness. More than 1.5 dB would lift 250 Hz too much.

A real room makes dips of its own in this range, often deeper ones, through floor and walls. This filter is not for those ([first test](first-test.md)).

## The trough at 1.3–2 kHz

It has two causes: SICA's woofer itself is 1–2 dB weaker around 1.5 kHz, and the crossover's low-pass already takes some level away. The echo from the waveguide's edge, which used to take away a little more near 2.3 kHz, is almost gone since the curve starts at the cone ([the waveguide](#the-waveguide)). A filter of +4 dB at 1.8 kHz fills the trough. From 200 Hz to 5 kHz the estimate then stays between −2.1 and +1.7 dB at 15° beside the axis, between −2.3 and +1.3 dB at 20°, and between −1.9 and +2.2 dB straight in front. With the round edge of an earlier version there was a hole of more than 6 dB straight in front, which no filter can fill: more level there only makes a louder echo.

## What to expect

With the planned filling, program 1, and a seat 10–20° beside the axis:

| | Estimate |
|---|---|
| Bare woofer, sensitivity | 91 dB at 2.83 V, 1 m, the same as SICA's figure |
| Whole speaker with program 1 | about 85 dB at 2.83 V, 1 m ([why](#sensitivity-why-85-db-when-sica-says-91)) |
| Bass with program 1, free-standing | within about 2 dB of the midrange from 48 to 200 Hz; −2 to −3 dB at 45 Hz; −5 to −6 dB at 40 Hz; −11 to −12 dB at 35 Hz; −19 to −21 dB at 30 Hz |
| Bass without any program | 9–12 dB below the midrange from 50 to 200 Hz |
| 200 Hz to 5 kHz | within about ± 2 dB |
| Treble, 5–16 kHz | within about −2 and +3 dB; the teeth are the tweeter's own |
| Loudest clean level | about 95 dB at 1 m from 50 Hz up, 92 dB at 45 Hz, 89 dB at 40 Hz, at full volume (11 V) |
| Cone travel | 4.4 to 4.5 mm at full volume, near 37 Hz and near 55 Hz; 6.3 mm with the amplifier's whole 15.5 V. SICA's marks are 4.5 mm (10 % distortion) and 8 mm |
| Air speed in the mouth | 2.4–2.6 m/s at its peak, at full volume; noise starts near 10 m/s |
| Delay of the bass | 23–27 ms at 35–45 Hz, 20 ms at 50 Hz, 13 ms at 60 Hz, 4 ms at 100 Hz |
| Woofer impedance | lowest 6.1 Ω near 310 Hz; dip at 43–46 Hz between a low hump near 30 Hz and a tall peak near 68 Hz |
| Crossover, equally loud | near 2.3 kHz (program 2: 2.1 kHz); the filters cross at 3 kHz |

## Sensitivity: why 85 dB when SICA says 91

**The bare woofer is the same in both: 91 dB.** SICA calculates its figure from the driver's data (footnote 3 on the data sheet), and so does this page. The 85 dB are the finished speaker, after the crossover. SICA's own crossover in SICA's own box costs nearly as much: the curve they measured sits at 86–87 dB.

| At 2.83 V and 1 m | Bass, 60–200 Hz | Midrange, 600–1200 Hz |
|---|---|---|
| SICA's woofer in SICA's test box, no crossover (measured by SICA) | 87.3 dB | 92.1 dB |
| This speaker, no filters | 84.8 dB | 94.2 dB |
| What program 1 adds or takes away | +1.0 dB | −8.9 dB |
| **This speaker with program 1** | **85.8 dB** | **85.2 dB** |
| SICA's crossover in SICA's test box (measured by SICA) | 87.0 dB | 86.5 dB |

Where the 6 dB go:

1. **A box is not a wall.** The 91 dB hold for a driver in an endless wall. Around a free-standing box the low notes also run off to the back, and 4 to 5 dB of bass are lost in front. SICA's own curve shows the same: 87 dB in the bass.
2. **The front lifts the midrange,** and the waveguide lifts it further, to 94 dB.
3. **The two must be made equal.** The bass cannot be raised by 9 dB, because the cone would leave its limit. So the filters turn the midrange down to the bass.

Also worth knowing: SICA's "1 W" means 2.83 V, which is 1 W into 8 Ω. The coil has 5.1 Ω, so it really draws about 1.6 W. At exactly 1 W the woofer gives 89 dB.

**The loudest level** follows from this: 86 dB in the bass, plus 12 dB for 11 V, less 2.4 dB of headroom for the bass boost, makes about 95 dB. The amplifier could give 3 dB more and SICA's 120 W 9 dB more, but below about 70 Hz the cone is close to its limit already, and the [fixed level](electronics.md#level-no-limiter-needed) holds the rest of the range down with it.

## The waveguide

Simulated with the boundary-element method ([bempp-cl](https://github.com/bempp/bempp-cl)): the head as it is printed, with the ring round the driver, petals, ribs and bulb, against a plain box like SICA's. The program was first checked on a sphere, where the exact answer is known (within 0.3 %), and the simulated shape against the print files of head and ring (the front agrees within 0.05 mm).

**Why petals.** Part of the sound runs along the waveguide to its edge, and the edge sends it out again a little later, like an echo. If the edge is round, every point of it is equally far from the driver. Straight in front all echoes then arrive together, and near 2.3 kHz they cancel the woofer. With four petals the edge lies 160 to 240 mm away: the echoes arrive one after the other and no longer cancel anything completely. The edge is also bent back, which makes each echo weaker.

**Why one curve from the cone.** On the earlier curve the sound first crossed the flat ring of the driver's frame, 13 mm wide, and then met a corner. Now the waveguide begins at the frame's edge, in line with the cone and at the cone's own angle, and follows one curve, an exponential spiral ([`es_profile.py`](../es_profile.py)), out to the petal tips, where it runs out flat. A separate ring over the frame carries the first part of the curve and hides the driver's screws. The new curve is shallower: the tips stand 40 mm in front of the driver instead of 64 mm.

Three heads through program 1, straight in front against the seat at 15–20°, from 1.2 to 3.6 kHz:

| Waveguide | Deepest dip straight in front | Same, from best to worst case | Dip 10° beside the axis | Unevenness from 0 to 20° (root mean square) |
|---|---|---|---|---|
| Round edge, Ø410 (earlier version) | −6.5 dB | −0.9 to −13.1 dB | −3.2 dB | 2.4 dB |
| Four petals, on the earlier curve from the frame | −1.4 dB | +1.2 to −3.7 dB | −0.8 dB | 1.0 dB |
| **Four petals, on one curve from the cone (printed)** | **−0.1 dB** | **+0.1 to −0.7 dB** | **0.0 dB** | **0.3 dB** |

**Best and worst case** come from the driver. Nobody has measured how the parts of this cone move against each other above 2 kHz, so it was described in eight ways: in two likely test boxes, once as one stiff piece and three times as seven rings fitted until their sound was as narrow as [SICA measured it](../analysis/sica_z004102/polar.json). The fit is within 0.5 dB for the tweeter, and for the woofer within about 1 dB up to 2 kHz and 1.5 to 3 dB above. The stiff piece sends up to 7 dB too much to the sides above 2.5 kHz; it is the pessimistic end. Cone, dust cap and surround have the shape in SICA's drawing. All figures on this page are the mean of the eight.

**At the seat itself** all three are about equally even. What the petals and the curve bring is freedom: the sound hardly changes from straight in front to 20° beside the axis, so a second listener and a speaker that is not turned exactly do no harm.

![What the waveguide changes](../analysis/waveguide/w1_rim_and_beam.png)

[What each line means](../README.md#chart-8-what-the-waveguide-does).

| Added by the head, dB | 250 Hz | 450 Hz | 550 Hz | 950 Hz | 1.5 kHz | 2.3 kHz | 2.8 kHz | 3 kHz | 4 kHz |
|---|---|---|---|---|---|---|---|---|---|
| **Woofer**, on the axis | −0.1 | +1.8 | +2.5 | +2.6 | +1.1 | −0.6 | 0.0 | +0.5 | +0.5 |
| 15° | −0.2 | +1.5 | +2.1 | +2.1 | +0.8 | −0.7 | −1.1 | −0.8 | −1.6 |
| 20° | −0.3 | +1.3 | +1.9 | +1.6 | +0.5 | −0.8 | −1.9 | −1.8 | −3.2 |
| 30° | −0.5 | +0.8 | +1.2 | +0.5 | −0.2 | −1.4 | −4.0 | −4.5 | −8.6 |
| **Tweeter**, on the axis |  |  |  |  | +1.5 | +0.2 | −0.8 | −1.6 | −2.1 |
| 15° |  |  |  |  | +0.9 | +0.1 | −1.2 | −1.9 | −1.8 |
| 20° |  |  |  |  | +0.5 | −0.1 | −1.5 | −2.0 | −1.8 |
| 30° |  |  |  |  | −0.7 | −0.9 | −2.2 | −2.5 | −2.2 |

All values are against SICA's curve on the axis, so they hold the driver's own narrowing as well. Upwards and diagonally the results are the same as to the side, within 0.5 dB up to 20°.

- **The waveguide lifts the woofer** by 1.5 to 2.5 dB between 450 Hz and 1.2 kHz, about 1 dB less than the earlier, deeper curve. The crossover program takes that off again.
- **Almost nothing is left of the edge's echo:** straight in front the woofer loses 0.6 dB near 2.3 kHz and the tweeter 0.8 dB near 2.8 kHz. On the earlier curve it was about 5 and 6 dB.
- **The tweeter** is about 2 dB weaker from 3 to 4 kHz at every angle up to 30°. The crossover estimate includes this.
- **Above 4 kHz** the edge gets hardly any sound, and only SICA's measured beam was used.

## Weak points

- One-dimensional: bends count as straight pipe.
- The filling's resistance to the air is calculated from its weight and fibre size, not measured, and the fleece is not in it at all.
- 250–450 Hz is the least certain part of the bass: the line's overtones are least damped there, and model and SICA's curve are joined there. The 300 Hz filter must be set by measurement.
- The waveguide: the body under it was left out, and how the parts of the cone move against each other is not known. The eight descriptions of the driver differ by up to 2.5 dB for the woofer straight in front and by up to 2 dB at the seat. For the tweeter they differ by more below 3 kHz, but there the crossover has already turned it down.
- What the rockwool does above the bass has not been calculated.
- SICA's two data-sheet pages differ by 4–6 dB on the tweeter at 1.5–2.5 kHz. Both versions were carried through.
- The room changes everything below 200 Hz by 5–10 dB.

## Sources

- SICA [data sheet Z004102, 2023](https://sica.it/wp-content/uploads/2023/12/Z004102.pdf)
- Y. Miki (1990), acoustical properties of porous materials
- M. T. Pelegrinis, K. V. Horoshenkov, A. Burnett (2015), flow resistivity of polyester fibre, Kozeny–Carman
- R. Bristow-Johnson, Audio EQ Cookbook; Linkwitz–Riley crossover
- [bempp-cl](https://github.com/bempp/bempp-cl), boundary-element library; [gmsh](https://gmsh.info/), mesh
- [Hornresp](http://www.hornresp.net/) by David McBean and [os-lem](https://github.com/vladimir42000/os-lem), second and third opinion on the line, empty and filled
- H. F. Olson, effect of the baffle's shape on response
- Henkel / Loctite, guide to liquid gasketing (the groove's size)
- [Rockwool Sonorock 035 data sheet](https://www.rockwool.com/syssiteassets/rw-d/datenblatter/leichte-trennwand/db-sonorock-035-rockwool.pdf)
