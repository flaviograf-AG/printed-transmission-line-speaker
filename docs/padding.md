# Padding: where, how much, and how to tie it in

> The amounts follow from the model's volumes and from a published formula for polyester fibre. The cutting pattern is worked out from the model and **has not been tried on a real speaker**. Check it with a dry fit, and judge the result with the [impedance test](first-test.md).

**Two rules for the whole speaker:**

1. **Padding is always held twice: by the printed hooks, and by thread through the holes in those hooks.** That goes for the cage behind the woofer as much as for the rear cap and run 3. Where there are no hooks, there is no padding.
2. **The air must be able to pass the cage at its sides.** Nothing goes round the magnet, and nothing between the cage and the wall of the bulb.

All numbers are for **one** speaker and come from [`analysis/padding.py`](../analysis/padding.py).

## 1. Where

![Where the material goes](../analysis/padding/padding_1_where.png)

| Zone | Material | Volume | Weight | Held by |
|---|---|---|---|---|
| **Cage**, behind the driver | Rockwool Sonorock 035 in fleece, three parcels | 1.1 L | – | ten hooks, one thread through all ten holes |
| **Neck of the bulb**, from its net to the rear joint, 49 mm | polyester, loose | 1.4 L | 18 g | five hooked fins, one thread through their holes |
| **Rear cap, upper leg**, from the joint to the first pair of hooks in the dome | polyester, **packed dense** | 2.2 L | **82 g** | four hooked fins and one thread in front, the first dome thread behind |
| **Rear cap, the rest**: dome and lower leg | polyester, loose | 4.9 L | 66 g | fourteen hooked fins, two threads through their holes; a third thread through two plain eyes on the dome's outer wall |
| **Run 3**, from the joint to its net, 44 mm | polyester, loose | 1.1 L | 14 g | six hooked fins, one thread through their holes |
| Round the magnet | **nothing** | – | – | |
| Bulb, beside the cage and between cage and neck | **nothing** | – | – | |
| Rest of run 3, both lower bends, runs 2 and 1 | **nothing** | – | – | |
| **Total polyester** | | **9.5 L** | **about 180 g** | |

