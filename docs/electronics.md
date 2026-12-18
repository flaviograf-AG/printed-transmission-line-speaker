# Amplifier, crossover and Bluetooth

> **Program the crossover before you connect the tweeter.** The board is delivered sending the full range to every output. That burns out a tweeter in moments.

## The board: TinySine TSA7802B

One board per speaker does everything: Bluetooth receiver, signal processor with the crossover, and amplifier.

| | |
|---|---|
| Amplifier | TPA3116D2, 2 × 50 W: one channel for the woofer, one for the tweeter. At 24 V about 30 W per channel into 8 Ω |
| Signal processor | Analog Devices ADAU1701, 48 kHz, programmed with SigmaStudio (free, Windows) through the USBi programmer |
| Bluetooth | 5.1 (Qualcomm QCC3031): SBC, AAC, aptX, aptX Low Latency. Two boards pair for stereo (TWS) |
| Inputs | Bluetooth, stereo 3.5 mm jack (line in). TinySine's program plays Bluetooth when it hears it, otherwise the jack. Optional, for purists: [optical, lossless over Wi-Fi](wifi-lossless.md) |
| Supply | 12–24 V DC, screw terminal or barrel jack (centre pin 2.5 mm, plus in the centre) |
| Links | [TinySine](https://www.tinysineaudio.com/products/2-x-50w-bluetooth-dsp-audio-amplifier-board-tsa7802bapt-x) · [Audiophonics](https://www.audiophonics.fr/en/amplifier-boards/tinysine-tsa7802b-p-18865.html) · [data sheet](https://www.tinyosshop.com/datasheet/TSA7802bdatasheet.pdf) · [programmer](https://www.audiophonics.fr/en/dsp-av-processors/tinysine-usbi-jtag-dsp-sigma-dsp-programmer-p-14836.html) |

Buy the plain TSA7802B, which pairs two boards for stereo (TWS); Audiophonics also lists a "party mode" version. The board is 105 × 75 mm with holes 95 × 65 mm. Two pins and two screw posts under its holes are printed into the body.

## Wiring

```
24 V DC ────────► TSA7802B ─┬─ output 1 ──────────────────► woofer  (8 Ω)
Bluetooth ──────►            └─ output 2 ──► 47 µF ────────► tweeter (8 Ω)
3.5 mm line in ─►
```

- **Find out which terminal pair is output 1**, the woofer's, before the tweeter is connected. TinySine's own program plays the same on both pairs, so load program 1 first. Connect only the woofer and play a 100 Hz tone on each pair in turn: the woofer's pair plays it, on the tweeter's pair the filter blocks it.
- **No output terminal is ground.** The outputs are bridged: never join a minus terminal to ground or to another channel's minus.
- The **47 µF non-polarised capacitor** in the tweeter's plus lead is a safety net against bass and DC. It costs about 0.5 dB at 3 kHz. Fit it before any measurement and leave it in.
- When two boards are paired, one plays left and the other right ([below](#4-stereo-pairing-tws)). Whether that signal reaches both inputs of the processor or only one is not documented. Check it on the bench with a left/right test track before you write the programs.

## Two crossover programs

Enter the values in SigmaStudio's own filter blocks. **Use program 1** ([why](../README.md#why-program-1-and-not-program-2)). Program 2 is SICA's own passive crossover, adapted to this speaker, and is the control for the first measurement.

> These values come from a calculation, not from a measurement. Two places in particular must be checked with a microphone before you trust them: 250–450 Hz and 1.3–3 kHz ([first test](first-test.md)).

### Program 1, woofer

| Stage | Filter | Frequency | Gain | Q | What it is for |
|---|---|---|---|---|---|
| 1–2 | high-pass, Butterworth 24 dB/oct (two sections) | 33 Hz | – | 0.541 and 1.307 | **protects the cone: never leave it out** |
| 3 | peaking | 40 Hz | +3 dB | 1.7 | deep bass, where the line helps |
| 4 | low shelf | 220 Hz | **0 dB** | 0.9 | your knob for the room: −3 to +2 dB |
| 5 | peaking | 170 Hz | +1.5 dB | 2.0 | a shallow dip, where the line works a little against the cone |
| 6 | peaking | 300 Hz | **−7 dB** | 3.0 | the line's peak near 270 Hz |
| 7 | high shelf | 450 Hz | −8.5 dB | 1.2 | the midrange, which this front and the waveguide lift |
| 8 | peaking | 1.8 kHz | **+4 dB** | 1.4 | the trough between 1.3 and 2 kHz |
| 9–10 | low-pass, Linkwitz–Riley 24 dB/oct (two sections) | 3.0 kHz | – | 0.707 each | crossover |

### Program 1, tweeter

| Stage | Filter | Frequency | Gain | Q |
|---|---|---|---|---|
| 1–2 | high-pass, Linkwitz–Riley 24 dB/oct (two sections) | 3.0 kHz | – | 0.707 each |
| 3 | high shelf | 10 kHz | +5 dB | 0.7 |
| 4 | level | – | −7.5 dB against the woofer | – |
| 5 | delay | – | 0 to start, then by measurement | – |

### Program 2 (SICA's crossover, adapted), what is different

Woofer stages 1–6 are the same as in program 1. Woofer stages 8–10 and the tweeter's stages copy SICA's crossover, within 0.4 dB. Stage 7 is not SICA's: it takes off what this front and the waveguide add. The tweeter's level is 1 dB lower than SICA's.

| Channel | Stage | Filter | Frequency | Gain | Q |
|---|---|---|---|---|---|
| Woofer | 7 | high shelf: this front and the waveguide | 450 Hz | −4.0 dB | 1.2 |
| Woofer | 8 | high shelf | 440 Hz | −4.08 dB | 0.696 |
| Woofer | 9 | high shelf | 4.70 kHz | −3.77 dB | 1.09 |
| Woofer | 10 | low-pass 12 dB/oct | 5.27 kHz | – | 0.324 |
| Tweeter | 1 | high-pass 12 dB/oct | 3.37 kHz | – | 2.19 |
| Tweeter | 2 | high-pass 6 dB/oct | 1.22 kHz | – | – |
| Tweeter | 3 | high shelf | 6.80 kHz | +16.6 dB | 0.57 |
| Tweeter | 4 | level | – | −16.7 dB against the woofer | – |

The −16.7 dB level and the +16.6 dB shelf belong together: enter both or neither.

**On both channels of both programs:** a common gain of **−2.4 dB**, so that the bass boost does not clip, and the fixed [level](#level-no-limiter-needed) that makes full volume 11 V.

Coefficients for 48 kHz, if you prefer to type them in, are in [`acoustic_summary.json`](../analysis/acoustic_tl_v2/acoustic_summary.json) under `dsp` and `dsp_preset_2_sica_copy` (a0 = 1; check whether your block wants a1 and a2 with the opposite sign).

![Filters](../analysis/acoustic_tl_v2/a4_dsp_filters.png)

Blue is the woofer, orange the tweeter; solid lines are program 1, dashed ones program 2. [Every line explained](../README.md#chart-4-the-crossover-filters).

## Playing from an Android phone

> Not tried with the real board yet. Makers' data was checked in December 2026.

### 1. The player

**First choice: Auxio.** Free, open source, no advertising. It plays FLAC from the phone's own storage, without gaps, and has full **ReplayGain**: albums play equally loud, and loud ones are turned down before they can overload the next stage. (ReplayGain works only if the files carry its tags.)

**Second choice: PixelPlayerOSS,** if you want an equaliser on the phone, or want to play from your own Jellyfin or Navidrome server. It brings its own FFmpeg decoder.

| App | Licence | Get it |
|---|---|---|
| **Auxio** | GPL-3.0 | [F-Droid](https://f-droid.org/packages/org.oxycblt.auxio/) · [GitHub](https://github.com/OxygenCobalt/Auxio) |
| **PixelPlayerOSS** | GPL-3.0 | [F-Droid](https://f-droid.org/packages/com.lostf1sh.pixelplayeross/) · [GitHub](https://github.com/PixelPlayerHQ/PixelPlayerOSS) |

**Correct the speaker in its own processor, not on the phone.** The crossover program is the better place for it, and it works for every source. Leave the phone's equaliser and bass boost flat: at full volume the cone has no travel left for more bass.

### 2. The Bluetooth codec: aptX

The board takes SBC, AAC, aptX and aptX Low Latency. Bluetooth always compresses the music again: aptX carries it at 16 bit and about 350 kbit/s. A FLAC file is a clean starting point, but it does not arrive untouched.

- **Nothing to set on most phones.** Android prefers aptX to AAC and SBC when both sides have it ([Android's own order](https://source.android.com/docs/core/connect/bluetooth/services)). Most phones since Android 8 have aptX, but each maker decides.
- **To check:** Settings → Bluetooth → the gear beside *TSA7802B*. Look for **HD audio: aptX** and switch it on. If that line is missing, look under *Developer options* → *Bluetooth audio codec* ([how](https://www.androidauthority.com/android-hidden-bluetooth-codec-menu-explained-3701480/)).
- **No aptX on your phone?** AAC is the next best.

**aptX Low Latency is only for films and games.** It sounds the same as aptX. The sound arrives about 0.04 s late instead of roughly 0.15 s. Hardly any current phone has it: newer ones have aptX Adaptive, which this board does not understand, and fall back to plain aptX. If you need it, use a USB-C transmitter that has aptX **Low Latency** by name:

| Transmitter | aptX Low Latency? |
|---|---|
| [Creative BT-W3](https://za.creative.com/p/speakers/creative-bt-w3) | **Yes**, and it is the codec it tries first. An older model: check that it is still sold, and that it works with your phone |
| [Creative BT-W5](https://en.creative.com/p/speakers/creative-bt-w5) | **No.** Its low-latency mode is aptX Adaptive, which this board lacks |
| [Sennheiser BTD 600](https://support.sennheiser-hearing.com/hc/en-nl/articles/38318185386909-BTD-600-Specifications) | **Not according to Sennheiser,** who list SBC, aptX and aptX Adaptive. Some shops say otherwise |

### 3. Volume

**With a volume knob on the board:** set the phone to 90–100 % and use the knob. If the phone turns the signal down itself, some of the 16 bits are lost on the way.

- **Start with the knob at its lowest.** With the phone at 100 % the speaker can play at full volume at once. Set the [level](#level-no-limiter-needed) first.
- The knob is a 10 kΩ potentiometer on the board's POT port (5–20 kΩ fit): its ends on pin 1 (3.3 V) and pin 6 (ground), its middle pin on pin 5, the main volume ([data sheet, 6.5](https://www.tinyosshop.com/datasheet/TSA7802bdatasheet.pdf)).
- **The knob needs a place in your crossover program.** Pin 5 leads to an input of the DSP chip (ADC0). The board's own program ignores it; TinySine's second program for this board, "with external POTs", reads it as the main volume (the data sheet's word) and sets the total volume at the end, after the filters. Add the same to programs 1 and 2: a volume control that reads ADC0, with 0 dB as its highest position, in the same place: one block with two channels at the end, the woofer's path through one and the tweeter's through the other. Without it the knob does nothing.
- Each speaker has its own knob: set both alike, or the stereo image moves to one side.

**Without a knob:** use the phone's volume or the board's VOL+ / VOL− buttons, and **do not** leave the phone at 100 %. The loss is small. Android normally sends the music at full level and the volume setting separately, if the receiver can handle that.

### 4. Stereo pairing (TWS)

1. Hold **S1 + S3** for one second on the first board (master), and **S1 + S2** on the second (slave). S2 + S3 ends the pairing; S1 held for 6 seconds forgets it. If two fingers do not reach the buttons with the board in place, the BUTTONS port takes three external push buttons for the same keys: Play/Pause (S1), VOL− (S2), VOL+ (S3) ([data sheet, 6.4](https://www.tinyosshop.com/datasheet/TSA7802bdatasheet.pdf)). Its plug is reached from above.
2. Pair the phone with the **master only**.
3. This board's data sheet only says that both then play. That one plays left and the other right is from the manual of TinySine's sister board ([TSA7800B](https://www.tinyosshop.com/datasheet/tsa7800bdatasheet.pdf)). Neither says which is which: play a left/right test track and swap the speakers if needed.

### 5. Antenna

The speaker is plastic and the bay is open, so the version with the antenna **on the board** should do. Metal and thick wood weaken the signal, and the music then stutters. If you put the board in such a box, ask for a version with an external antenna (U.FL or SMA). We could not confirm which versions are sold at the moment.

### Without Bluetooth's losses

**Digital all the way, optional and for purists:** [lossless over Wi-Fi](wifi-lossless.md), with a streamer and an optical module in each speaker.

**Cheap, but through an analogue cable:** connect a USB-C audio adapter (a small DAC) to the phone, a 3.5 mm splitter (one in, two out) to the adapter, and a 3.5 mm stereo cable from the splitter to each board's line-in jack. Both boards then get left and right: let each speaker's program use only its own side, input 0 or 1 of the DSP chip, and check on the bench which is which. The board turns this signal into 48 kHz digital again, but does not compress it.

## Level: no limiter needed

**One fixed level, set once, holds the whole speaker at 11 V at most, about 15 W for the woofer. By calculation the cone then stays within its 4.5 mm, and the sound keeps the same balance at every volume.** It is a constant, not a limiter: it does nothing to the music. Both programs need it.

| With everything turned all the way up | Level set to 11 V | Level not set: the amplifier's whole 15.5 V | What SICA allows |
|---|---|---|---|
| Cone travel | **4.5 mm** | 6.3 mm; 8 mm if the amplifier is badly overdriven (clipping) | 4.5 mm: distortion reaches 10 % (*X max*). 8 mm: motor or suspension has lost half its strength (*X var*) |
| Woofer power | about 15 W | about 30 W | 120 W |
| Voltage at the tweeter, at 5 kHz (at 10 kHz) | 3 V (5 V) | 5 V (7 V) | 15 V (21.5 V) from SICA's own crossover at the rated 120 W |

**How to set it:**

1. Bypass all filters, woofer connected, tweeter **not** connected. Turn the volume knob, if there is one, and the phone all the way up. **Play nothing but the test tone in this state, no music.**
2. Play a 100 Hz sine at −20 dBFS and measure the AC voltage **between the two woofer terminals** with a true-RMS meter. Times ten is the board's full-scale voltage, *V*.
3. Add a fixed level of **20 · log10(11 ÷ *V*) dB** to both channels. For 20 V that is −5.2 dB, for 15.5 V −3.0 dB. (If *V* is 11 or less, there is nothing to do.)
4. Check: the same tone must now give **1.1 V**.
5. Turn the volume down. Switch the filters back on, with their common gain of −2.4 dB. Only now connect the tweeter.

**This level is the ceiling of the volume knob.** The knob carries no sound: the processor reads its position and turns the volume. Make the level a gain block of its own, beside the knob's volume control, and let the knob's control end at 0 dB. A digital signal cannot be louder than full scale. So 11 V is the most there is, with any source, with the phone at 100 % and the knob fully up, and also without a knob.

**What else protects the drivers:**

- **The high-pass filters.** Woofer 33 Hz, tweeter 3 kHz. Without the first one, full volume at 25 Hz swings the cone past 8 mm. So never play loud before the program is loaded, and connect the tweeter last.
- **The filling.** With twice the filling the cone travels 5.0 mm: the bass gets a little dirty, but nothing breaks. With an empty pipe it travels 7 mm, or nearly 10 mm if the level is not set either. **Play loud only when the filling is in.**
- **The room knob** (stage 4, 220 Hz): if you turn it above 0 dB, take the same number of dB off the level. Below 0 dB nothing changes.

## Why these values

- **3 kHz** is SICA's lowest recommended crossover for this tweeter. With these filters the two are equally loud near 2.3 kHz (program 1) and 2.1 kHz (program 2): the waveguide no longer weakens the tweeter below 3 kHz, so it is heard a little below its filter. Its signal there is the same as before, and less than from SICA's own crossover.
- **+1.5 dB at 170 Hz:** the mouth works a little against the cone there ([calculated](calculations.md#the-shallow-dip-around-170-hz)). Do not use this filter against deeper dips in your room: they come from floor and walls, and more level does not fill them.
- **−7 dB at 300 Hz:** the mouth of the line plays in step with the cone there, and the shelf below adds a little of its own. The [dense filling at the start of the rear cap](padding.md#1-where) takes off part of that peak, this filter the rest.
- **−8.5 dB above 450 Hz:** without any filter the midrange is about 9 dB louder than the bass. SICA's driver, the narrow front and the waveguide each add their share.
- **+4 dB at 1.8 kHz:** it fills what SICA's woofer and the crossover's low-pass take away between 1.3 and 2 kHz. While the waveguide began at the driver's frame, this filter sat at 3 kHz with +5 dB, because the edge's echo also took level away near 2.3 kHz.
- **High-pass at 33 Hz, +3 dB at 40 Hz:** the two are set together so that at full volume (11 V) the cone comes close to its 4.5 mm limit near 37 Hz and near 55 Hz, and, by this estimate, stays under it everywhere. The boost sits where the line carries the cone. It is fairly narrow on purpose: a wider one also lifts 60 Hz, where the bass is strong anyway. Below that the line no longer helps and the cone would only swing, so the high-pass starts early. More boost, or a lower high-pass, would take the cone past the limit or lower the maximum loudness.
- **Tweeter −7.5 dB, +5 dB above 10 kHz:** this puts the treble half way between SICA's own crossover, which is bright here, and a darker first version of this program. From 5 to 12 kHz the estimate is then centred on the midrange. It is also the easiest thing to set by taste: ± 1 dB at the tweeter's level is clearly audible.
- **They hold from straight in front to 20° beside the axis** ([placement](placement.md#angle-turn-and-tilt)). Further to the side the range from 1.3 to 3 kHz gets weaker. Do not try to fill that: it would be too loud in front.
- The loudest steady bass is about 95 dB at 1 m from 50 Hz up, 92 dB at 45 Hz.
- More in [calculations](calculations.md).
