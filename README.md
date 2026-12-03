# Malta — Visual Simulation Studio

Malta is a Windows desktop application for building and previewing contained visual simulations inspired by classic Windows-era interfaces (2014–2018). Projects are stored in the portable `.vlp` JSON format.

## Features

- Classic light Windows-era interface with a custom title bar and Russian / English navigation labels.
- Embedded virtual desktop with simulated Start menu, taskbar, desktop icons, and sample application windows.
- Frame editor with draggable and resizable objects, per-object typography, colors, borders, padding, alignment, rounded corners, duplication, and layer ordering.
- Object preset library: Aero dialog, Windows-style notifications, error and warning dialogs, terminal, loading and progress panels, information panels, and simulated system screens.
- Visual effect previews: blue-screen-style simulation, CRT scanlines, VHS/RGB split, pixel corruption, flicker, Aero overlay, fake application error, update screen, color inversion, and desktop warning.
- Timeline with Effects, Audio, Messages, Frames, and Desktop tracks, event ordering, duration controls, undo / redo, playback, pause, and stop.
- Text clips and simulated message dialogs with editable typography and visual styling.
- Audio tracks with volume, mute, solo, master volume, playback speed, trim points, fades, and looping.
- Project save / load for timeline events, frame objects, virtual files, audio settings, and virtual desktop input/component settings.
- Virtual Files panel for project-owned entries.
- Learning panel and event log.
- GitHub Actions builds a Windows x64 portable application folder.

## Run on Windows 10 / 11

Install Python 3.11, then run:

```powershell
py -m pip install -r requirements.txt
py main.py
```

## Build locally

```powershell
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --windowed --name Malta main.py
```

The packaged application is created in `dist/Malta/`.

## GitHub Actions

Every relevant push to `main` runs:
1. Python bytecode compilation.
2. A headless Qt smoke test covering startup, frame creation, text-clip styling, timeline playback/stop, and desktop reset.
3. Windows x64 PyInstaller packaging.
4. Upload of the `Malta-Windows-x64` artifact.

A successful CI build and smoke test are useful automated checks, but they do not replace testing the packaged application on a real Windows desktop. Audio codec/device behavior and visual layout should still be checked on the target PC.

## Project format

A `.vlp` file is a UTF-8 JSON project. Audio files are referenced by their local paths; Malta does not copy or modify the original audio assets. If an audio file is moved or removed, relink it by importing the file again.

## Safety boundary

All desktop, window, mouse, keyboard, taskbar, Start menu, and Task Manager controls operate only inside Malta's embedded simulation. Malta does not intercept global input, disable real Windows shortcuts or system tools, modify host system settings, encrypt or delete host files, or install persistence. Visual effects are preview-only and remain inside the virtual desktop.
