# Floating Lang Bar 🌐

A Windows 11-style floating language-switcher built with Python + Tkinter.

## Features
- Spawn 1–10 floating cards anywhere on screen
- Click a card to cycle through your installed keyboard layouts
- Drag cards freely — they stay on top of all windows
- Each card has its own × close button
- Auto-syncs when another app changes the language
- Dark-themed launcher with native dark title bar

## Usage

### Run from source
```bash
python floating_lang_bar.py
```
Requires Python 3.9+ (uses only stdlib — `tkinter`, `ctypes`).

### Build standalone `.exe`
```bash
build.bat
```
Output: `dist/FloatingLangBar.exe` — no Python needed on the target PC.

## Files
| File | Purpose |
|---|---|
| `floating_lang_bar.py` | Main application |
| `make_icon.py` | Generates `app_icon.ico` (requires Pillow) |
| `app_icon.ico` | App icon (globe + language badge) |
| `build.bat` | PyInstaller build script |
