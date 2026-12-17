# Assembly

> Written from the model. Nobody has built the speaker yet. Read it through once before you start, and tell us what is wrong.

*Left* and *right* are always seen **from the front**.

Everything inside goes in while the rear cap is off. The cap goes on last.

**Before you print the head,** print and try the two test pieces ([driver seat](#driver-seat-test) and [magnets](#driver-protector-and-magnets)). **Before you print the rear cap,** measure your cable: the pipes take a flat cord of 4.0 × 8.0 mm.

## Steps

1. **Clean the prints.** Remove the body's supports and brim, and the twelve loose plates in its mouth. Remove the cap's supports through its two openings. Vacuum all the insides. If you want the ornament in colour, [paint the grooves](#ornament-painting-the-grooves) now, while the parts are still separate.

2. **Inserts.**
   - Head: eight M4/M6 inserts into the driver seat, square to its face. Screw them in with an insert tool, or with an M4 bolt and a locked nut. Plain inserts need a thread cut first with an M6 × 1.0 tap.
   - Body: two M3 heat-set inserts into the rear posts of the amplifier bay. The top 2 mm of each post is thinner (about Ø7 mm): moderate heat, and stop if it starts to bulge.
   - Magnets into the head, if you want the protector ([below](#driver-protector-and-magnets)). They cannot be reached comfortably later.

3. **Gel pads.** Four into the pockets under the body. Three into the pockets on top of it: two at the front, one at the rear. These three keep vibration from passing between head and body and stop the two from buzzing against each other, so do not leave them out. Set the **head on its three pads**. No plastic may touch at the front. The collars at the rear line it up.

4. **Cables.** Push each cable up through its own pipe under the rear cap until about 0.8 m is inside. Label both ends of both: *woofer*, *tweeter*. Stand the cap behind the speaker. Lead the inner ends into the bulb from behind, through the lowest gap between two bars of the cage, and out of the driver opening. Leave about 0.25 m of slack in the cap, so that it can be drawn back later.

5. **Rockwool into the cage**, through the driver opening: three parcels, one after the other, onto the ten hooks, then one thread through the holes of all ten. [Padding, part 4](padding.md#4-fix-the-parcels-in-the-cage-through-the-driver-opening).

6. **Driver.**
   - Dry fit: nothing may touch the cone or block the frame's openings.
   - Woofer cable to the two larger terminals on the frame. Tweeter cable, through 15 cm of thin lead and two 2.8 mm receptacles, to the small tabs in the middle of the magnet's back. Mark plus and minus.
   - [Seal the flange](sealing.md#3-the-driver-flange): a bead of silicone into the groove of the seat. Eight M4 × 16 **button-head** screws (ISO 7380), crosswise, gently: the inserts sit in plastic. Button heads, because the ring goes over them.
   - **Ring**, dry first. Turn it until its mark meets the mark on the head beside the seam: only then do the three keys on the head enter its three slots, and it drops onto the driver's flange.
   - **Battery test.** Hold three fresh AA cells in series (4.5 V) to the far ends of the woofer's cable, never to the tweeter's pair, for two seconds, then the other way round for two seconds. The cone moves out, then in. Look at the ring's inner edge: there must be a visible gap between it and the rubber surround both times. If the surround touches the ring, stop and do not glue the ring on.
   - Lift the ring off, put a small dot of the same silicone on top of each of the head's three keys, and set the ring back by its mark. Press it down and hold it with two strips of masking tape until the silicone has set, about a day. Keep silicone off the ledge and the flange: the ring must rest on them, not on silicone. The silicone only holds it: the seal is the bead under the driver.

7. **Light filling and nets** in the neck of the bulb, run 3 and the cap; the rest of the bulb stays empty: [padding, part 5](padding.md#5-light-filling-and-its-nets).

8. **Nuts of the rear joint.**
   - In the body only, a printed film closes each of the seven bolt holes just before the nut slot, and another closes each slot's opening in the rim. Push a bolt through the first and a small screwdriver through the second. Pick out the bits.
   - Slide one M5 lock nut into each of the 14 slots, from the outside, until it stops. The slot holds it: no spanner needed.

9. **Test before you seal.** Bolt the cap on dry and measure the woofer's impedance ([first test, step 1](first-test.md)). Correct the filling now if needed. Small leaks do not matter for this test.

10. **Rear joint.** [Silicone into the two grooves](sealing.md#1-the-groove-at-the-rear-joint), cap on, 14 × M5 × 30 with washers under the heads. Keep a finger on each nut until its bolt catches.

11. **Cable pipes.** [Close the gap round both cables with silicone](sealing.md#2-the-gap-round-the-speaker-cables). Wait 24 hours.

12. **Amplifier board.**
    - Slide it in from the right, raised by 10 mm so that it passes over the rib on the floor and over the pins, power socket to the rear. Lower it onto the two front pins. (Pins and not screws, because the pipe hangs 48 mm above them: no screwdriver gets in there.) Put a pea of the silicone on each front post first. It keeps the board's front edge from buzzing, and it peels off again.
    - Two M3 screws from above into the rear posts. A guard bar passes right above each screw, so the tool has to lean by about 7°. Best is a hex screw with a ball-end key. A screwdriver needs a thin shaft, at least 50 mm long.
    - The design allows 3 mm for solder joints under the board: trim longer leads.
    - The cables hang free for about 16 cm and reach the speaker terminals through the open right side.
    - Solder the 47 µF capacitor into the tweeter's plus lead near the board and insulate it.
    - Connect the **woofer only**. Insulate the tweeter's ends until the [crossover is programmed](electronics.md).
    - RCA plugs go in from the left, the power plug from behind.
    - Only with the optional [Wi-Fi input for purists](wifi-lossless.md#fitting-the-module): cut out one guard bar first, and slide the board in lower.

## Measure the driver first

The ring and the start of the waveguide follow the driver's frame and cone. Their numbers were read off a photograph. Before you print the head or the ring:

1. Press a profile gauge across the frame, from the cone's edge to the outer rim, and photograph it on squared paper. Read the radius of the frame's top edge (in the model 75 mm from the axis) and any step under the ring of screws.
2. Read the cone's slope next to its edge: two depths at two radii (in the model 0.38, that is 21°).
3. Measure a head of the screws you will use: diameter and height (in the model 7.6 × 2.2 mm, ISO 7380).
4. Enter them in [`es_profile.py`](../es_profile.py) (`R_S`, `CONE_EDGE`, `CONE_SLOPE`, `SCREW`) and rebuild ([how](../README.md#rebuild-the-model)). The build stops if the ring would then leave too little plastic over a screw or beside its inner edge. If the frame has a step under the screws, the ring's back has to follow it: please open an issue.

## Driver seat test

![Seat test ring](images/seat_test.png)

Print [`TL2_SeatTest.stl`](../print_tl_v2/TL2_SeatTest.stl) in the head's settings, with the filament you will use. The four notches near its top edge are the protector's magnet pockets, cut open by the edge of the piece. Check:

- An insert grips in its Ø5.0 hole without splitting the plastic. Makers often ask for a larger hole in plastics (5.3–5.5 mm). If it is too tight, drill to that size.
- The driver drops into the recess (Ø176 × 6.5 mm) and sits flush with the ledge round it.
- Its eight holes line up with the inserts.

Then print [`TL2_Ring.stl`](../print_tl_v2/TL2_Ring.stl) from the model rebuilt with your measurements, on its back as it comes, and set it on the test piece with the driver screwed in:

- It goes on one way only, by its mark, and sits on the flange and the ledge without rocking.
- No screw head touches it: it does not rise when you press its edge.
- Its outer edge meets the surface of the test piece without a step you can feel with a fingernail.
- The battery test from step 6 shows a gap at its inner edge both ways.

## Driver protector and magnets

![Protector](../renders_tl_v2/36_guard_three_quarter.png)

The protector is optional. It has one foot on each petal, beside the petal's middle. It keeps a hand off the cone; a finger still fits between the arms.

**Decide on the magnets first.** The pockets end 2.0–2.4 mm behind the waveguide's surface, and that cannot be changed after printing.

1. Print [`TL2_MagnetTest.stl`](../print_tl_v2/TL2_MagnetTest.stl) (a piece of the head with one real pocket), [`TL2_Guard.stl`](../print_tl_v2/TL2_Guard.stl) and [`TL2_GuardSpacers.stl`](../print_tl_v2/TL2_GuardSpacers.stl).
2. Lay the test piece waveguide side down and drop a magnet into the pocket, without glue.
3. Hold one foot of the protector against it from below: first with a steel disc on a spacer in its pocket, then with a second magnet.

| In the head | In the foot | Pull per foot (calculated, not measured) |
|---|---|---|
| neodymium Ø20 × 6 | steel disc Ø20 × 2 on a spacer | about 2 kg: the likely choice |
| neodymium Ø20 × 6 | neodymium Ø20 × 6 | about 4 kg: too strong |
| ferrite | either | about a tenth of these |

Too strong: a layer of tape or felt on the disc. Too weak in every combination: do not print the head yet.

**Fitting**

- **Head:** lay the head waveguide side down. Put a little two-part epoxy into each of the four round holes behind the petals and drop a magnet in: it falls about 7 cm to the end. Press it home with a wooden rod. With magnets in the feet too, all four must show **the same pole** to the waveguide: mark them first.
- **Feet, steel discs:** glue in the spacer, then the disc on top. **Feet, magnets:** glue them in with the attracting pole outwards. Either way the piece stands 0.5 mm out of the foot, so that only it touches the waveguide.
- **Setting it on:** the arms do not point straight up and sideways. Seen from the front, the upper arm leans to the right, halfway between 12 and 1 o'clock or a little more (20°). Any of the four arms can be the upper one. Turn it slowly until it snaps into place.
- **Taking it off:** lift one foot first, then the next. All four together hold hard, and the arms would bend.

Neodymium magnets this size pinch hard and break if they snap together. Keep them away from children, pacemakers and bank cards.

The magnets sit about 80 mm from the driver's own and change the field in its gap by less than 0.1 % (calculated).

## Ornament: painting the grooves

![Stripe along the spine](images/ornament_stripe.png)

Left as printed, the pattern shows only as light and shadow. Filled with black paint it looks like the picture. Nobody has tried this on a printed part yet, so try it first on the test plate, [`TL2_OrnamentTest.stl`](../print_tl_v2/TL2_OrnamentTest.stl).

1. Clean the surface with isopropyl alcohol and let it dry.
2. On the back of the waveguide and the rear half of the bulb, the grooves may have small strings or drooping edges, because they print in the air there. Scrape them out with the tip of a knife.
3. Press thick black acrylic paint into the grooves with a small, stiff brush. **Do not thin it:** thin paint creeps sideways along the print's layer lines.
4. Wipe the surface at once with a barely damp cloth wrapped flat round a card or a wooden block, across the grooves. Wrapped flat, the cloth cannot reach into them.
5. Let it dry, then repeat where the black is uneven. Remove a thin grey film with a little alcohol on the flat cloth.

Keep paint off the faces of the rear joint and out of the bolt holes: the silicone has to stick to bare plastic.

## Opening and carrying

- **To open:** cut the silicone in the joint with a thin blade, take out the bolts, draw the cap back on the cables' slack and lay it beside the speaker.
- **To carry:** one hand on a handle, the other under the mouth or the bulb. The handles are about 20 cm behind the centre of gravity, so the front swings down if you lift by them alone.
