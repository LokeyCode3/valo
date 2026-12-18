import logging
import time

import numpy as np

from engine.detector import ObjectDetector
from engine.head_detector import HeadDetector
from engine.target_selector import TargetSelector
from engine.tracking import CentroidTracker
from engine.aim_analysis import AimAnalyzer
from engine.analytics import PerformanceAnalytics

logger = logging.getLogger(__name__)


class VisionPipeline:
    def __init__(self, model_path="yolov8n.pt", confidence=0.45):
        self.detector = ObjectDetector(model_path=model_path, confidence_threshold=confidence)
        self.head_detector = HeadDetector()
        self.target_selector = TargetSelector()
        self.tracker = CentroidTracker()
        self.aim_analyzer = AimAnalyzer()
        self.perf = PerformanceAnalytics()
        self._latest: dict | None = None

    def process_frame(self, frame: np.ndarray) -> dict:
        t0 = time.perf_counter()

        persons = self.detector.detect_persons(frame)
        heads = self.head_detector.estimate_heads(persons)
        tracked = self.tracker.update(persons)
        target = self.target_selector.select_target(heads)
        aim = self.aim_analyzer.analyze(target)

        elapsed = (time.perf_counter() - t0) * 1000
        avg_conf = (sum(p["confidence"] for p in persons) / len(persons)) if persons else 0.0
        self.perf.record(elapsed, len(persons), avg_conf)

        result = {
            "persons": persons,
            "heads": heads,
            "tracked": {str(k): v for k, v in tracked.items()},
            "target": target,
            "aim": aim,
            "performance": self.perf.snapshot(),
            "processing_ms": round(elapsed, 2),
        }
        self._latest = result
        return result

    @property
    def latest(self):
        return self._latest

    def update_crosshair(self, x: float, y: float):
        self.target_selector.set_crosshair(x, y)
        self.aim_analyzer.set_crosshair(x, y)

    def reset(self):
        self.tracker = CentroidTracker()
        self.aim_analyzer.reset()
        self.perf.reset()
        self._latest = None
