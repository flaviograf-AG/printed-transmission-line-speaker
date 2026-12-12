# First test

You need a calibrated USB measurement microphone, [REW](https://www.roomeqwizard.com/), an impedance jig (a resistor and a cable for REW, or a DATS), and a true-RMS multimeter. Keep the tweeter disconnected until step 3.

1. **Woofer impedance, speaker assembled, board disconnected.** This checks the padding.
   - Expect a dip at 35–40 Hz between a peak near 25 Hz (about 9 Ω) and one near 67 Hz (16–17 Ω), and nothing sharp near 155 Hz.
   - A sharp peak near 155 Hz: too little filling, add about 20 % in the cap.
   - The 67 Hz peak under 13 Ω: too much filling.

   ![Impedance](../analysis/acoustic_tl_v2/a3_impedance.png)
2. **Load program 1** and set the [limiters](electronics.md#limiters).
3. **Connect the tweeter** through its capacitor.
4. **Microphone at 1 m, height of the driver.** Woofer alone, then tweeter alone, at 0°, 15° and 30° to one side; average the three. Also 10° above the axis, and 45° and 60° to the side. Repeat with program 2.
   - A dip near 2.2–2.7 kHz that shows **only on the axis** comes from the waveguide's round rim. Do not equalise it.
   - Set the tweeter's level and its 9 kHz shelf from the averaged curve.
5. **Delay**, measured at 15° to the side. Turn the tweeter's polarity round. Step its delay by 0.021 ms (one sample) until the notch at the crossover is deepest, near 2.2–2.5 kHz. If delaying the woofer deepens it instead, put the delay there. Turn the polarity back.
6. **Bass, at the listening seat.** Set the 220 Hz shelf between 0 and +2 dB by ear and by measurement.
7. **With and without the protector:** expect a small ripple above 8 kHz with it on.

## What you may find

| You see or hear | Likely cause | Change |
|---|---|---|
| Bass weak, whistle or hiss | an air leak | [sealing](sealing.md#test-it) |
| Bass too strong, boomy | the room | lower the 220 Hz shelf; more distance to the walls |
| Hard, distorted bass when loud | the cone is past 4.5 mm | less volume, a woofer limiter, or the high-pass at 35 Hz |
| Hole or hump between 1.5 and 3.5 kHz that stays at 15° | delay or polarity | repeat step 5 |
| Ripple between 1 and 3 kHz that still shows 10° above the axis | the waveguide's rim | as a trial, stick 15–20 mm of felt on the outer 50–60 mm of the flare and measure again |
| Midrange forward around 1 kHz | the waveguide adds level there | deepen the 550 Hz shelf by 1–2 dB |
| Hiss from the tweeter in silence | amplifier noise | a small resistor pad before the tweeter, and its level raised to match |
| Rattle | loose thread or cable | pull the nets tight; fix the cable |
