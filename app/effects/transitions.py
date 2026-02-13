import cv2
import numpy as np


class Transition:
    def __init__(self, transition_type="fade", duration=0.5):
        self.transition_type = transition_type  # "fade", "slide_left", "slide_right", "slide_up", "wipe"
        self.duration = duration  # seconds

    def apply(self, frame_a, frame_b, progress):
        """Apply transition between frame_a and frame_b.
        progress: 0.0 = fully frame_a, 1.0 = fully frame_b
        """
        progress = max(0.0, min(1.0, progress))

        if frame_a is None:
            return self._fade_from_black(frame_b, progress)
        if frame_b is None:
            return self._fade_to_black(frame_a, progress)

        # Ensure same size
        if frame_a.shape != frame_b.shape:
            frame_b = cv2.resize(frame_b, (frame_a.shape[1], frame_a.shape[0]))

        if self.transition_type == "fade":
            return self._crossfade(frame_a, frame_b, progress)
        elif self.transition_type == "slide_left":
            return self._slide(frame_a, frame_b, progress, "left")
        elif self.transition_type == "slide_right":
            return self._slide(frame_a, frame_b, progress, "right")
        elif self.transition_type == "slide_up":
            return self._slide(frame_a, frame_b, progress, "up")
        elif self.transition_type == "wipe":
            return self._wipe(frame_a, frame_b, progress)
        else:
            return self._crossfade(frame_a, frame_b, progress)

    def _crossfade(self, frame_a, frame_b, progress):
        return cv2.addWeighted(frame_a, 1 - progress, frame_b, progress, 0)

    def _fade_from_black(self, frame, progress):
        return (frame.astype(np.float32) * progress).astype(np.uint8)

    def _fade_to_black(self, frame, progress):
        return (frame.astype(np.float32) * (1 - progress)).astype(np.uint8)

    def _slide(self, frame_a, frame_b, progress, direction):
        h, w = frame_a.shape[:2]
        result = np.zeros_like(frame_a)

        if direction == "left":
            offset = int(w * progress)
            if w - offset > 0:
                result[:, :w - offset] = frame_a[:, offset:]
            if offset > 0:
                result[:, w - offset:] = frame_b[:, :offset]
        elif direction == "right":
            offset = int(w * progress)
            if offset > 0:
                result[:, offset:] = frame_a[:, :w - offset]
            if w - offset > 0:
                result[:, :offset] = frame_b[:, w - offset:]
        elif direction == "up":
            offset = int(h * progress)
            if h - offset > 0:
                result[:h - offset, :] = frame_a[offset:, :]
            if offset > 0:
                result[h - offset:, :] = frame_b[:offset, :]

        return result

    def _wipe(self, frame_a, frame_b, progress):
        h, w = frame_a.shape[:2]
        boundary = int(w * progress)
        result = frame_a.copy()
        if boundary > 0:
            result[:, :boundary] = frame_b[:, :boundary]
        return result

    def to_dict(self):
        return {
            "type": "transition",
            "transition_type": self.transition_type,
            "duration": self.duration,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            transition_type=data.get("transition_type", "fade"),
            duration=data.get("duration", 0.5),
        )
