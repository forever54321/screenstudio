import numpy as np
import sounddevice as sd
import wave
import os
import threading
from app.utils.config import DEFAULT_AUDIO_SAMPLE_RATE, DEFAULT_AUDIO_CHANNELS, TEMP_DIR


class AudioCapture:
    def __init__(self, sample_rate=DEFAULT_AUDIO_SAMPLE_RATE, channels=DEFAULT_AUDIO_CHANNELS):
        self.sample_rate = sample_rate
        self.channels = channels
        self._recording = False
        self._paused = False
        self._frames = []
        self._stream = None
        self._lock = threading.Lock()
        self._level = 0.0  # current audio level 0.0-1.0

    @property
    def level(self):
        return self._level

    def _audio_callback(self, indata, frames, time_info, status):
        if self._paused:
            return
        with self._lock:
            self._frames.append(indata.copy())
        # Update level for meter
        peak = np.max(np.abs(indata))
        self._level = min(float(peak) * 3, 1.0)  # amplify for visibility

    def start(self, device=None):
        self._frames = []
        self._recording = True
        self._paused = False
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            callback=self._audio_callback,
            device=device,
        )
        self._stream.start()

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False

    def stop(self):
        self._recording = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def save(self, filename=None):
        if not self._frames:
            return None
        if filename is None:
            filename = os.path.join(TEMP_DIR, "mic_audio.wav")

        with self._lock:
            audio_data = np.concatenate(self._frames, axis=0)

        audio_int16 = (audio_data * 32767).astype(np.int16)

        with wave.open(filename, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_int16.tobytes())

        return filename

    @staticmethod
    def list_devices():
        devices = sd.query_devices()
        input_devices = []
        for i, d in enumerate(devices):
            if d["max_input_channels"] > 0:
                input_devices.append((i, d["name"]))
        return input_devices
