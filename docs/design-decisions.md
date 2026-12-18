# Why it is shaped this way

| Decision | Reason |
|---|---|
| **Transmission line of 1.50 m** | The first version, 1.93 m without taper, let the cone pass its 4.5 mm limit and put a dip at 136 Hz |
| **A gentle taper**, Ø175 to 155 cm² at the mouth | It sets the tuning. Narrowed to 79 cm² (version 2) the line was tuned to 38 Hz, below what this driver can play loud. At 155 cm² it is tuned to 43 Hz: 1 to 2 dB louder from 50 Hz up, the same at 45 Hz, 2 to 4 dB less at 40 Hz and 4 to 5 dB less at 30–35 Hz. The line stays 1.50 m long |
| **The outside follows the inside** | The lower pipe grows wider from the second bend down to the mouth in one curve, so it reads as a foot, not as a bump |
| **Bulb, round, on the driver's axis** | It gives the cage room and the cone free air. Where it would touch the pipe below, the bulb gives way, so that the pipe keeps its full bore |
| **Cage with 5 ribs, 10 bars, 3 hoops** | It holds the rockwool in the middle of the bulb, behind the driver, and leaves the sides open for the air: about 0.9 times the area of the pipe, 1.4 times the mouth. The ribs replace five rods that crossed the air before |
| **Round bends, no creases** | Smooth air and a calm look |
| **Flat lower ducts** | The body becomes low enough to print in one piece and stands on a wide base |
| **Eleven fins in the mouth** | They brace the flat floor and roof. Net open area 155 cm² |
| **Three printed parts, one bolted joint** | Fewest parts for a 420 × 420 × 500 mm printer. The joint is where the filling must be reached. Nothing is glued for good |
| **Head carried on gel pads, held by the rear cap** | The pads keep vibration from passing between head and body and stop them buzzing. A second rigid joint at the front would also work against the first |
| **Padding held by hooks and by thread through their holes** | It cannot sag into the line or reach the cone, and it can be taken out again |
| **Nuts in slots** | No ledge hanging in the air while printing, and no spanner needed |
| **A 45° back and a rib behind each petal** | Printed as infill they carry the waveguide. With a bare flare the head needed supports up to 384 mm tall; now none. The waist between bulb and waveguide stays slim, which saves plastic and keeps the magnet pockets short |
| **Arrow-shaped guard bars in the amplifier bay** | Level bars would need supports up to 474 mm tall. At 45° they need none |
| **A bridge and a rib over each rear pad** | The rear pads carry half the weight. The ribs lead it straight into the pipe; without them it crosses a bare floor 8 mm thick, and across the printed layers, where plastic is weakest. With them the tray gives a quarter less under load |
| **Diamond holes in the ribs** | 181 holes save about 0.45 kg of plastic. Diamonds print without supports |
| **Liquid gasket instead of a flat one** | Both openings seal in one step, and the faces meet at 0.2 mm |
| **Cables through pipes in the cap** | The earlier route through the line was out of reach |
| **TinySine TSA7802B in a bay drawn for the four-channel TSA7804B** | The speaker uses two channels, and the two-channel board costs less. The bay keeps its slice-checked shape; only two pins and two screw posts moved under the smaller board's holes |
| **One amplifier board per speaker** | No cable between the speakers, and the crossover can be changed by software |
| **Free-standing, 0.5 m from walls** | One crossover program for one kind of placement |
| **Waveguide with four petals, edge bent back** | A round edge lies equally far from the driver everywhere, so its echo arrives all at once. The petals' edge lies 160 to 240 mm away, so the echo is spread out, and the bend makes it weaker. In return the head needs 0.37 kg more plastic than with the round edge. Longer petals, 275 mm, would help hardly more and cost another 0.9 kg. The petals sit on the diagonals, where the square bed has room |
| **One curve from the cone, and a ring over the driver's frame** | The waveguide begins at the edge of the driver's frame, in line with the cone and at the cone's own angle, so the sound meets no flat ring and no corner on its way out. One curve, an exponential spiral, runs from there to the petal tips and runs out flat. A separate ring carries the curve over the driver's frame and hides its screws; it comes off to reach the driver. Three keys at uneven spacing let it go on one way only, and a mark on ring and head shows where. A 1.5 mm silicone bead in a groove of the seat seals the driver's frame. Straight in front almost nothing is left of the edge's echo. In return the waveguide is shallower and lifts the woofer about 1 dB less |
| **Ornament engraved, not raised** | A raised line is a ledge in print, and earlier ledges of 1.5 mm had called for support trees up to 373 mm tall. The rear cap also has only 2 mm to spare on the bed. Engraved, at least 4.9 of the 6 mm of wall remain. Inside a groove, the wall below an edge that would be a ceiling in print slopes at about 45°: with flat ceilings the slicer had put supports against the ring and the rear cap. Only the head, which prints without supports, keeps ledges up to 1 mm deep where its surface overhangs by itself (the waveguide's back and the rear half of the bulb). The stripe ends about 15 mm behind the waveguide's edge: the surface that shapes the sound is untouched |
| **Protector with four feet beside the petals' middles** | In the middle of a petal the rib is thickest and a magnet would lie deeper still. 25° beside it the pocket is 6 to 8 cm deep, so the magnet is dropped in with the head face down |

The waveguide's curve, in mm, *r* from the axis: height(*r*) = 2.6 + 36.88 · (1 − (1 − u)^1.45 · e^(−0.25 u)) in front of the driver's frame, with u = (*r* − 75) / 165, from r = 75, the edge of the driver's frame, to r = 240, the petal tips, where it runs out flat. At r = 75 it rises at the cone's own angle, 21°. The ring carries it from r = 75 to the seam at r = 95, the head from there out. How the numbers follow from the driver: [`es_profile.py`](../es_profile.py). The outline is r(*φ*) = 200 − 40 · cos 4*φ*, with *φ* from straight up: 160 in the four gaps, 240 at the tips. Over the last 45 mm before the outline the surface bends back on a radius of 50 mm, measured square to the outline.

## Pictures

| | |
|---|---|
| ![Section](../renders_tl_v2/08_section_three_quarter.png) | ![Cage and hooks](../renders_tl_v2/37_cage_hooks_from_driver.png) |
| Cut in half | The cage with its hooks, seen from the driver |
| ![Wool holders](../renders_tl_v2/27_wool_cap_from_joint.png) | ![Cable pipes](../renders_tl_v2/28_cable_pipes_from_below.png) |
| Wool holders in the rear cap | The two cable pipes |
| ![Nut slots](../renders_tl_v2/34_nut_slots_side.png) | ![Amplifier bay](../renders_tl_v2/29_bay_bars_from_behind.png) |
| Nut slots | The amplifier bay |

More in [`renders_tl_v2/`](../renders_tl_v2).
