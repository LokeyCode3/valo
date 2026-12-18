import numpy as np


class HeadDetector:
    def __init__(self, head_height_ratio=0.22, head_width_ratio=0.6):
        self.head_height_ratio = head_height_ratio
        self.head_width_ratio = head_width_ratio

    def estimate_heads(self, person_detections: list[dict]) -> list[dict]:
        heads = []
        for det in person_detections:
            x1, y1, x2, y2 = det["bbox"]
            person_h = y2 - y1
            person_w = x2 - x1

            head_h = person_h * self.head_height_ratio
            head_w = person_w * self.head_width_ratio
            cx = (x1 + x2) / 2.0
            hx1 = cx - head_w / 2.0
            hx2 = cx + head_w / 2.0
            hy1 = y1
            hy2 = y1 + head_h

            heads.append({
                "bbox": [round(hx1, 1), round(hy1, 1), round(hx2, 1), round(hy2, 1)],
                "center": [round(cx, 1), round(hy1 + head_h / 2.0, 1)],
                "parent_bbox": det["bbox"],
                "confidence": det["confidence"],
            })
        return heads
