# ScreenStudio

A screen recording and video editing desktop application built with Python and PyQt6. Designed for tutorial creators, trainers, and educators.

![ScreenStudio Editor](assets/screenshot.png)

## Features

- **Screen Recording** - Full screen or region capture using `mss`
- **Webcam Capture** - Optional webcam overlay via OpenCV
- **Microphone Recording** - Audio capture with real-time level meter
- **Multi-Track Timeline** - Drag-and-drop clips, playhead scrubbing, zoom
- **Video Preview** - Canvas with play/pause/seek controls
- **Media Bin** - Import and organize media assets
- **Properties Panel** - Edit clip name, timing, color, text, and effects
- **Annotations** - Text overlays, shapes, arrows, highlights, blur regions
- **Effects** - Zoom/pan animations, transitions (fade, slide, wipe), audio processing
- **Export** - MP4 (H.264) and GIF output via FFmpeg

## Requirements

- Python 3.10+
- FFmpeg (must be on PATH)

## Installation

```bash
# Install FFmpeg (Windows)
winget install Gyan.FFmpeg

# Install Python dependencies
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

1. **Record** - Select capture region, toggle mic/webcam, click Record
2. **Edit** - Switch to Editor mode, arrange clips on the timeline, add annotations
3. **Export** - File > Export Video or Export GIF

## Project Structure

```
screenstudio/
├── main.py                     # Entry point
├── requirements.txt            # Dependencies
├── app/
│   ├── main_window.py          # Application shell, menus, toolbar
│   ├── recording/
│   │   ├── screen_capture.py   # Screen capture thread (mss)
│   │   ├── webcam_capture.py   # Webcam capture thread (OpenCV)
│   │   ├── audio_capture.py    # Microphone recording (sounddevice)
│   │   ├── recorder.py         # Recording orchestrator
│   │   └── recording_panel.py  # Recording UI controls
│   ├── editor/
│   │   ├── editor_window.py    # Editor layout
│   │   ├── timeline.py         # Multi-track timeline widget
│   │   ├── canvas.py           # Video preview widget
│   │   ├── media_bin.py        # Media asset browser
│   │   └── properties.py       # Clip properties panel
│   ├── annotations/
│   │   ├── text_overlay.py     # Text, titles, lower thirds
│   │   ├── shapes.py           # Arrows, rectangles, highlights, blur
│   │   └── cursor_effects.py   # Cursor highlight, click ripples
│   ├── effects/
│   │   ├── zoom_pan.py         # Keyframe-based zoom/pan
│   │   ├── transitions.py      # Fade, slide, wipe transitions
│   │   └── audio_effects.py    # Noise gate, normalization, fades
│   ├── export/
│   │   └── exporter.py         # FFmpeg-based video export
│   └── utils/
│       └── config.py           # App constants and settings
```

## License

MIT
