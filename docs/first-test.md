# First test

You need a calibrated USB measurement microphone, [REW](https://www.roomeqwizard.com/), an impedance jig (a resistor and a cable for REW, or a DATS), and a true-RMS multimeter. Keep the tweeter disconnected until step 3.

1. **Woofer impedance, speaker assembled, board disconnected.** This checks the padding.
   - Expect a low, broad hump near 26 Hz (about 12 Ω), a dip near 40 Hz (about 8.5 Ω) and a tall peak near 66 Hz (60–68 Ω by calculation; losses in a real speaker make it lower). Nothing sharp near 155 Hz.
   - A sharp peak near 155 Hz, or the 26 Hz hump above 16 Ω: too little filling (about half), add about 20 % in the cap.
   - No hump near 26 Hz at all, only a slope: too much filling (about double).

   ![Impedance](../analysis/acoustic_tl_v2/a3_impedance.png)
2. **Load program 1** and set both [limiters](electronics.md#limiters), woofer and tweeter.
3. **Connect the tweeter** through its capacitor.
4. **Microphone at 1 m, height of the driver.** Woofer alone, then tweeter alone, at 10°, 15° and 20° to one side, the angle you will [sit at](placement.md#angle-turn-and-tilt); average the three. Also at 0°, 30°, 45° and 60°. Repeat with program 2.
   - **250–450 Hz:** move the microphone close to the cone and then to the mouth as well, because the room disturbs this range at 1 m. If a peak is left near 280 Hz, adjust the 290 Hz filter (frequency first, then depth).
   - **1.3–3 kHz:** set the 2.6 kHz filter from the averaged curve.
   - A dip near 2.1–2.5 kHz that shows **only within about 10° of the axis** comes from the waveguide's round rim. Do not equalise it.
   - Set the tweeter's level and its 9 kHz shelf from the averaged curve.
5. **Delay**, measured at 15° to the side. Turn the tweeter's polarity round. Step its delay by 0.021 ms (one sample) until the notch at the crossover is deepest, near 2.8 kHz with program 1 (2.1 kHz with program 2). If delaying the woofer deepens it instead, put the delay there. Turn the polarity back.
6. **Bass, at the listening seat.** Set the 220 Hz shelf between −3 and +2 dB by ear and by measurement. It starts at 0.
7. **With and without the protector:** expect a small ripple above 8 kHz with it on.

## What you may find

| You see or hear | Likely cause | Change |
|---|---|---|
| Bass weak, whistle or hiss | an air leak | [sealing](sealing.md#test-it) |
| Bass too strong, boomy | the room | lower the 220 Hz shelf; more distance to the walls |
| Hard, distorted bass when loud | the cone is past 4.5 mm | check the [woofer limiter](electronics.md#limiters) and set it lower, or the high-pass at 35 Hz |
| Hole or hump between 1.5 and 3.5 kHz that stays at 15° | delay or polarity | repeat step 5 |
| Ripple between 1 and 3 kHz that still shows at 15–20° beside the axis | the waveguide's rim | as a trial, stick 15–20 mm of felt on the outer 50–60 mm of the flare and measure again |
| Boxy or hollow lower midrange | a peak left near 280 Hz, or a dip near 400 Hz | the 290 Hz filter; check the [dense filling](padding.md#1-where) at the start of the cap |
| Midrange forward around 1 kHz | the waveguide adds more level than calculated | deepen the 400 Hz shelf by 1–2 dB |
| Hiss from the tweeter in silence | amplifier noise | a small resistor pad before the tweeter, and its level raised to match |
| Rattle | loose thread or cable | pull the nets tight; fix the cable |
