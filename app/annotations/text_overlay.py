import numpy as np
import cv2


class TextOverlay:
    def __init__(self, text="Sample Text", x=100, y=100, font_size=32,
                 color=(255, 255, 255), bg_color=None, font_face=cv2.FONT_HERSHEY_SIMPLEX,
                 thickness=2, animation="none", padding=10):
        self.text = text
        self.x = x
        self.y = y
        self.font_size = font_size
        self.color = color  # BGR tuple
        self.bg_color = bg_color  # BGR tuple or None
        self.font_face = font_face
        self.thickness = thickness
        self.animation = animation  # "none", "fade_in", "fade_out", "typewriter"
        self.padding = padding
        self.start_time = 0.0
        self.duration = 5.0

    def render(self, frame, current_time):
        elapsed = current_time - self.start_time
        if elapsed < 0 or elapsed > self.duration:
            return frame

        frame = frame.copy()
        scale = self.font_size / 32.0
        text_size, baseline = cv2.getTextSize(self.text, self.font_face, scale, self.thickness)

        alpha = 1.0
        if self.animation == "fade_in":
            alpha = min(1.0, elapsed / 0.5)
        elif self.animation == "fade_out":
            remaining = self.duration - elapsed
            alpha = min(1.0, remaining / 0.5)
        elif self.animation == "typewriter":
            char_count = int(elapsed * 15)
            display_text = self.text[:char_count]
        else:
            display_text = self.text

        if self.animation != "typewriter":
            display_text = self.text

        if not display_text:
            return frame

        text_size, baseline = cv2.getTextSize(display_text, self.font_face, scale, self.thickness)
        text_x = self.x
        text_y = self.y + text_size[1]

        # Background box
        if self.bg_color is not None:
            p = self.padding
            overlay = frame.copy()
            cv2.rectangle(
                overlay,
                (text_x - p, self.y - p),
                (text_x + text_size[0] + p, text_y + baseline + p),
                self.bg_color, -1
            )
            cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        # Text with alpha
        if alpha < 1.0:
            overlay = frame.copy()
            cv2.putText(overlay, display_text, (text_x, text_y),
                        self.font_face, scale, self.color, self.thickness, cv2.LINE_AA)
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        else:
            cv2.putText(frame, display_text, (text_x, text_y),
                        self.font_face, scale, self.color, self.thickness, cv2.LINE_AA)

        return frame

    def to_dict(self):
        return {
            "type": "text_overlay",
            "text": self.text, "x": self.x, "y": self.y,
            "font_size": self.font_size, "color": list(self.color),
            "bg_color": list(self.bg_color) if self.bg_color else None,
            "thickness": self.thickness, "animation": self.animation,
            "start_time": self.start_time, "duration": self.duration,
        }

    @classmethod
    def from_dict(cls, data):
        overlay = cls(
            text=data["text"], x=data["x"], y=data["y"],
            font_size=data.get("font_size", 32),
            color=tuple(data.get("color", [255, 255, 255])),
            bg_color=tuple(data["bg_color"]) if data.get("bg_color") else None,
            thickness=data.get("thickness", 2),
            animation=data.get("animation", "none"),
        )
        overlay.start_time = data.get("start_time", 0)
        overlay.duration = data.get("duration", 5)
        return overlay


class LowerThird(TextOverlay):
    def __init__(self, title="Title", subtitle="", **kwargs):
        super().__init__(text=title, **kwargs)
        self.subtitle = subtitle
        self.bg_color = (180, 60, 20)  # Dark blue BGR

    def render(self, frame, current_time):
        elapsed = current_time - self.start_time
        if elapsed < 0 or elapsed > self.duration:
            return frame

        frame = frame.copy()
        h, w = frame.shape[:2]

        bar_h = 80
        bar_y = h - bar_h - 50

        alpha = min(1.0, elapsed / 0.3)
        if self.duration - elapsed < 0.3:
            alpha = (self.duration - elapsed) / 0.3

        bar_width = int(w * 0.4 * alpha)

        overlay = frame.copy()
        cv2.rectangle(overlay, (0, bar_y), (bar_width, bar_y + bar_h), self.bg_color, -1)
        cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)

        if alpha > 0.5:
            cv2.putText(frame, self.text, (20, bar_y + 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
            if self.subtitle:
                cv2.putText(frame, self.subtitle, (20, bar_y + 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1, cv2.LINE_AA)

        return frame
