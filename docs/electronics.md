# Amplifier, crossover and Bluetooth

> **Program the crossover before you connect the tweeter.** The board is delivered sending the full range to every output. That burns out a tweeter in moments.

## The board: TinySine TSA7804B

One board per speaker does everything: Bluetooth receiver, signal processor with the crossover, and amplifier.

| | |
|---|---|
| Amplifier | 2 × TPA3116D2, 4 × 50 W. At 24 V about 30 W per channel into 8 Ω |
| Signal processor | Analog Devices ADAU1701, 48 kHz, programmed with SigmaStudio (free, Windows) through the USBi programmer |
| Bluetooth | 5.0: SBC, AAC, aptX, aptX Low Latency. Two boards pair as left and right (TWS) |
| Inputs | Bluetooth, stereo RCA |
| Supply | 12–24 V DC, screw terminal or barrel jack |
| Links | [TinySine](https://www.tinysineaudio.com/products/4-x-50w-bluetooth-dsp-amplifier-board-tsa7804bapt-x) · [Audiophonics](https://www.audiophonics.fr/en/amplifier-boards/tinysine-tsa7804b-p-19161.html) · [programmer](https://www.audiophonics.fr/en/dsp-av-processors/tinysine-usbi-jtag-dsp-sigma-dsp-programmer-p-14836.html) |

Buy the version that offers TWS pairing. A bay of 135 × 92 mm with holes 125 × 82 mm is printed into the body for it.

## Wiring

```
24 V DC ─► TSA7804B ─┬─ output 1 ────────────────────────► woofer  (8 Ω)
Bluetooth ─►         ├─ output 2 ──► 47 µF ──────────────► tweeter (8 Ω)
RCA ───────►         └─ outputs 3 and 4: free
```

- **No output terminal is ground.** The outputs are bridged: never join a minus terminal to ground or to another channel's minus.
- The **47 µF non-polarised capacitor** in the tweeter's plus lead is a safety net against bass and DC. It costs about 0.5 dB at 3 kHz. Fit it before any measurement and leave it in.
- When two boards are paired, one plays left and the other right ([below](#4-stereo-pairing-tws)). Whether that signal reaches both inputs of the processor or only one is not documented. Check it on the bench with a left/right test track before you write the programs.

## Two crossover programs

Enter the values in SigmaStudio's own filter blocks. Program 1 is the starting point. Program 2 copies SICA's own passive crossover and is the control for the first measurement.

### Program 1, woofer

| Stage | Filter | Frequency | Gain | Q |
|---|---|---|---|---|
| 1–2 | high-pass, Butterworth 24 dB/oct (two sections) | 30 Hz | – | 0.541 and 1.307 |
| 3 | peaking | 50 Hz | +3 dB | 0.7 |
| 4 | low shelf | 220 Hz | +2 dB | 0.9 |
| 5 | high shelf | 550 Hz | −8 dB | 0.55 |
| 6–7 | low-pass, Linkwitz–Riley 24 dB/oct (two sections) | 3.0 kHz | – | 0.707 each |

### Program 1, tweeter

| Stage | Filter | Frequency | Gain | Q |
|---|---|---|---|---|
| 1–2 | high-pass, Linkwitz–Riley 24 dB/oct (two sections) | 3.0 kHz | – | 0.707 each |
| 3 | high shelf | 9.0 kHz | +5 dB | 0.7 |
| 4 | level | – | −6.5 dB against the woofer | – |
| 5 | delay | – | 0 to start, then by measurement | – |
| 6 | limiter | – | about 4 V at the tweeter | – |

### Program 2 (SICA's crossover), what is different

Woofer stages 1–4 are the same.

| Channel | Stage | Filter | Frequency | Gain | Q |
|---|---|---|---|---|---|
| Woofer | 5 | high shelf | 440 Hz | −4.08 dB | 0.696 |
| Woofer | 6 | high shelf | 4.70 kHz | −3.77 dB | 1.09 |
| Woofer | 7 | low-pass 12 dB/oct | 5.27 kHz | – | 0.324 |
| Tweeter | 1 | high-pass 12 dB/oct | 3.37 kHz | – | 2.19 |
| Tweeter | 2 | high-pass 6 dB/oct | 1.22 kHz | – | – |
| Tweeter | 3 | high shelf | 6.80 kHz | +16.6 dB | 0.57 |
| Tweeter | 4 | level | – | −15.7 dB against the woofer | – |

The −15.7 dB level and the +16.6 dB shelf belong together: enter both or neither.

**On both channels of both programs:** a common gain of **−5 dB**, so that the bass boost does not clip.

Coefficients for 48 kHz, if you prefer to type them in, are in [`acoustic_summary.json`](../analysis/acoustic_tl_v2/acoustic_summary.json) under `dsp` and `dsp_preset_2_sica_copy` (a0 = 1; check whether your block wants a1 and a2 with the opposite sign).

![Filters](../analysis/acoustic_tl_v2/a4_dsp_filters.png)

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
- **To check:** Settings → Bluetooth → the gear beside *TSA7804B*. Look for **HD audio: aptX** and switch it on. If that line is missing, look under *Developer options* → *Bluetooth audio codec* ([how](https://www.androidauthority.com/android-hidden-bluetooth-codec-menu-explained-3701480/)).
- **No aptX on your phone?** AAC is the next best.

**aptX Low Latency is only for films and games.** It sounds the same as aptX. The sound arrives about 0.04 s late instead of roughly 0.15 s. Hardly any current phone has it: newer ones have aptX Adaptive, which this board does not understand, and fall back to plain aptX. If you need it, use a USB-C transmitter that has aptX **Low Latency** by name:

| Transmitter | aptX Low Latency? |
|---|---|
| [Creative BT-W3](https://za.creative.com/p/speakers/creative-bt-w3) | **Yes**, and it is the codec it tries first. An older model: check that it is still sold, and that it works with your phone |
| [Creative BT-W5](https://en.creative.com/p/speakers/creative-bt-w5) | **No.** Its low-latency mode is aptX Adaptive, which this board lacks |
| [Sennheiser BTD 600](https://support.sennheiser-hearing.com/hc/en-nl/articles/38318185386909-BTD-600-Specifications) | **Not according to Sennheiser,** who list SBC, aptX and aptX Adaptive. Some shops say otherwise |

### 3. Volume

**With a volume knob on the board:** set the phone to 90–100 % and use the knob. If the phone turns the signal down itself, some of the 16 bits are lost on the way.

- **Start with the knob at its lowest.** With the phone at 100 % the speaker can play at full power at once. Set the [limiters](#limiters) first.
- The knob is a 10 kΩ potentiometer on the board's POT port.
- **The knob needs a place in your crossover program.** On TinySine's sister board the port leads to an input of the DSP chip (ADC1), and the program does the rest ([TSA7800B manual, 6.5](https://www.tinyosshop.com/datasheet/tsa7800bdatasheet.pdf)). Expect the same here. So add a volume control that reads this input to programs 1 and 2. Without it the knob does nothing.
- Each speaker has its own knob: set both alike, or the stereo image moves to one side.

**Without a knob:** use the phone's volume or the board's VOL+ / VOL− buttons, and **do not** leave the phone at 100 %. The loss is small. Android normally sends the music at full level and the volume setting separately, if the receiver can handle that.

### 4. Stereo pairing (TWS)

1. Hold **S1 + S3** for one second on the first board (master), and **S1 + S2** on the second (slave). S2 + S3 ends the pairing.
2. Pair the phone with the **master only**.
3. In this mode one board plays the left channel and the other the right, according to the sister board's manual. It does not say which is which: play a left/right test track and swap the speakers if needed.

### 5. Antenna

The speaker is plastic and the bay is open, so the version with the antenna **on the board** should do. Metal and thick wood weaken the signal, and the music then stutters. If you put the board in such a box, ask for a version with an external antenna (U.FL or SMA). We could not confirm which versions are sold at the moment.

### Without Bluetooth's losses

Connect a USB-C audio adapter (a small DAC) to the phone and run a 3.5 mm to 2 × RCA cable from it: the left plug to the left speaker's board, the right plug to the right one's. Check on the bench which RCA input your DSP program listens to. The board turns this signal into 48 kHz digital again, but does not compress it.

## Limiters

1. Bypass all filters, woofer connected. Play a 100 Hz sine at −20 dBFS and measure the AC voltage **between the two woofer terminals** with a true-RMS meter. Times ten is the board's full-scale voltage, *V*.
2. Tweeter limiter: 20 · log10(4 ÷ *V*) dBFS, about 4 V at the tweeter.
3. Woofer limiter, if *V* is above 15.5: 20 · log10(15.5 ÷ *V*) dBFS.
4. Switch the filters back on. Only now connect the tweeter.

## Why these values

- 3 kHz is SICA's lowest recommended crossover for this tweeter. With these filters the two are equally loud near 2.2–2.5 kHz, as with SICA's own crossover.
- The −8 dB shelf removes the midrange's extra level, which every box with a narrow front has.
- The +3 dB at 50 Hz uses up the cone's travel exactly at the amplifier's limit. Any more bass boost only lowers the maximum loudness.
- More in [calculations](calculations.md).
