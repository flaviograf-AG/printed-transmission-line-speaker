# Sealing: every place air could leak, and what closes it

The pressure inside a transmission line pushes air through any gap. A leak costs bass, and it hisses or whistles. This speaker has exactly three kinds of gap.

## The sealant: neutral-cure RTV silicone

| | |
|---|---|
| **Buy** | one-part **RTV silicone, neutral-cure (oxime or alkoxy)**, sold as *flange sealant*, *liquid gasket* or *Dichtmasse*. Example: [Elring Dirko HT **grey**, 70 ml](https://www.akf-shop.de/en/Sealant-Dirko-HT-60-to-3150C-gray-70ml/10082035), which its seller lists as oxime, neutral-curing |
| **Amount** | about 7 ml per speaker; one 70 ml tube is plenty for a pair |
| **Why this kind** | it fills gaps, stays rubbery under vibration, does not attack copper, and can be cut open again with a thin blade |

**Do not use**

| | Reason |
|---|---|
| Silicone that smells of vinegar (acetoxy, acetic-cure), including much bathroom silicone, and the **red** Dirko HT | the acid corrodes copper strands, solder and bolts |
| Super glue | brittle, and does not fill gaps |
| Epoxy | never comes off again. Use it for the magnets only |
| Hot glue, polyurethane glue | they seal, but fix the cables to the cap for good |

No data sheet was found that says how well RTV silicone sticks to PETG. The rear joint does not depend on it, because 14 bolts press the bead. For the cable pipes, try it on a scrap of your print first.

**Preparation, everywhere:** print dust off, roughen lightly with 240-grit paper where silicone has to stick, wipe with isopropyl alcohol, let dry.

## 1. The groove at the rear joint

The face of the rear cap has two closed grooves, one round each opening: 3.0 mm wide, 1.5 mm deep, 609 mm long, 2.15 cm³ each. The bolts lie outside them.

1. **Dry fit first**, without silicone: cap on, all 14 nuts in their slots, bolts in, no thread or fibre between the faces. The faces should meet with no more than a paper's thickness of gap.
2. Lay the cap on its back, grooves up. Put an unbroken **bead 2–2.5 mm thick** into each groove. It must stand a little **proud of the face all the way round**. Let its ends overlap by 10 mm.
3. Fit the cap **at once**, while the bead is wet. Do not slide it sideways.
4. Put in the 14 bolts, one washer under each head. Tighten them in three rounds, going round each opening. Hand-tight with a short 3 mm hex key is enough: it is plastic.
5. Wipe off what comes out on the outside. Leave the inside alone.
6. Let it cure **24 hours** before any sound.

**To open it:** take the bolts out, run a thin blade through the gap, lift. Rub the old silicone out of the grooves and start again with a fresh bead.

## 2. The gap round the speaker cables

The two cables enter through two upright oval pipes under the rear cap, 21 to 30 mm long. The hole is 4.7 × 8.7 mm, the cable 4.0 × 8.0 mm. That leaves **a gap of 0.35 mm all round, which must be closed**: it is a direct leak out of the line.

Do this **last**, when the cap is bolted on and the cables have their final length.

1. Check that about 0.25 m of slack lies inside the cap, and mark the cable at the pipe's lower end.
2. Pull each cable 30 mm down. Roughen and wipe that piece, and the pipe's end.
3. Coat the cleaned 30 mm thinly with silicone, above all **the valley between the two conductors, on both sides**. That valley is where air gets through.
4. Push the cable back up to its mark with a slight back-and-forth, so it carries the silicone into the pipe.
5. Set the nozzle against the pipe's lower end and press until silicone has filled the gap **all round**. Each pipe takes about 0.2 cm³.
6. Form a collar round cable and pipe end, about 5 mm high, with a wet finger. It seals and keeps the cable from being pulled.
7. Tape the cables so they hang straight and do not move for 24 hours.

If the cable is thinner than 4 × 8 mm and the gap is more than about 1 mm, push a ring of soft foam or a strip of butyl tape into the pipe first, so that the silicone has something to rest on. If the cable is *thicker*, change its size in the build script and print the cap again rather than drilling: the wall of the pipe is only 2.5 mm.

To change a cable later, cut the collar off, push a thin blade along the cable and pull.

## 3. The driver flange

The seat is 6.5 mm deep, so that the driver's front ends up level with the ledge the ring sits on. A groove 2.5 mm wide and 1 mm deep runs round the seat, between the opening and the ring of screw holes. Lay a **bead of the same silicone, about 1.5 mm thick**, into the groove, unbroken. Set the driver in at once, while the bead is wet, and tighten the eight M4 screws crosswise and gently. **No flat gasket:** it would lift the driver, and the ring would rest on the screw heads. Keep silicone away from the rubber surround.

## What needs no sealing

- The **gel pads** between head and body: the two parts do not share an air space there. The rear cap connects them.
- The **bolt holes and nut slots** of the rear joint: they lie outside the grooves.
- The **magnet pockets** and the **insert holes**: they end in solid plastic.
- The **ring** round the driver: it sits in front of the seal. A dot of silicone on each of its three keys only holds it.
- The **mouth**: it must stay open.

## Test it

1. Play a 40 Hz tone at moderate level.
2. Move a wet finger, or a strip of thin tissue, along the rear joint, the cable pipes and the driver's edge. You will feel or see a leak. Through a piece of hose held to your ear you hear it as puffing.
3. Printed walls can leak too, where the layers did not fuse. Close such a spot from the outside with a thin coat of silicone or varnish.
