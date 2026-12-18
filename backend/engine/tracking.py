import math
from collections import OrderedDict

import numpy as np


class CentroidTracker:
    def __init__(self, max_disappeared=30, max_distance=80.0):
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance

        self._next_id = 0
        self._objects: OrderedDict[int, tuple] = OrderedDict()
        self._bboxes: OrderedDict[int, list] = OrderedDict()
        self._disappeared: OrderedDict[int, int] = OrderedDict()
        self._velocities: OrderedDict[int, tuple] = OrderedDict()

    def update(self, detections: list[dict]) -> dict[int, dict]:
        if not detections:
            for oid in list(self._disappeared):
                self._disappeared[oid] += 1
                if self._disappeared[oid] > self.max_disappeared:
                    self._deregister(oid)
            return self._snapshot()

        centroids = []
        bboxes = []
        for d in detections:
            x1, y1, x2, y2 = d["bbox"]
            centroids.append(((x1 + x2) / 2.0, (y1 + y2) / 2.0))
            bboxes.append(d["bbox"])

        if not self._objects:
            for i in range(len(centroids)):
                self._register(centroids[i], bboxes[i])
            return self._snapshot()

        obj_ids = list(self._objects.keys())
        obj_cents = list(self._objects.values())

        dist = np.zeros((len(obj_cents), len(centroids)))
        for i, oc in enumerate(obj_cents):
            for j, ic in enumerate(centroids):
                dist[i, j] = math.hypot(oc[0] - ic[0], oc[1] - ic[1])

        rows = dist.min(axis=1).argsort()
        cols = dist.argmin(axis=1)[rows]

        used_rows, used_cols = set(), set()
        for r, c in zip(rows, cols):
            if r in used_rows or c in used_cols:
                continue
            if dist[r, c] > self.max_distance:
                continue

            oid = obj_ids[r]
            old = self._objects[oid]
            new = centroids[c]
            self._velocities[oid] = (new[0] - old[0], new[1] - old[1])
            self._objects[oid] = new
            self._bboxes[oid] = bboxes[c]
            self._disappeared[oid] = 0
            used_rows.add(r)
            used_cols.add(c)

        for r in set(range(len(obj_cents))) - used_rows:
            oid = obj_ids[r]
            self._disappeared[oid] += 1
            if self._disappeared[oid] > self.max_disappeared:
                self._deregister(oid)

        for c in set(range(len(centroids))) - used_cols:
            self._register(centroids[c], bboxes[c])

        return self._snapshot()

    def _register(self, centroid, bbox):
        self._objects[self._next_id] = centroid
        self._bboxes[self._next_id] = bbox
        self._disappeared[self._next_id] = 0
        self._velocities[self._next_id] = (0.0, 0.0)
        self._next_id += 1

    def _deregister(self, oid):
        del self._objects[oid]
        del self._bboxes[oid]
        del self._disappeared[oid]
        del self._velocities[oid]

    def _snapshot(self) -> dict[int, dict]:
        return {
            oid: {
                "bbox": self._bboxes[oid],
                "centroid": list(self._objects[oid]),
                "velocity": list(self._velocities[oid]),
            }
            for oid in self._objects
        }
