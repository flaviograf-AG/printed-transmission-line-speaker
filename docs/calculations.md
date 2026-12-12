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
| Ripple from the waveguide's rim | [`analysis/wg_rim_ripple.py`](../analysis/wg_rim_ripple.py) | below |
| Padding and threads | [`analysis/padding.py`](../analysis/padding.py) | [`padding.json`](../analysis/padding/padding.json), [guide](padding.md) |
| Height of the stand | [`analysis/placement.py`](../analysis/placement.py) | [`placement.json`](../analysis/placement/placement.json), [guide](placement.md) |

**About the weight.** [`tl_v2_report.json`](../tl_v2_report.json) says 14.5 kg because it counts the plastic as solid (only the space behind the flare at 25 %). Sliced with the recommended settings the plastic weighs 7.4 kg; with a 1.7 kg driver, screws, board and filling that makes about 10 kg. The centre of gravity is then about 35 cm above the floor and well inside the four pads, and the speaker tips sideways at about 13°.

## How the acoustic model works

- A one-dimensional transfer-matrix model, the kind Hornresp uses, written in Python so that it can be fed with the 74 cross-sections measured in the 3D model.
- Driver data from SICA's sheet: Re 5.1 Ω, Le 0.44 mH, Bl 7.21 Tm, Mms 13.1 g, Cms 745 µm/N, Qms 6.09, Sd 122.7 cm², fs 50.8 Hz, Xmax ±4.5 mm.
- The cage counts as a lumped flow resistance of 29 000 Pa·s/m³, the light filling as 1 000 Pa·s/m² from 0.08 to 0.65 m along the line. It is computed two ways (rigid frame; Miki 1990). The truth probably lies between them.
- Full power is 15.5 V, about 30 W into 8 Ω.
- Free-standing: a 6 dB baffle step for a front 0.42 m wide.
- Above 600 Hz the woofer is SICA's published curve, below 350 Hz the model, blended in between.

## The line, and how forgiving it is

| Change | Effect |
|---|---|
| Length ± 0.10 m | cone travel ± 0.15 mm, level ± 0.4 dB |
| Mouth 15 mm smaller to 20 mm larger in diameter | cone travel +0.15 to −0.2 mm, level within 0.6 dB |
| Shape of the taper | within about 0.7 dB |
| Longer than 1.55 m | the first dip moves down into the bass: 183 Hz at 1.45 m, 155 Hz at 1.70 m, 136 Hz at 1.93 m |
| Resistance of the cage 0 / 10 000 / 20 000 / 30 000 Pa·s/m³ | cone travel 5.15 / 4.66 / 4.27 / 3.94 mm; each 5 000 more costs about 0.35 dB of bass |

So length, cage and filling matter; the exact taper does not.

**Where filling helps.** A test amount of filling was moved along the empty line. Between 0.32 and 0.65 m (the rear cap and the start of run 3) it removes most of the mouth's output between 150 and 250 Hz, where it works against the cone, and costs little bass. Between 0.95 and 1.2 m it costs 10 dB at 40 Hz and does almost nothing. That is why the lower half stays empty.

**Weight of the filling.** Pelegrinis, Horoshenkov and Burnett (2015): flow resistivity σ ≈ 1.736·10⁻⁹ · ρ² / d², with fibre diameter d ≈ 10.1 µm · √denier. For 1 000 Pa·s/m² that is about 7.7 · √denier grams per litre. Validated at 23–40 g/L; used here at 15–20 g/L, a mild stretch.

## What to expect

| | Estimate |
|---|---|
| Woofer sensitivity, midrange | 91 dB at 2.83 V, 1 m |
| Whole speaker after the crossover | about 86–87.5 dB at 2.83 V, 1 m |
| Bass with program 1, free-standing | within about 1.5 dB of the midrange from 45 to 200 Hz; −2 to −3 dB at 40 Hz; −6 to −7 dB at 35 Hz; −12.5 to −14.5 dB at 30 Hz |
| Bass without any program | about 9–10 dB below the midrange from 45 to 150 Hz |
| Loudest clean level | about 94 dB at 1 m, flat from 45 Hz |
| Cone travel then | 4.4–4.5 mm near 50 Hz: amplifier and cone reach their limits together |
| Air speed in the mouth | 3–4.5 m/s; noise starts near 10 m/s |
| Delay of the bass | 28 ms at 35–40 Hz, 18 ms at 50 Hz, 3 ms at 100 Hz |
| Woofer impedance | lowest 5.2 Ω near 540 Hz; dip at 35–39 Hz between peaks near 25 and 66 Hz |
| Crossover, equally loud | near 2.2–2.5 kHz |
| Treble, 2.5–15 kHz | within about ± 2.5 dB; a narrow peak of about 3 dB near 12 kHz belongs to the tweeter |

## The waveguide (worked out from its shape, not simulated)

- **Woofer:** 2–4 dB louder on the axis between 0.7 and 1.5 kHz. It holds about ± 50° from roughly 600 Hz, where the bare driver would do so from 2 kHz.
- **Tweeter:** hardly changed. Its beam is already narrower than the flare.
- **Price:** a ripple of 1–3 dB between 1 and 5 kHz, exactly on the axis. Share that is left beside the axis:

| | 1.1 kHz | 2.2 kHz | 2.7 kHz | 3.5 kHz | 5 kHz |
|---|---|---|---|---|---|
| 10° | 88 % | 55 % | 36 % | 7 % | 34 % |
| 12° | 82 % | 39 % | 16 % | 16 % | 40 % |
| 15° | 73 % | 14 % | 11 % | 36 % | 22 % |

That is the reason for the advice on [height and angle](placement.md). A petal-shaped rim was considered and dropped: at this size it would remove less than sitting 10° off the axis does.

## Weak points

- One-dimensional: bends count as straight pipe.
- The filling's resistance is calculated, not measured, and the fleece is not in it at all.
- The estimate shows +2.5 to +3.5 dB near 250–300 Hz, where model and SICA's curve are joined. It is the least certain part of the bass.
- SICA's two data-sheet pages differ by 4–6 dB on the tweeter at 1.5–2.5 kHz. Both versions were carried through.
- The room changes everything below 200 Hz by 5–10 dB.

## Sources

- SICA [data sheet Z004102, 2023](https://sica.it/wp-content/uploads/2023/12/Z004102.pdf)
- Y. Miki (1990), acoustical properties of porous materials
- M. T. Pelegrinis, K. V. Horoshenkov, A. Burnett (2015), flow resistivity of polyester fibre, Kozeny–Carman
- R. Bristow-Johnson, Audio EQ Cookbook; Linkwitz–Riley crossover
- H. F. Olson, effect of the baffle's shape on response
- Henkel / Loctite, guide to liquid gasketing (the groove's size)
- [Rockwool Sonorock 035 data sheet](https://www.rockwool.com/syssiteassets/rw-d/datenblatter/leichte-trennwand/db-sonorock-035-rockwool.pdf)
