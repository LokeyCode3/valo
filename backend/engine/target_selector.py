import math


class TargetSelector:
    def __init__(self, crosshair_x=960, crosshair_y=540):
        self.crosshair_x = crosshair_x
        self.crosshair_y = crosshair_y

    def set_crosshair(self, x: float, y: float):
        self.crosshair_x = x
        self.crosshair_y = y

    def select_target(self, heads: list[dict], strategy: str = "closest") -> dict | None:
        if not heads:
            return None

        if strategy == "closest":
            return min(heads, key=self._dist)
        if strategy == "highest_confidence":
            return max(heads, key=lambda h: h["confidence"])
        return max(heads, key=self._combined_score)

    def _dist(self, head: dict) -> float:
        cx, cy = head["center"]
        return math.hypot(cx - self.crosshair_x, cy - self.crosshair_y)

    def _combined_score(self, head: dict) -> float:
        d = self._dist(head)
        max_d = math.hypot(self.crosshair_x, self.crosshair_y) or 1.0
        proximity = 1.0 - min(d / max_d, 1.0)
        return 0.6 * proximity + 0.4 * head["confidence"]
