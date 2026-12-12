# Calculations

> Everything here is an **estimate**. Nothing has been measured on a real speaker.

| What | Script | Result |
|---|---|---|
| Geometry: line length, 74 cross-sections, walls, masses | [`build_tl_v2.py`](../build_tl_v2.py), [`analysis/audit_tl_v2.py`](../analysis/audit_tl_v2.py) | [`tl_v2_report.json`](../tl_v2_report.json) |
| Leaks, thin and thick places | [`analysis/audit_shape.py`](../analysis/audit_shape.py) | [`tl_v2_shape_audit.json`](../tl_v2_shape_audit.json) |
| Overhangs, bed fit, footing while printing | [`analysis/print_check.py`](../analysis/print_check.py) | [`tl_v2_print_check.json`](../tl_v2_print_check.json) |
| Supports and filament, from a real slicer | PrusaSlicer, [`analysis/gcode_stats.py`](../analysis/gcode_stats.py) | [`analysis/slicer_check/`](../analysis/slicer_check) |
| Choosing the line: length, taper, filling | [`analysis/tl_model.py`](../analysis/tl_model.py), [`tl_bulb.py`](../analysis/tl_bulb.py), [`tl_taper_req.py`](../analysis/tl_taper_req.py) | below |
| The built line, the crossover programs | [`analysis/tl_v2_acoustic.py`](../analysis/tl_v2_acoustic.py) | [`acoustic_summary.json`](../analysis/acoustic_tl_v2/acoustic_summary.json), five charts |
| SICA's curves as numbers, FRD and ZMA | [`analysis/sica_trace.py`](../analysis/sica_trace.py) (needs SICA's PDF, not included) | [`analysis/sica_z004102/`](../analysis/sica_z004102) |
| SICA's sideways spread (directivity) as numbers | [`analysis/sica_polar.py`](../analysis/sica_polar.py) (needs SICA's PDF) | [`polar.json`](../analysis/sica_z004102/polar.json) |
| What the waveguide and its rim change, for both drivers | [`analysis/waveguide_bem.py`](../analysis/waveguide_bem.py), [`analysis/waveguide_gain.py`](../analysis/waveguide_gain.py) | [`gain.json`](../analysis/waveguide/gain.json), [below](#the-waveguide) |
| Second opinion on the line, with another program | [`analysis/check_os_lem.py`](../analysis/check_os_lem.py) | [`os_lem_check.json`](../analysis/acoustic_tl_v2/os_lem_check.json), [below](#tuning) |
| Padding and threads | [`analysis/padding.py`](../analysis/padding.py) | [`padding.json`](../analysis/padding/padding.json), [guide](padding.md) |
| Air past the cage | [`analysis/bulb_airflow.py`](../analysis/bulb_airflow.py) | [`airflow.json`](../analysis/padding/airflow.json), [below](#air-past-the-cage) |
| Height of the stand, turn | [`analysis/placement.py`](../analysis/placement.py) | [`placement.json`](../analysis/placement/placement.json), [guide](placement.md) |

**About the weight.** [`tl_v2_report.json`](../tl_v2_report.json) says 14.5 kg because it counts the plastic as solid (only the space behind the flare at 25 %). Sliced with the recommended settings the plastic weighs 7.4 kg; with a 1.7 kg driver, screws, board and filling that makes about 10 kg. The centre of gravity is then about 35 cm above the floor and well inside the four pads, and the speaker tips sideways at about 13°.

## How the acoustic model works

- A one-dimensional transfer-matrix model, the kind Hornresp uses, written in Python so that it can be fed with the 74 cross-sections measured in the 3D model.
- Driver data from SICA's sheet: Re 5.1 Ω, Bl 7.21 Tm, Mms 13.1 g, Cms 745 µm/N, Qms 6.09, Sd 122.7 cm², fs 50.8 Hz, Xmax ±4.5 mm.
- The voice coil follows SICA's measured impedance (the traced ZMA). The single value on the sheet, 0.44 mH, gives 5.5 Ω at 1 kHz where SICA measured 7.6 Ω.
- **Check:** put into SICA's 18-litre test box, these data give SICA's measured response (the traced FRD) within about 1 dB from 60 to 1250 Hz.
- The cage counts as the small resistance found [below](#air-past-the-cage), the filling as 4 000 Pa·s/m² from 0.32 to 0.41 m along the line and 500 from there to 0.65 m (rear cap and start of run 3). It is computed two ways (rigid frame; Miki 1990). The truth probably lies between them.
- Full power is 15.5 V, about 30 W into 8 Ω; with the woofer limiter 12.5 V, about 20 W.
- Free-standing. What the narrow front and the waveguide do to the level at each frequency comes from the [simulation of the head](#the-waveguide).
- Above 600 Hz the woofer is SICA's published curve plus the waveguide's share; below 350 Hz it is the model; blended in between. The tweeter is SICA's curve plus the waveguide's share.

## The line, and how forgiving it is

| Change | Effect |
|---|---|
| Length ± 0.10 m | cone travel ± 0.15 mm, level ± 0.4 dB |
| Mouth 15 mm smaller to 20 mm larger in diameter | cone travel +0.15 to −0.2 mm, level within 0.6 dB |
| Shape of the taper | within about 0.7 dB |
| Longer than 1.55 m | the first dip moves down into the bass: 183 Hz at 1.45 m, 155 Hz at 1.70 m, 136 Hz at 1.93 m |

So length and filling matter; the exact taper does not.

## Tuning

The line with no light filling has its lowest impedance, and the cone its least travel, at **38 Hz** (`rigid_0_percent` in the summary). With the filling in, the dip is at 39–41 Hz and shallow.

**Checked with a second program.** [os-lem](https://github.com/vladimir42000/os-lem), an independent open-source simulator, gives 37.8 Hz for the same empty line, this one 37.9 Hz. The other peaks and dips up to 400 Hz agree within 2 %. os-lem cannot compute the filling, so that part has no second opinion.

A plain straight pipe closed at one end and 1.5 m long would sit higher: 343 ÷ (4 × 1.5) = 57 Hz. This one is lower because it starts wide (the bulb) and ends narrow (the mouth), as with a bottle and its neck. Nothing of this has been measured; the impedance test will show the real figure.

## Air past the cage

The rockwool sits in the middle of the bulb and the air goes round it. The free way round it, through the cage's bars, is about 360 cm², 1.5 times the pipe. Solved as slow air flow in and around a porous body, on a 1.5 mm grid:

| Arrangement | Added resistance at 50 Hz | Cone travel at 15.5 V |
|---|---|---|
| **As designed: parcel on the hooks, sides open** | **37 Pa·s/m³, practically nothing** | **5.4 mm** |
| For comparison: cage and the space round the magnet packed full | about 12 000 Pa·s/m³ | about 4.9 mm |

So the parcel does not brake the cone. The line alone lets it travel too far at full power, and the woofer limiter takes care of that. Packing the way shut would gain about half a millimetre, still not enough to do without the limiter.

*An earlier version of this page assumed 29 000 Pa·s/m³ and gave 4.4–4.5 mm. That was wrong.*

**Where filling helps in the bass.** A test amount of filling was moved along the empty line. Between 0.32 and 0.65 m (the rear cap and the start of run 3) it removes most of the mouth's output between 150 and 250 Hz, where it works against the cone, and costs little bass. Between 0.95 and 1.2 m it costs 10 dB at 40 Hz and does almost nothing. That is why the lower half stays empty.

**Weight of the filling.** Pelegrinis, Horoshenkov and Burnett (2015): flow resistivity σ ≈ 1.736·10⁻⁹ · ρ² / d², with fibre diameter d ≈ 10.1 µm · √denier. For 6 denier that makes 38 g/L in the dense part (4 000 Pa·s/m²) and 13 g/L in the loose part (500). Validated at 23–40 g/L, so the loose part is a stretch.

## The 280 Hz peak

The line has an overtone near 280 Hz. There the mouth plays in step with the cone, and near 400 Hz against it. Two remedies work together:

1. **Filling:** the start of the rear cap is packed dense. That is where the air moves most at this overtone and least in the deep bass.
2. **Filter:** −5 dB at 290 Hz in the woofer's program.

| Estimate with program 1, against the midrange | Highest, 230–330 Hz | Lowest, 340–470 Hz |
|---|---|---|
| filling spread evenly, no 290 Hz filter | +5.5 to +6.4 dB | −0.9 to −2.9 dB |
| dense start, no filter | +4.5 to +4.7 dB | −0.5 to −1.0 dB |
| filling spread evenly, with filter | +1.3 to +1.7 dB | −1.9 to −3.8 dB |
| **as designed: dense start and filter** | **+0.6 to +0.7 dB** | **−1.5 to −1.9 dB** |

The two figures are the two models of the filling. The filter does most of the work on the peak; the dense start takes off 1 to 2 dB and keeps the dip near 400 Hz shallow. A filter mends a dip badly, because cone and mouth cancel each other there.

## The trough at 1.3–2.5 kHz

It has three causes: SICA's woofer itself is 1–2 dB weaker around 1.5 kHz, the crossover's low-pass already takes some level away, and the waveguide's rim cancels part of the sound near 2.2 kHz. The wide +6 dB filter at 2.6 kHz fills it as far as it can be filled. At 15° beside the axis the estimate then stays between −1.8 and +2.3 dB from 45 Hz to 5 kHz, at 20° within ± 2.2 dB. On the axis the rim's cancellation remains: more level there would only make a louder echo.

## What to expect

With the planned filling, program 1, and a seat 10–20° beside the axis:

| | Estimate |
|---|---|
| Woofer sensitivity, midrange | 91 dB at 2.83 V, 1 m |
| Whole speaker after the crossover | about 85–86 dB at 2.83 V, 1 m |
| Bass with program 1, free-standing | within about 2 dB of the midrange from 45 to 200 Hz; −4 dB at 40 Hz; −8 to −9 dB at 35 Hz; −15 to −16 dB at 30 Hz |
| Bass without any program | 10–13 dB below the midrange from 45 to 200 Hz |
| 200 Hz to 5 kHz | within about ± 2 dB |
| Treble, 5–12 kHz | within about ± 2.5 dB; about −3 dB at 15 kHz |
| Loudest clean level | about 94 dB at 1 m from 45 Hz up, with the woofer limited to 12.5 V |
| Cone travel | 4.5 mm near 50 Hz with the limiter; about 5.4 mm at 15.5 V without it, too much |
| Air speed in the mouth | 3–5 m/s; noise starts near 10 m/s |
| Delay of the bass | 27–28 ms at 35–40 Hz, 18 ms at 50 Hz, 4 ms at 100 Hz |
| Woofer impedance | lowest 6.1 Ω near 310 Hz; dip at 39–41 Hz between a low hump near 26 Hz and a tall peak near 66 Hz |
| Crossover, equally loud | near 2.8 kHz (program 2: 2.1 kHz) |

## The waveguide

Simulated with the boundary-element method ([bempp-cl](https://github.com/bempp/bempp-cl)): the head with flare, lip and bulb, against a plain box like SICA's. The program was first checked on a sphere, where the exact answer is known (within 0.3 %).

**The driver's own beam counts.** Above 2 kHz a real cone and tweeter send much less sound sideways than a simple model says, so less of it reaches the rim:

| Sideways level against the axis | 30° | 45° | 60° |
|---|---|---|---|
| Woofer at 3.2 kHz: SICA measured | −6.7 dB | −15.1 dB | −18.6 dB |
| Woofer at 3.2 kHz: simple stiff cone | −2 to −4 dB | −4 to −5 dB | −6 to −7 dB |
| Tweeter at 2 kHz: SICA measured | −2.4 dB | −5.0 dB | −8.1 dB |
| Tweeter at 2 kHz: simple dome | – | 0 to −2 dB | −2 to −4 dB |

So the sources in the simulation were adjusted until their beam matched the one SICA measured (within about 1 dB), and only then put into the waveguide. With the simple model the dip on the axis would have come out far too deep (more than 18 dB).

![What the waveguide changes](../analysis/waveguide/w1_rim_and_beam.png)

| Added by the head, dB | 250 Hz | 450 Hz | 550 Hz | 950 Hz | 1.5 kHz | 2.25 kHz | 3 kHz | 4 kHz |
|---|---|---|---|---|---|---|---|---|
| **Woofer**, on the axis | +0.9 | +4.6 | +5.4 | +3.2 | +4.0 | −7.1 | +1.1 | −0.1 |
| 15° | +0.8 | +4.2 | +4.9 | +2.4 | +2.0 | −2.5 | −0.2 | −2.4 |
| 20° | +0.7 | +4.0 | +4.6 | +1.7 | +0.8 | −1.4 | −1.5 | −4.3 |
| 30° | +0.4 | +3.3 | +3.6 | +0.1 | −1.5 | −1.3 | −5.9 | −13.0 |
| **Tweeter**, on the axis | | | | | +3.4 | −9.4 | +0.1 | −0.5 |
| 15° | | | | | +1.1 | −3.4 | −3.5 | −2.2 |
| 20° | | | | | −0.2 | −1.8 | −3.9 | −1.8 |
| 30° | | | | | −2.8 | −1.4 | −2.5 | −0.7 |

All values are against SICA's curve on the axis, so they hold the driver's own narrowing as well.

- **The waveguide lifts the woofer** by 2 to 5 dB between 350 Hz and 1.5 kHz. The crossover program takes that off again.
- **The rim's echo** makes a dip near 2.2 kHz, strongest within 10° of the axis. At 15–20° little of it is left. That is the reason for the advice on [height, turn and tilt](placement.md).
- **Above 4 kHz** the rim gets hardly any sound, and only SICA's measured beam was used.
- A petal-shaped rim was considered and dropped: at this size it would remove less than sitting 15–20° off the axis does.

*An earlier version of this page gave 1–3 dB of ripple from the rim, and its response charts left the waveguide out. Both were wrong.*

## Weak points

- One-dimensional: bends count as straight pipe.
- The filling's resistance is calculated, not measured, and the fleece is not in it at all.
- 250–450 Hz is the least certain part of the bass: the line's overtones are least damped there, and model and SICA's curve are joined there. The 290 Hz filter must be set by measurement.
- The waveguide: head taken as round, body under it left out, depth of the cone estimated, and SICA does not give the size of its box's front. Two likely fronts differ by 1–2 dB for the woofer, and by up to 7 dB for the tweeter at 2.2 kHz, where the tweeter is already turned down by the crossover.
- What the rockwool parcel does above the bass has not been calculated.
- SICA's two data-sheet pages differ by 4–6 dB on the tweeter at 1.5–2.5 kHz. Both versions were carried through.
- The room changes everything below 200 Hz by 5–10 dB.

## Sources

- SICA [data sheet Z004102, 2023](https://sica.it/wp-content/uploads/2023/12/Z004102.pdf)
- Y. Miki (1990), acoustical properties of porous materials
- M. T. Pelegrinis, K. V. Horoshenkov, A. Burnett (2015), flow resistivity of polyester fibre, Kozeny–Carman
- R. Bristow-Johnson, Audio EQ Cookbook; Linkwitz–Riley crossover
- [bempp-cl](https://github.com/bempp/bempp-cl), boundary-element library; [gmsh](https://gmsh.info/), mesh
- [os-lem](https://github.com/vladimir42000/os-lem), second opinion on the line. [Hornresp](http://www.hornresp.net/) is the usual tool; it cannot be run from a script
- H. F. Olson, effect of the baffle's shape on response
- Henkel / Loctite, guide to liquid gasketing (the groove's size)
- [Rockwool Sonorock 035 data sheet](https://www.rockwool.com/syssiteassets/rw-d/datenblatter/leichte-trennwand/db-sonorock-035-rockwool.pdf)
