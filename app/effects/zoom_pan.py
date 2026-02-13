import cv2
import numpy as np


class ZoomKeyframe:
    def __init__(self, time=0.0, zoom=1.0, center_x=0.5, center_y=0.5):
        self.time = time  # seconds
        self.zoom = zoom  # 1.0 = no zoom, 2.0 = 2x zoom
        self.center_x = center_x  # 0.0-1.0 normalized
        self.center_y = center_y  # 0.0-1.0 normalized

    def to_dict(self):
        return {
            "time": self.time, "zoom": self.zoom,
            "center_x": self.center_x, "center_y": self.center_y,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            time=data["time"], zoom=data["zoom"],
            center_x=data.get("center_x", 0.5), center_y=data.get("center_y", 0.5),
        )


class ZoomPanEffect:
    def __init__(self):
        self.keyframes = []
        self.start_time = 0.0
        self.duration = 5.0

    def add_keyframe(self, keyframe):
        self.keyframes.append(keyframe)
        self.keyframes.sort(key=lambda k: k.time)

    def _interpolate(self, current_time):
        if not self.keyframes:
            return 1.0, 0.5, 0.5

        t = current_time - self.start_time

        if t <= self.keyframes[0].time:
            kf = self.keyframes[0]
            return kf.zoom, kf.center_x, kf.center_y

        if t >= self.keyframes[-1].time:
            kf = self.keyframes[-1]
            return kf.zoom, kf.center_x, kf.center_y

        # Find surrounding keyframes and lerp
        for i in range(len(self.keyframes) - 1):
            k1 = self.keyframes[i]
            k2 = self.keyframes[i + 1]
            if k1.time <= t <= k2.time:
                progress = (t - k1.time) / (k2.time - k1.time) if k2.time != k1.time else 0
                # Smooth interpolation (ease in-out)
                progress = progress * progress * (3 - 2 * progress)
                zoom = k1.zoom + (k2.zoom - k1.zoom) * progress
                cx = k1.center_x + (k2.center_x - k1.center_x) * progress
                cy = k1.center_y + (k2.center_y - k1.center_y) * progress
                return zoom, cx, cy

        return 1.0, 0.5, 0.5

    def render(self, frame, current_time):
        elapsed = current_time - self.start_time
        if elapsed < 0 or elapsed > self.duration:
            return frame

        zoom, cx, cy = self._interpolate(current_time)
        if abs(zoom - 1.0) < 0.01:
            return frame

        h, w = frame.shape[:2]

        # Compute crop region
        crop_w = int(w / zoom)
        crop_h = int(h / zoom)

        x1 = int(cx * w - crop_w / 2)
        y1 = int(cy * h - crop_h / 2)

        # Clamp
        x1 = max(0, min(x1, w - crop_w))
        y1 = max(0, min(y1, h - crop_h))

        cropped = frame[y1:y1 + crop_h, x1:x1 + crop_w]
        return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)

    def to_dict(self):
        return {
            "type": "zoom_pan",
            "keyframes": [kf.to_dict() for kf in self.keyframes],
            "start_time": self.start_time,
            "duration": self.duration,
        }

    @classmethod
    def from_dict(cls, data):
        effect = cls()
        effect.start_time = data.get("start_time", 0)
        effect.duration = data.get("duration", 5)
        for kf_data in data.get("keyframes", []):
            effect.add_keyframe(ZoomKeyframe.from_dict(kf_data))
        return effect
