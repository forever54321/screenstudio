import os
import tempfile

APP_NAME = "ScreenStudio"
VERSION = "0.1.0"

# Recording defaults
DEFAULT_FPS = 30
DEFAULT_SCREEN_RESOLUTION = (1920, 1080)
DEFAULT_WEBCAM_RESOLUTION = (640, 480)
DEFAULT_AUDIO_SAMPLE_RATE = 44100
DEFAULT_AUDIO_CHANNELS = 2

# Export defaults
DEFAULT_EXPORT_FPS = 30
DEFAULT_EXPORT_BITRATE = "5M"
DEFAULT_EXPORT_CODEC = "libx264"
DEFAULT_EXPORT_FORMAT = "mp4"

# Timeline
TIMELINE_TRACK_HEIGHT = 50
TIMELINE_PIXELS_PER_SECOND = 100
TIMELINE_MIN_ZOOM = 10
TIMELINE_MAX_ZOOM = 500

# Canvas
CANVAS_BG_COLOR = "#1a1a2e"

# Temp directory for recordings
TEMP_DIR = os.path.join(tempfile.gettempdir(), "screenstudio")
os.makedirs(TEMP_DIR, exist_ok=True)

# Project file extension
PROJECT_EXT = ".ssproj"

# Supported media formats
VIDEO_EXTENSIONS = (".mp4", ".avi", ".mkv", ".mov", ".webm")
AUDIO_EXTENSIONS = (".wav", ".mp3", ".aac", ".ogg")
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".gif")
