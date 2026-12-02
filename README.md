# Malta — Visual Simulation Studio

Malta is a Windows 10 desktop application for creating and testing contained visual simulations. Its interface uses a classic light Windows-era style with a custom title bar, left tool list, properties panel, and bottom timeline.

## Included in the first milestone
- Frameless custom window with minimize, maximize, close, and drag support.
- Embedded virtual desktop with simulated Start menu, taskbar, desktop icons, and app windows.
- Simulation-only mouse and keyboard toggles; no host input interception.
- Virtual Task Manager / taskbar / Start menu visibility controls.
- Message and virtual-window previews.
- Audio asset import list and master-volume setting.
- Timeline, event log, and `.vlp` project save/load.
- Windows GitHub Actions executable build.

## Safety boundary
All controls operate only inside Malta's embedded simulation. Malta does not disable real Windows shortcuts or Task Manager, lock the host desktop, modify system settings, encrypt/delete host files, or persist simulated effects outside a project.

## Run on Windows 10
`py -m pip install -r requirements.txt`

`py main.py`

## Build locally
`py -m pip install pyinstaller`

`py -m PyInstaller --noconfirm --windowed --name Malta main.py`
