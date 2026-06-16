# PotionOverlay

Auto-potion helper for **Path of Exile 2**. Watches the life and mana orbs and
presses the flask keys (`&` life, `é` mana by default) when a level drops below a
calibrated threshold — but only while POE2 is the focused window.

On first launch a setup wizard walks you through configuring your flask keys and
calibrating the orbs to your screen. After that, just run the app: a small
always-on-top window shows whether POE2 is detected, and nothing else.

## Project layout

```
PotionOverlay.exe     # the app (after building) — double-click to run
README.md
requirements.txt
src/
├── main.py           # entry point
├── calibrate.py      # standalone calibration
├── build.py          # builds the .exe
└── potion_overlay/
    ├── settings.py     # config persisted to %APPDATA%\PotionOverlay\settings.json
    ├── detector.py     # screen capture + HSV colour detection on the orbs
    ├── presser.py      # keystrokes with per-key cooldown
    ├── window_guard.py # only acts while POE2 is focused
    ├── overlay.py      # minimal always-on-top status (drag + right-click menu)
    ├── calibrator.py   # 4-point calibration GUI
    ├── onboarding.py   # first-run setup wizard
    └── app.py          # wiring: monitor thread + overlay + F6 hotkey
```

Each orb is sampled along a vertical strip between a **MAX** point (full) and a
**THRESHOLD** point (fire level). When the coloured liquid no longer reaches the
threshold line, the flask key is pressed (subject to a cooldown).

## Run from source

```sh
py -m pip install -r requirements.txt
py src/main.py            # start the overlay
py src/calibrate.py       # calibrate the 4 points (also in the overlay menu)
```

## Controls

- **Right-click** the overlay → Configuration / Calibrate / Pause-Resume / Quit
- **Left-drag** the overlay to move it
- **F6** → pause / resume

## Build the .exe

```sh
py -m pip install pyinstaller
py src/build.py           # → PotionOverlay.exe in the project root
```

Settings live in `%APPDATA%\PotionOverlay\settings.json`, so calibration keeps
working from the packaged executable.

## Calibration order

1. Life MAX — top of the life liquid at 100%
2. Life ACTIVATION — level where `&` should fire
3. Mana MAX — top of the mana liquid at 100%
4. Mana ACTIVATION — level where `é` should fire
