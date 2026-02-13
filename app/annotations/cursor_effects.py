import cv2
import numpy as np
import math


class CursorEffect:
    def __init__(self, effect_type="highlight", color=(0, 255, 255),
                 radius=25, opacity=0.4):
        self.effect_type = effect_type  # "highlight", "ripple", "enlarge"
        self.color = color  # BGR
        self.radius = radius
        self.opacity = opacity

    def render_highlight(self, frame, cursor_x, cursor_y):
        overlay = frame.copy()
        cv2.circle(overlay, (cursor_x, cursor_y), self.radius, self.color, -1)
        cv2.addWeighted(overlay, self.opacity, frame, 1 - self.opacity, 0, frame)
        return frame

    def render_ripple(self, frame, cursor_x, cursor_y, click_time, current_time):
        elapsed = current_time - click_time
        if elapsed < 0 or elapsed > 0.5:
            return frame

        progress = elapsed / 0.5
        ripple_radius = int(self.radius + 40 * progress)
        alpha = max(0, self.opacity * (1 - progress))

        overlay = frame.copy()
        thickness = max(1, int(3 * (1 - progress)))
        cv2.circle(overlay, (cursor_x, cursor_y), ripple_radius,
                   self.color, thickness)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        return frame

    def render_enlarged_cursor(self, frame, cursor_x, cursor_y, scale=2.0):
        # Draw a simple enlarged arrow cursor
        points = np.array([
            [0, 0], [0, 20], [5, 15], [10, 25], [14, 23],
            [9, 13], [15, 13]
        ], dtype=np.float32)

        points *= scale
        points[:, 0] += cursor_x
        points[:, 1] += cursor_y
        points = points.astype(np.int32)

        cv2.fillPoly(frame, [points], (255, 255, 255))
        cv2.polylines(frame, [points], True, (0, 0, 0), 1, cv2.LINE_AA)
        return frame

    def render(self, frame, cursor_x, cursor_y, current_time=0, click_time=None):
        if self.effect_type == "highlight":
            return self.render_highlight(frame, cursor_x, cursor_y)
        elif self.effect_type == "ripple" and click_time is not None:
            return self.render_ripple(frame, cursor_x, cursor_y, click_time, current_time)
        elif self.effect_type == "enlarge":
            return self.render_enlarged_cursor(frame, cursor_x, cursor_y)
        return frame

    def to_dict(self):
        return {
            "type": "cursor_effect",
            "effect_type": self.effect_type,
            "color": list(self.color),
            "radius": self.radius,
            "opacity": self.opacity,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            effect_type=data.get("effect_type", "highlight"),
            color=tuple(data.get("color", [0, 255, 255])),
            radius=data.get("radius", 25),
            opacity=data.get("opacity", 0.4),
        )