**Why denser at the start of the cap:** the mouth of the line plays in step with the cone around 270 Hz and against it from 100 to 250 Hz. Filled evenly, that leaves a peak near 270 Hz and a dip near 400 Hz. The crossover program takes care of what the filling cannot. The air moves most at the start of the cap at those notes, so that is where filling quietens the mouth best and costs the least deep bass ([calculations](calculations.md#the-270-hz-peak)).

| Grams per litre | 4 denier | **6 denier** | 7 denier | 15 denier |
|---|---|---|---|---|
| dense part | 31 | **38** | 41 | 60 |
| loose part | 11 | **13** | 14 | 21 |

Hollow fibre: about 10 % less. The result is forgiving: 0.7 to 1.4 times the weight keeps the level within about 1.5 dB of the plan above 60 Hz and 3 dB below.

The linked Monacor mat has about 9 g per litre as sold: pack it to about one and a half times its density for the loose part and four times for the dense part. Pull it apart by hand and fill evenly, without lumps and without empty corners.

## 2. Materials

**Rockwool: Sonorock 035, 60 mm slab.** Cut it, do not squeeze it.

**Fleece: non-woven polypropylene landscaping fabric**, sold as weed-control fleece, Unkrautvlies or garden fleece, **50 g/m²**. The rockwool must be completely closed in it.
- *Non-woven* is the important word: it looks like felted paper. The woven kind (crossed plastic ribbons) and weed film hardly let air through.
- Not the heavy 150 g/m² kind: the hooks do not come through it.
- Test: press it to your mouth. You should breathe through it easily.

**Thread**

| Use | Thread | Why |
|---|---|---|
| **All nets, through the holes in hooks and fins** | **braided (or twisted) nylon cord, 0.8 mm; 0.5 to 1.0 mm works** | Passes the 4.4 × 4.0 mm holes of the cage hooks and the 6 × 5 mm holes of the fins doubled and with a needle; knots hold; soft enough not to saw into plastic or fleece |
| Drawstring of the fleece | bonded nylon Tex 70–135 (0.3–0.4 mm) or strong polyester sewing thread | goes through fleece without tearing it |

Do **not** use fishing line (knots slip, and it is hard enough to cut into the printed edges), thread thinner than 0.5 mm for the nets (it cuts in), wire (it rattles), rubber or cotton string.

Needle: blunt, long (10 cm or more), at most 2 mm thick. Long tweezers help in the cage. Pull the nets **hand-tight only**: the hooks have 2 mm of plastic round the hole, and the filling weighs almost nothing. Secure each knot (a reef knot and two half hitches) with a drop of the joint silicone. Singe cut ends before the thread goes into the speaker, never inside it.

## 3. Make the three rockwool parcels

Wear gloves, safety glasses, long sleeves and a dust mask (FFP2). Cut outdoors with a long bread knife.

![Cutting pattern](../analysis/padding/padding_3_cut.png)

The wool for the cage is wider (Ø195) than the opening it goes in through (Ø145), so it comes in three parcels:

1. **Back cone, in one piece:** 40 mm thick, Ø87 at the wide end, Ø15 at the narrow end.
2. **Front layer, in two halves:** a blunt cone from the 60 mm slab, Ø195 at the wide end, Ø87 at the narrow end. Cut it in two through the middle.
3. **Fleece:** one circle Ø240 for the back cone, two circles Ø500 for the halves. All three fit on a piece of 0.51 × 1.26 m. Sew a running thread round each, 10 mm from the edge, and leave both ends long: this is the drawstring.
4. Stand each piece of rockwool in the middle of its circle. Lift the fleece up all round, pull the drawstring shut on the side that will face the driver, and knot it. No bare rockwool may show.

All of this happens on the table, so no loose rockwool ever gets into the speaker.

## 4. Fix the parcels in the cage, through the driver opening

![Hooks and threads](../analysis/padding/padding_2_threads.png)

1. **Lay the two speaker cables first**, from the rear of the bulb, through the lowest gap between two bars of the cage, and out of the driver opening ([assembly, step 4](assembly.md)). They run below the parcels, not through them.
2. **Hooks.** Push the back cone into the point of the cage, narrow end first. Then bring in the two halves one after the other, edge first, and turn them flat behind the opening, their cut faces against each other. Push until the **ten hooks** come out through the fleece near the rim (drawing B). The hook heads are 11 mm wide: where one does not come through by itself, snip a slit of about 10 mm. It closes round the stem.
3. **Thread.** Take 1.7 m of the 0.8 mm cord and pass it **through the holes of all ten hooks**, always on to the third hook along (drawing A, 1 to 10 and back to 1). It makes a star across the front of both halves and keeps them together. Draw it up until it rests on the fleece, and knot it at 1. The hooks sit about 9.5 cm behind the driver opening.
4. **Check the way for the air:** you must be able to run a finger all round between the cage and the wall of the bulb. Nothing may lie there except the two cables.
5. **Try the driver.** There are about 2.5 cm between the magnet and the thread. Nothing may come near the frame's openings or the cone.

## 5. Light filling and its nets

Weigh the portions into bags before you start. Press the fibre onto the hooks of the fins as you go: they hold it while you lace the thread.

| Order | Where | Net |
|---|---|---|
| 1 | **Neck of the bulb**, from behind: first the net, then 18 g of filling on it, up to the joint | **Star** (drawing E), 1.1 m: 49 mm inside the rear opening, through the holes of the five fins. The two speaker cables pass beside it |
| 2 | **Run 3**: first the net, then 14 g of filling on it | **Six-point net** (drawing D), 0.95 m: 44 mm inside the pipe. Three lines cross the pipe, three follow the wall. Nothing goes beyond this net |
| 3 | **Rear cap, dome**: the thread first, while you can still reach in | **Laced like a shoe** (drawing C, red), 1.85 m: from side to side through the five pairs of holes. Then a **diamond** (drawing C, blue), 0.75 m: from one hook of the first pair up to the eye near the joint, across to the other hook of that pair, down to the eye at the back of the dome, and home. Keep both threads hand-tight; the filling is packed round them |
| 4 | **Rear cap, lower leg and dome**: 66 g, loose, from the lower opening up to the first pair of dome hooks (the pair nearest the upper opening) | **Lower net** (drawing C, green), 0.7 m: across, along the side, across, and back |
| 5 | **Rear cap, upper leg**: 82 g, packed, from the upper opening down to the same pair of hooks | **Upper net** (drawing C, green), 0.7 m, the same way |

Each fin (drawing F) has a ramp, a hook, a hole and a notch. The filling slides in over the ramp and catches behind the hook. **Lacing:** knot the thread in the first hole, cross the pipe, go through the next hole, and finish with a knot where you began. The notch under the hook keeps the thread from slipping. The two eyes on the dome's outer wall have no hook: they only hold thread. All seven threads together take about 8 m; buy 15.

![The two thread eyes on the dome's outer wall, seen from the neck of the bulb](../renders_tl_v2/39_crown_eyes_from_the_neck.png)

Let a little filling stand proud of the joint face at both openings, about 10 mm, so that no gap opens when the cap goes on. Keep every fibre and thread **out of the silicone groove**.

## 6. Is it right?

Measure the woofer's impedance before you close anything for good ([first test](first-test.md)):

| You see | It means |
|---|---|
| a low, broad hump near 30 Hz (10–16 Ω), a dip near 45 Hz, a tall peak near 68 Hz | right |
| a sharp peak near 155 Hz, or the 30 Hz hump above 16 Ω | too little filling: add about 20 % in the cap |
| no hump near 30 Hz, only a slope | too much: take some out of the cap |

## What the rockwool does, and what it does not

- It soaks up sound that would otherwise come back through the cone from the bulb. How much has not been calculated.
- It does **not** hold the cone back at low notes: the air goes round it ([calculated](calculations.md#air-past-the-cage)). The pipe, the 35 Hz high-pass and the amplifier's own power do that ([level](electronics.md#level-no-limiter-needed)). With the pipe empty the cone travels a good deal further, so fill it before you play loud.
