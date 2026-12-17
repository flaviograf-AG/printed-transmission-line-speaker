# First test

You need a calibrated USB measurement microphone, [REW](https://www.roomeqwizard.com/), an impedance jig (a resistor and a cable for REW, or a DATS), and a true-RMS multimeter. Keep the tweeter disconnected until step 3.

1. **Woofer impedance, speaker assembled, board disconnected.** This checks the padding.
   - Expect a low, broad hump near 30 Hz (about 12 Ω), a dip near 45 Hz (about 10 Ω) and a tall peak near 68 Hz (61–73 Ω by calculation; losses in a real speaker make it lower). Nothing sharp near 155 Hz.
   - A sharp peak near 155 Hz, or the 30 Hz hump above 16 Ω: too little filling (about half), add about 20 % in the cap.
   - No hump near 30 Hz at all, only a slope: too much filling (about double).

   ![Impedance](../analysis/acoustic_tl_v2/a3_impedance.png)

   Your curve should look like the blue one. [What the other lines mean](../README.md#chart-3-the-woofers-impedance).
2. **Load program 1** and set the [level](electronics.md#level-no-limiter-needed) once, so that full volume is 11 V. There is no limiter to set.
3. **Connect the tweeter** through its capacitor. (With the optional [Wi-Fi input for purists](wifi-lossless.md#first-test), do its own checks first.)
4. **Microphone at 1 m, height of the driver.** Woofer alone, then tweeter alone, at 10°, 15° and 20° to one side, the angle you will [sit at](placement.md#angle-turn-and-tilt); average the three. Also at 0°, 30°, 45° and 60°. Repeat with program 2.
   - **100–250 Hz:** the room disturbs this range most. Judge the 170 Hz filter only with the microphone close to the cone and close to the mouth. If cone and mouth together show no dip there without it, set it to 0 dB.
   - **250–450 Hz:** move the microphone close to the cone and then to the mouth as well, because the room disturbs this range at 1 m. If a peak is left near 270 Hz, adjust the 300 Hz filter (frequency first, then depth).
   - **1.3–2 kHz:** set the 1.8 kHz filter from the averaged curve.
   - A dip near 2.3 kHz that shows **only straight in front** would be an echo from the waveguide's edge. The calculation leaves less than 1 dB of it: do not equalise it. If it is deeper than 3 dB, the calculation was wrong: please report it.
   - Set the tweeter's level and its 10 kHz shelf from the averaged curve.
5. **Delay**, measured at 15° to the side. Turn the tweeter's polarity round. Step its delay by 0.021 ms (one sample) until the notch at the crossover is deepest, near 2.3 kHz with program 1 (2.1 kHz with program 2). If delaying the woofer deepens it instead, put the delay there. Turn the polarity back.
6. **Bass, at the listening seat.** Set the 220 Hz shelf between −3 and +2 dB by ear and by measurement. It starts at 0.
7. **With and without the protector:** expect a small ripple above 8 kHz with it on.

## What you may find

| You see or hear | Likely cause | Change |
|---|---|---|
| Bass weak, whistle or hiss | an air leak | [sealing](sealing.md#test-it) |
| Bass too strong, boomy | the room | lower the 220 Hz shelf; more distance to the walls |
| Hard, distorted bass when loud | the cone is past 4.5 mm: level not set, or the filling missing or too much | check the [level](electronics.md#level-no-limiter-needed) (11 V at full volume) and that the 33 Hz high-pass is on; then take 1–2 dB off the level, or move the high-pass up to 40 Hz |
| Hole or hump between 1.5 and 3.5 kHz that stays at 15° | delay or polarity | repeat step 5 |
| Ripple between 1 and 3 kHz that still shows at 15–20° beside the axis | the waveguide's edge | as a trial, stick 10–15 mm of felt on the bent edge of the petals and measure again |
| Boxy or hollow lower midrange | a peak left near 270 Hz, or a dip near 400 Hz | the 300 Hz filter; check the [dense filling](padding.md#1-where) at the start of the cap |
| Midrange forward around 1 kHz | the waveguide adds more level than calculated | deepen the 450 Hz shelf by 1–2 dB |
| Hiss from the tweeter in silence | amplifier noise | a small resistor pad before the tweeter, and its level raised to match |
| Rattle | loose thread or cable | pull the nets tight; fix the cable |
