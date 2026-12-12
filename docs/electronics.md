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
- Which side (left or right) each board hands to its processor when two are paired is not documented. Check it on the bench with a left/right test track before you write the programs.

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

These three players are free, open source (GPL-3.0), without advertising, and play FLAC files stored on the phone:

| App | Good for | Get it |
|---|---|---|
| **Auxio** | a light, simple player for a well-tagged local library; gapless playback, ReplayGain | [F-Droid](https://f-droid.org/packages/org.oxycblt.auxio/) · [GitHub](https://github.com/OxygenCobalt/Auxio) |
| **Gramophone** | a clean offline player with synced lyrics and ReplayGain. It uses Android's own decoders: 32-bit FLAC needs Android 14 or later | [F-Droid](https://f-droid.org/packages/org.akanework.gramophone/) · [GitHub](https://github.com/FoedusProgramme/Gramophone) |
| **PixelPlayerOSS** | the most features: brings its own FFmpeg decoder, edits tags, and can play from your own Jellyfin or Navidrome server | [F-Droid](https://f-droid.org/packages/com.lostf1sh.pixelplayeross/) · [GitHub](https://github.com/PixelPlayerHQ/PixelPlayerOSS) |

**What Bluetooth does to a FLAC file.** The phone unpacks it and compresses it again for the radio link. This board takes SBC, AAC, aptX and aptX Low Latency, and all of them lose something. aptX carries 16 bit / 48 kHz at about 350 kbit/s. So a 24-bit FLAC does not arrive as one, and the choice of player makes no difference to the sound over Bluetooth. Pick the one you like to use.

**Settings that do matter**

1. **Codec.** Play something, then open Android's *Developer options* (tap the *Build number* seven times to unlock them) → *Bluetooth audio codec*. Choose **aptX** if it is offered, otherwise **AAC**. Phones differ in what they offer. [How the menu works](https://www.androidauthority.com/android-hidden-bluetooth-codec-menu-explained-3701480/).
2. **Equaliser and bass boost off,** in the player and in the phone. The speaker's own processor already corrects the sound, and the cone has no travel left for more bass at full volume.
3. **ReplayGain on** is fine: it only evens out the loudness between albums.
4. **Pairing for stereo:** pair the two boards with each other first (TWS, as in TinySine's instructions), then pair the phone with the main one.

**Without Bluetooth's losses:** connect a USB-C audio adapter (a small DAC) to the phone and run a 3.5 mm to 2 × RCA cable from it, the left plug to the left speaker's board and the right plug to the right one's. Check on the bench which RCA input your DSP program listens to. The board turns this signal into 48 kHz digital again, but does not compress it.

None of this has been tried with the board yet.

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
