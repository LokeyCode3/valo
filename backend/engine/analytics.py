import time
from collections import deque


class PerformanceAnalytics:
    def __init__(self, window=120):
        self._window = window
        self._times: deque[float] = deque(maxlen=window)
        self._latencies: deque[float] = deque(maxlen=window)
        self._det_counts: deque[int] = deque(maxlen=window)
        self._confidences: deque[float] = deque(maxlen=window)
        self._total = 0
        self._start = time.time()

    def record(self, latency_ms: float, det_count: int = 0, avg_conf: float = 0.0):
        self._times.append(time.time())
        self._latencies.append(latency_ms)
        self._det_counts.append(det_count)
        self._confidences.append(avg_conf)
        self._total += 1

    def fps(self) -> float:
        if len(self._times) < 2:
            return 0.0
        span = self._times[-1] - self._times[0]
        return round((len(self._times) - 1) / span, 1) if span > 0 else 0.0

    def avg_latency(self) -> float:
        return round(sum(self._latencies) / len(self._latencies), 2) if self._latencies else 0.0

    def snapshot(self) -> dict:
        fps = self.fps()
        return {
            "fps": fps,
            "avg_latency_ms": self.avg_latency(),
            "peak_latency_ms": round(max(self._latencies), 2) if self._latencies else 0.0,
            "avg_detections": round(sum(self._det_counts) / len(self._det_counts), 1) if self._det_counts else 0.0,
            "avg_confidence": round(sum(self._confidences) / len(self._confidences), 3) if self._confidences else 0.0,
            "total_frames": self._total,
            "uptime_sec": round(time.time() - self._start, 1),
            "latency_history": list(self._latencies),
            "fps_stable": fps > 0 and (max(self._latencies) if self._latencies else 0) < 200,
        }

    def reset(self):
        self._times.clear()
        self._latencies.clear()
        self._det_counts.clear()
        self._confidences.clear()
        self._total = 0
        self._start = time.time()
