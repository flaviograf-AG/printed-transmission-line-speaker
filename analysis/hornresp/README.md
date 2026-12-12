# The speaker in Hornresp

[Hornresp](http://www.hornresp.net/) is a free Windows program by David McBean for horns and transmission lines. It draws the response and the ohms over the whole range, and you can try other lengths, areas and fillings by moving sliders. These files let you open this speaker in it.

| File | What it is |
|---|---|
| `record_filled.txt` | the speaker with the filling as planned: **start here** |
| `record_empty.txt`, `record_half.txt`, `record_double.txt` | the same with no filling, half and twice the planned resistance |
| `result_….txt` | what Hornresp 60.00 gave: sound level (`spl`), ohms (`ze`), cone travel (`xd`) |
| `hornresp_check.json`, `hornresp_chart.png` | the comparison with this project's own simulation, made by [`check_hornresp.py`](../check_hornresp.py) |

## Open it

1. Copy the `record_….txt` files into the folder `Import` of your Hornresp folder.
2. In Hornresp: **File → Import → Hornresp Record**, choose `record_filled.txt`, **Open**. Ignore the red note "S1 < Sd"; it is only a hint.
3. **Tools → Loudspeaker Wizard**. At "Do you want to mask chamber resonances?" answer **No**.
4. Bottom left, choose **Power** (sound level), **Impedance** (ohms) or **Displacement** (cone travel).
5. In the box beside it, choose **Filling**. The sliders now change the wool: `Fr1` is its resistance to the air, `Tal1` how much of the piece it fills. **Horn S1 - S4** and **Horn S4 - S5** hold the areas and lengths of the pipe.

**The filling counts only inside the wizard** (the title turns pink). The button *Calculate* in the main window shows the empty pipe.

## What to keep in mind

- Hornresp takes four tapered pieces; this pipe was measured at 74 places. The four pieces were fitted so that the filled speaker comes out nearly the same (within 0.6 dB). With an empty pipe the narrow spikes above 150 Hz sit a little off.
- Not in it: the waveguide, the tweeter, the crossover programs, and SICA's measured coil (Hornresp uses the plain 0.44 mH).
- Mouth and cone count as equally far away.
