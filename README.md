**[Download the latest release](https://github.com/fullbann/tidal-verb/releases/latest)**

# Tidal Verb

**Presets in the MPC's PRESET menu, in folders (new in 1.7.5).** The factory presets also come as MPC preset files (`Presets/NNN-Folder-Name.xpl`), so they show in the MPC's own PRESET menu sorted into folders, as well as on the plugin's own screen. On its first load the plugin points these files at wherever it was installed, so they work from an SD card, the SSD or internal storage. Restart the MPC once after installing so it finds them.

![Tidal Verb presets in the MPC's PRESET menu](docs/screen-presets.png)


A stereo reverb effect for Akai MPC / Force standalone, by Fullban. Built with the MPC Plugin SDK.

![Tidal Verb 1.7.4 on an MPC XL](docs/screenshot-xl.png)

Ten reverb types (Room, Hall, Plate, Spring-style, Abyss, a cascading-octave Cascade shimmer and more), with **Decay, Liveliness, Swirl, Swirl Rate, Warmth, Air, Level** and a **Tails** switch. Sixteen factory presets. The touchscreen skin follows Q-Links and presets.

### New in 1.7.4
* New skin: glass knobs over an ocean-wave picture, the ten types as lit buttons, a slide Tails switch, a tail-level meter.
* **Shimmer** knob: an octave-up bloom on any reverb type (it builds as the tail decays and always dies away).
* **Drive** (warm tape-style saturation on the tail), **Pre-Delay** (0-250 ms) with a tempo **Sync** drop-down (the current tempo is shown under it), **Output** knob (-12 to +12 dB, default +6 dB, with a soft ceiling).
* **Swirl** and Swirl Rate now work on every reverb type (0 % = as before; Abyss and Cascade unchanged).
* Air is about twice as strong. Five new presets: Angel Shimmer, Glass Cathedral, Warm Abyss, Tape Plate, Deep Bloom.
* Built with MPC Plugin SDK 1.2. Old projects load as before (new parameters are appended).

Inspired by the general idea of multi-voice pedal reverbs (a DigiTech Polara-style feature set). It is an original implementation and is **not affiliated with or endorsed by DigiTech/HARMAN or anyone else**.

## Install

* **Open MPC catalog** (root-modded devices): install from the catalog page, or unzip the release zip and run `install.sh`.
* **Official route** (MPC OS 3.10.1+, Preferences → Enhancements (Beta) → Enable Enhancements and VST2 Support): copy the `Fullban - VST - Tidal Verb` folder from the release into a `VST2 Plugins` folder on a drive.

## Build

```
release/build.sh          # zig cross-compile: arm32 + arm64, validated
```
Needs only Python 3 (zig is fetched as a pinned pip package). Release zips are produced by the *Release (draft)* workflow; see `docs/RELEASING.md`.

## Status (honest notes)

* Tested on real hardware by the author on a Force (Gen1) during development; automated host-simulator tests pass.
* CPU cost on Gen1 has not been benchmarked yet; use one instance on a busy project and watch the CPU meter.
* Parameter positions are fixed from 1.0.0 (new parameters are appended only).

## Tips

Tidal Verb is free. If you like it, a tip keeps it going: **[ko-fi.com/fullban31313](https://ko-fi.com/fullban31313)**

## Licence

MIT, see `LICENSE`. SDK files are MIT too (`LICENSE-SDK`); see `THIRD_PARTY.md`.

Skin background: ocean wave picture from Vecteezy (free licence).

Made by Fullban · built with Claude
