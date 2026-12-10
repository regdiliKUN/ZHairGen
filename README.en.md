[简体中文](README.md) | **English** | [日本語](README.ja.md)

# ZHairGen (Hair Generator)

A ZBrush 2022 / 2025 plugin: paint a mask on the scalp and grow hair strands in one click. Afterwards you can adjust them freely by hand, then rebuild the profile, grooves and segment count in one click without losing the shape you made. By default it generates **closed solids ready for 3D printing**, aimed at figure making.

![Hair grooves](docs/images/grooves.png)

> If you find it useful, please give it a ⭐ Star!

## Features

- **Grow from a mask**: masked area = where the roots are. Grow dozens or hundreds of strands at once, or just 1–5 large hair clumps (turn on "Width from mask" and the strand width automatically fills the mask).
- **Update after editing**: reshape the strands freely with the Move brush or Gizmo bend curves, then click "Update Strands". The flow, twist and local thickness are kept; only the cross-section is rebuilt.
- **Strand shape**: length, width, flatness, tip, root width, widest point (willow-leaf clumps that are pointed at both ends and wide in the middle).
- **Flow**: droop, lift, spread, fan out, gather, curl.
- **Hair grooves**: two layers (coarse / fine) of geometric grooves that follow each strand, so they are not lost in printing; you can add them after styling.
- **One polygroup per strand**, so each can be isolated and adjusted on its own.
- Card mode: single-sided hair cards for games (with UVs).

| Willow-leaf clumps | Fan out |
|---|---|
| ![](docs/images/leaf.png) | ![](docs/images/fan.png) |

## Installation

Windows is required.

1. **Calculation program**: download [ZHairGenEngine.zip](https://github.com/regdiliKUN/ZHairGen/releases/download/v1.1.0/ZHairGenEngine.zip) (unchanged since v1.1.0, used by every version) and unzip it into the repository's `dist` folder (giving `dist\ZHairGenEngine\ZHairGenEngine.exe`);
   or build it yourself: install Python 3 + numpy + scipy + pyinstaller and run `build_engine.bat`.
2. Run `install.bat` and pick a language (1 Chinese / 2 English / 3 Japanese; the Japanese build was added in v1.1.1). The calculation program is installed to `C:\ZHairGen` and the plugin goes into ZBrush's `ZStartup\ZPlugs64`.
   If ZBrush is not in the default location: `install.bat en "D:\your\ZBrush 2025" 2025`.
3. Open ZBrush, press `Ctrl+Shift+L` and load `ZStartup\ZPlugs64\ZHairGen.txt` once. From then on it appears automatically under **ZPlugin → ZHairGen**.
   When updating the plugin, first delete the old `ZHairGen.zsc` in the same folder, restart ZBrush and load it again.

## Usage

1. Select the head SubTool, hold Ctrl and paint a mask where the hair should grow, then click **Grow Hair**. A new SubTool `ZHair_<number>` is created.
2. Not happy with the overall result? Change the sliders and click **Regrow** (grows again from the same mask).
3. After manual adjustments click **Update Strands** / **Smooth Strands**. After restarting ZBrush, first click **Load Settings** to read the parameters back into the sliders.
4. After subdividing, DynaMesh or merging you can no longer "Update", so leave those operations for last.

See [docs/manual.html](docs/manual.html) (Chinese) for details (the "Manual" button in the plugin panel also opens it).

## Layout

- `engine/` calculation program (Python: numpy + scipy); `hairgen.py` is the core, `hairgen_cli.py` reads `job.txt` and writes `report.txt`
- `zscript/generate_plugin.py` generates the ZScript plugin source (Chinese / English / Japanese, 2022 / 2025) into `build/`
- `tests/` engine tests (`python tests/test_engine.py`, `python tests/test_v11.py`)
- `HANDOFF.md` development notes and ZScript pitfalls
