import cv2
import numpy as np
import math


class Shape:
    def __init__(self, shape_type="rectangle", x1=0, y1=0, x2=100, y2=100,
                 color=(0, 150, 255), thickness=2, fill=False, opacity=0.5):
        self.shape_type = shape_type  # "rectangle", "ellipse", "arrow", "highlight", "blur"
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.color = color  # BGR
        self.thickness = thickness
        self.fill = fill
        self.opacity = opacity
        self.start_time = 0.0
        self.duration = 5.0

    def render(self, frame, current_time):
        elapsed = current_time - self.start_time
        if elapsed < 0 or elapsed > self.duration:
            return frame

        frame = frame.copy()

        if self.shape_type == "rectangle":
            if self.fill:
                overlay = frame.copy()
                cv2.rectangle(overlay, (self.x1, self.y1), (self.x2, self.y2), self.color, -1)
                cv2.addWeighted(overlay, self.opacity, frame, 1 - self.opacity, 0, frame)
            else:
                cv2.rectangle(frame, (self.x1, self.y1), (self.x2, self.y2),
                              self.color, self.thickness)

        elif self.shape_type == "ellipse":
            center = ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)
            axes = (abs(self.x2 - self.x1) // 2, abs(self.y2 - self.y1) // 2)
            if self.fill:
                overlay = frame.copy()
                cv2.ellipse(overlay, center, axes, 0, 0, 360, self.color, -1)
                cv2.addWeighted(overlay, self.opacity, frame, 1 - self.opacity, 0, frame)
            else:
                cv2.ellipse(frame, center, axes, 0, 0, 360, self.color, self.thickness)

        elif self.shape_type == "arrow":
            cv2.arrowedLine(frame, (self.x1, self.y1), (self.x2, self.y2),
                            self.color, self.thickness, tipLength=0.03)

        elif self.shape_type == "highlight":
            overlay = frame.copy()
            cv2.rectangle(overlay, (self.x1, self.y1), (self.x2, self.y2),
                          (0, 255, 255), -1)  # yellow highlight
            cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)

        elif self.shape_type == "blur":
            roi = frame[self.y1:self.y2, self.x1:self.x2]
            if roi.size > 0:
                blurred = cv2.GaussianBlur(roi, (51, 51), 0)
                frame[self.y1:self.y2, self.x1:self.x2] = blurred

        return frame

    def to_dict(self):
        return {
            "type": "shape",
            "shape_type": self.shape_type,
            "x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2,
            "color": list(self.color), "thickness": self.thickness,
            "fill": self.fill, "opacity": self.opacity,
            "start_time": self.start_time, "duration": self.duration,
        }

    @classmethod
    def from_dict(cls, data):
        shape = cls(
            shape_type=data["shape_type"],
            x1=data["x1"], y1=data["y1"], x2=data["x2"], y2=data["y2"],
            color=tuple(data.get("color", [0, 150, 255])),
            thickness=data.get("thickness", 2),
            fill=data.get("fill", False),
            opacity=data.get("opacity", 0.5),
        )
        shape.start_time = data.get("start_time", 0)
        shape.duration = data.get("duration", 5)
        return shape
