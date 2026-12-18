# Option for purists: lossless over Wi-Fi

> **Optional. This page is for purists who want a lossless source.** The standard speaker, with Bluetooth, is complete without it. Cabinet, driver, padding and crossover stay the same.
>
> **Not built or tried yet,** like the rest of this speaker. It is put together from the makers' data, and the fit was checked in the 3D model only. Prices and shops were checked in December 2026.

**In short:** one Wi-Fi streamer (WiiM Pro) feeds both speakers through optical cables. In each speaker a small optical input module takes the place of the Bluetooth module on the amplifier board. Nothing is compressed, and no analogue cable or analogue input is used. It adds about 210 (CHF, EUR or USD, they are close) to a **pair**, before shipping.

You can still play by Bluetooth: the streamer accepts it from any phone (SBC and AAC). You **switch in its app**, not inside the speaker.

[What bit-perfect means here](#what-bit-perfect-means-here) · [Parts](#parts) · [Connections](#connections) · [Fitting the module](#fitting-the-module) · [Crossover program](#crossover-program) · [Volume](#volume-read-this-before-you-switch-on) · [Streamer settings](#streamer-settings) · [First test](#first-test) · [If Bluetooth has to stay in the speaker](#if-bluetooth-has-to-stay-in-the-speaker) · [What was not chosen](#what-was-not-chosen) · [Open points](#open-points)

## What bit-perfect means here

| Part of the way | What happens to the music |
|---|---|
| Music service or your own files → streamer, by Wi-Fi or network cable | **nothing**, if the service sends lossless |
| Streamer → splitter → speaker, by optical cable | **nothing**, with the [settings below](#streamer-settings), up to 24 bit / 96 kHz |
| Optical module in the speaker | converted once to **16 bit / 48 kHz**, digitally, with dither |
| Signal processor | the crossover: every speaker with a digital crossover calculates here |
| Amplifier | becomes analogue once, after the crossover, as it must for any loudspeaker |

So the signal is **bit-perfect up to the speaker's optical input, and not beyond**. Two things follow:

- **High-resolution files bring no benefit.** The module's chip is set to 16 bit at its output, and the processor runs at 48 kHz. CD quality (16 bit / 44.1 kHz) is all this speaker can use.
- **The gain is the missing Bluetooth compression.** aptX carries about 350 kbit/s, a CD 1411 kbit/s. Expect a small difference to good aptX, not a new speaker. The 16 bits are no weakness: their noise lies at about 5 dB at 1 m by our estimate, below a quiet room.

How we know about the 16 bits: the maker's photo shows three 1.00 kΩ setting resistors on the module. In the [data sheet of its converter chip, CS8421](https://statics.cirrus.com/pubs/proDatasheet/CS8421_F7.pdf) (tables 1–3) that value means 16-bit I²S at the output. [Audiophonics](https://www.audiophonics.fr/en/interface-modules/tinysine-toslinkbee-interface-module-spdif-optical-to-i2s-dir9001-cs8421-24bit-96khz-p-18397.html) lists the same.

## Parts

For a **pair** of speakers, on top of the [standard list](../README.md#everything-else-to-buy-with-links). Links marked † come from a shop that refuses automated checks; they were opened in a browser. ‡: price and stock were read in the shop's search list, not on the product page.

| Item | Pieces | Price each | Link |
|---|---|---|---|
| **Streamer**: WiiM **Pro** (power adapter and one optical cable are in the box) | 1 | CHF 139 | [WiiM](https://www.wiimhome.com/wiimpro/overview) · [Swiss prices](https://www.toppreise.ch/price-comparison/Network-players-streamers/WIIM-Pro-p754655) · [manual](https://www.wiimhome.com/langPdf/en/WiiM%20Pro%20UM.pdf) |
| **Optical input module**: TinySine **TOSLINKBee** | 2 | €12.90 / $13.80 | [TinySine](https://www.tinysineaudio.com/products/toslinkbee-spdif-to-i2s-digital-audio-receiver-module)† · [Audiophonics](https://www.audiophonics.fr/en/interface-modules/tinysine-toslinkbee-interface-module-spdif-optical-to-i2s-dir9001-cs8421-24bit-96khz-p-18397.html) (last pieces when checked) |
| **Optical splitter**, 1 in, 2 out, **with its own power adapter**: Nedis | 1 | €19.95 | [Lauermann](https://www.lauermann.at/Audio-Video/Toslink/Toslink-Splitter-Aktiv-1xIn-2xAus-S-PDIF::9506.html) (one left when checked; others of this kind will do) |
| **Optical cable** (TOSLINK plug to TOSLINK plug), splitter to speaker, 5 m or the length you need | 2 | €8.50 | [Reichelt, 5 m](https://www.reichelt.com/de/en/shop/product/toslink_cable_toslink_plug_5_m-327626)‡ · [1 m](https://www.reichelt.com/de/en/shop/product/toslink_cable_toslink_plug_1_m-327623)‡ |
| **Volume knob**: TinySine TSA1300, 10 kΩ on a small board of 60 × 35 mm, and a cap for its shaft. Only for [volume by knob](#volume-read-this-before-you-switch-on) | 2 | $2.95 + $1.95 | [TinySine](https://www.tinysineaudio.com/products/small-potentiometer-module-tsa1300)† |

You also need side cutters, and the **USBi programmer** that is already on the standard list.

The amplifier board is the same TSA7802B. Keep its Bluetooth module: with it you can go back at any time. A phone and a Wi-Fi network are assumed, and a music service with lossless sound or your own FLAC files.

**The splitter's highest sampling rate is not stated by the seller.** CD quality passes any of them. If the sound drops out with high-resolution music, set the streamer's output to 48 kHz: the speaker loses nothing by it.

## Connections

```
Wi-Fi ─► WiiM Pro ─ optical cable ─► splitter ─┬─ optical cable ─► LEFT speaker:  module ─► processor, input "I2S left"
                                               └─ optical cable ─► RIGHT speaker: module ─► processor, input "I2S right"
```

- Both speakers get the whole stereo signal. **Each speaker's own program picks its side.** Bluetooth's left/right pairing (TWS) is not used.
- Each speaker needs its power supply as before. The optical cables carry no electricity, so they cannot cause hum.
- Use **one streamer for both speakers**. Two streamers in a group would also work, but WiiM limits [groups](https://faq.wiimhome.com/en/support/solutions/articles/72000644202-how-to-use-wiim-multi-room-music-to-enhance-your-listening-experience) to 48 kHz / 16 bit, and each speaker would then depend on its own Wi-Fi link.
- Do not bend the optical cables sharply.

## Fitting the module

The bay was designed for the board with its Bluetooth module. The optical socket looks out to the left, at the board's left edge, and **one thin guard bar stands in its way**. Cut that one out. The printed parts stay the same for both versions, so you can decide later.

![Bar to cut out](images/wifi_module_fit.png)

*The left side of the amplifier bay. Red: the bar to cut out. Blue: the optical module. Orange: plug and cable. Green: the amplifier board.*

1. **Cut the middle guard bar** with side cutters: once at the floor, once just under the long horizontal bar. It is 3.5 mm thick. Leave everything above the horizontal bar. Smooth the two stumps.
2. **Power off.** Photograph the Bluetooth module on the board. In the maker's photos it stands in two black socket strips and pulls straight up. If yours is soldered, stop: this option does not suit that board.
3. **Press the optical module into the same two strips**, its optical socket towards the board's left edge, the side of the line-in jack. Both rows of ten pins must sit in their strip, none beside it. Check twice: turned round or shifted by one pin, it could be damaged.
4. **Slide the board in from the right** as in the [assembly guide](assembly.md#steps), step 12, with one difference. Raise it by 10 mm for the first 6 cm, then **by only 6 mm for the rest of the way**. Higher up, the optical socket would hit the horizontal bar. Then lower it onto its pins.
5. Take the dust plug out of the socket, if it has one, and push in the optical cable until it clicks. It fits only one way up.

The model check behind this: [`wifi_fit.py`](../analysis/wifi_fit.py). The module is 40 × 35 × 20 mm. How high it stands above the board is not published, so three heights were tried, 5.5, 7 and 9 mm. All three fit with the bar cut out.

## Crossover program

The filters of [program 1 and program 2](electronics.md#two-crossover-programs) stay exactly as they are. Only the input changes:

| Speaker | Input block in SigmaStudio |
|---|---|
| **Left** | input **2** (digital, "I2S left") only |
| **Right** | input **3** (digital, "I2S right") only |

Leave out inputs 0 and 1, the 3.5 mm line-in. TinySine's own program switches to them whenever the digital input is silent, which would bring in the noise of an unused analogue input. These numbers come from the program TinySine offers for this board; [test them with a left/right track](#first-test).

If you want to use the volume knob, add one block to each program: TinySine's program "with external POTs" reads the knob's pin, **ADC0**, the main volume, and passes it to an **external volume control** (`ExtSWGainDB` in the project file). Put it where TinySine's program has it: at the end, after the filters, right before the outputs; one block with two channels, the woofer's path through one and the tweeter's through the other.

## Volume: read this before you switch on

> **"Fixed volume" in the streamer means full volume, always.** Without a working knob on each speaker the first note plays at full volume. Switch it on only when the knobs work and are turned down.

| | A. Knob on each speaker | B. Volume in the app |
|---|---|---|
| For whom | strict purists | everyone else; **start with this one** |
| Streamer | Fixed Volume Output **on** | Fixed Volume Output **off** |
| Bit-perfect up to the speaker | **yes** | no: the streamer calculates the volume |
| In use | two knobs, to be set alike; no remote control | phone, one control for both speakers |

What B costs is small. The module's 16-bit noise stays where it is, at about 5 dB by the estimate above, at any volume. **We recommend B for daily use, and A only if bit-perfect is the point for you.**

## Streamer settings

In the WiiM Home app, under *Device Settings*. The list follows [WiiM's own guide to bit-perfect playback](https://faq.wiimhome.com/en/support/solutions/articles/72000638850-how-to-set-up-bit-perfect-playback-on-wiim-devices).

| Setting | Value |
|---|---|
| EQ, RoomFit | off. Correct the speaker in its own processor |
| Audio output | optical (SPDIF) |
| SPDIF output resolution | **96 kHz / 24 bit**. WiiM's guide says 192, but this module takes 96 at most. As delivered it is 48 kHz / 16 bit |
| Fixed Resolution | off, so that each track keeps its own sampling rate |
| Volume Limit, Balance | 100 %, 0 |
| Fade-in and fade-out | off |
| Fixed Volume Output | on only with [knobs](#volume-read-this-before-you-switch-on) |
| Volume normalisation in TIDAL, Qobuz or Plex | off |

Tracks above 96 kHz are converted down to 96 kHz by the streamer, so they are not bit-perfect. You lose nothing audible: the speaker works at 48 kHz.

**What plays without loss**

| Source | Lossless? |
|---|---|
| Qobuz, TIDAL, Amazon Music (from its app or by *Connect*) | yes, with a subscription that includes it. [Qobuz Connect](https://faq.wiimhome.com/en/support/solutions/articles/72000644329-how-to-stream-music-to-your-wiim-device-via-qobuz-connect) works on the Pro |
| Your own FLAC files from a computer or network drive (DLNA) | yes |
| AirPlay from an iPhone | CD quality at most. We could not confirm that every app sends it without loss |
| Spotify | not stated by WiiM. [Users in WiiM's forum](https://forum.wiimhome.com/threads/spotify-lossless-not-working.8219/) play its lossless level after switching it on for the WiiM in Spotify's app |
| Bluetooth from a phone | **no**: SBC or AAC |

## First test

Do this after steps 1 and 2 of the [normal first test](first-test.md), with the **tweeter still disconnected**.

1. App volume at its lowest, Fixed Volume Output off, knobs (if any) at their lowest.
2. Play music quietly. No sound? Check the module's seat, the audio output in the app, and the program's input.
3. **Left/right test track.** Left must come from the left speaker only. If not, swap the input (2 or 3) in the programs.
4. **Level.** Repeat the [level step](electronics.md#level-no-limiter-needed) with the 100 Hz tone played by the streamer at 100 % volume (Fixed Volume Output off, the filters bypassed). Enter the result in both programs.
5. Pull the optical cable while music plays. It must go silent, without a loud noise. Try this at low volume.
6. Now connect the tweeter and go on with the normal first test.
7. At the end, sit in the middle and play a mono voice. It must stand exactly between the speakers. If it leans to one side, set the levels or knobs alike.

Each speaker converts the signal with its own clock. The time difference between left and right should stay below one sample (0.02 ms, as if one speaker stood 7 mm further back). The converter's data sheet says the delay is the same in every chip; nobody has measured it here.

**Back to Bluetooth in the speaker:** power off, change the modules, load the Bluetooth programs. The cut bar does no harm: it only kept fingers out.

## If Bluetooth has to stay in the speaker

Only for those who want to play by Bluetooth with the **streamer switched off**. TinySine's **AudioBL Combo** ($24.50, [TinySine](https://www.tinysineaudio.com/products/audiobl-combo-bluetooth-toslink-spdif-coaxial-3-in-1-audio-interface-board)†) has Bluetooth, optical and coaxial inputs and changes between them with a button. It replaces the TOSLINKBee, one per speaker, and makes a pair about 22 dearer. The rest of this page stays the same, except:

- **No bar to cut.** The module (87 × 30 mm) connects through a 20 cm flat cable. Lay it on top of the bay's guard bars, sockets to the rear, and fix it with two cable ties through its screw holes. The model shows room for it and for its plugs.
- Stick its Bluetooth antenna to the outside of the plastic, away from the board.
- Bluetooth has aptX and aptX HD. Order the version with **TWS** pairing if the speakers are to pair as left and right.
- It takes up to 192 kHz and, like the other module, hands 16 bit / 48 kHz to the processor. Which chip converts is not stated.
- The button has to be pressed on both speakers.

## What was not chosen

| Idea | Why not |
|---|---|
| An analogue cable from a streamer or a separate DAC to the line-in jack | the music would become analogue and then digital again before the crossover |
| A streamer with a built-in amplifier | WiiM's can only split off a subwoofer. They cannot drive woofer and tweeter separately with this crossover |
| Hypex FA122 amplifier modules with digital input | about €430 each, mains voltage inside, and 315 × 120 mm: too big for the bay |
| HiFiBerry Beocreate with a Raspberry Pi in each speaker | 18 × 14 cm, too big for the bay. How two of them keep left and right in step is not documented |
| A 24-bit path all the way | no plug-in module for this board offers it. Setting the TOSLINKBee's chip to 24 bit would mean exchanging one tiny resistor (4.02 kΩ instead of 1.00 kΩ, by the data sheet). Not tried and not needed |

## Open points

1. The fit is checked in the model only: how high the module stands above the board is not published.
2. Which digital input carries left and right is taken from TinySine's own program, not from a real board.
3. The splitter's highest sampling rate is unknown.
4. Whether left and right stay in step is taken from the data sheet, not measured.

If you build it, please open an issue and tell us.
