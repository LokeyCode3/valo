import math

import numpy as np


class AimAnalyzer:
    def __init__(self, crosshair_x=960, crosshair_y=540, smoothing=0.3):
        self.crosshair_x = crosshair_x
        self.crosshair_y = crosshair_y
        self.smoothing = smoothing
        self._sx = 0.0
        self._sy = 0.0
        self._history: list[dict] = []

    def set_crosshair(self, x: float, y: float):
        self.crosshair_x = x
        self.crosshair_y = y

    def analyze(self, target: dict | None) -> dict:
        if target is None:
            return {
                "has_target": False,
                "distance_px": None,
                "offset_x": None,
                "offset_y": None,
                "smoothed_x": None,
                "smoothed_y": None,
                "on_target": False,
            }

        tx, ty = target["center"]
        ox = tx - self.crosshair_x
        oy = ty - self.crosshair_y
        dist = math.hypot(ox, oy)

        self._sx = self.smoothing * ox + (1 - self.smoothing) * self._sx
        self._sy = self.smoothing * oy + (1 - self.smoothing) * self._sy

        self._history.append({"ox": ox, "oy": oy, "d": dist})
        if len(self._history) > 300:
            self._history = self._history[-300:]

        bbox = target.get("bbox", [0, 0, 0, 0])
        radius = max((bbox[2] - bbox[0]) / 2, (bbox[3] - bbox[1]) / 2, 10)

        return {
            "has_target": True,
            "distance_px": round(dist, 2),
            "offset_x": round(ox, 2),
            "offset_y": round(oy, 2),
            "smoothed_x": round(self._sx, 2),
            "smoothed_y": round(self._sy, 2),
            "on_target": dist < radius,
        }

    def accuracy_stats(self) -> dict:
        if not self._history:
            return {"frames_tracked": 0, "avg_distance_px": 0.0}
        dists = [h["d"] for h in self._history]
        return {
            "frames_tracked": len(self._history),
            "avg_distance_px": round(float(np.mean(dists)), 2),
            "min_distance_px": round(float(np.min(dists)), 2),
            "max_distance_px": round(float(np.max(dists)), 2),
            "std_distance_px": round(float(np.std(dists)), 2),
        }

    def reset(self):
        self._history.clear()
        self._sx = 0.0
        self._sy = 0.0
