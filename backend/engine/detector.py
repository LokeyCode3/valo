import logging
import numpy as np

logger = logging.getLogger(__name__)


class ObjectDetector:
    PERSON_CLASS_ID = 0

    def __init__(self, model_path="yolov8n.pt", confidence_threshold=0.45, device="cpu"):
        self.confidence_threshold = confidence_threshold
        self.device = device
        self._model = None
        self._model_path = model_path

    def _load_model(self):
        from ultralytics import YOLO
        self._model = YOLO(self._model_path)
        self._model.to(self.device)
        logger.info("YOLO model loaded: %s on %s", self._model_path, self.device)

    @property
    def model(self):
        if self._model is None:
            self._load_model()
        return self._model

    def detect(self, frame: np.ndarray) -> list[dict]:
        results = self.model(frame, conf=self.confidence_threshold, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                detections.append({
                    "bbox": [float(x1), float(y1), float(x2), float(y2)],
                    "class_id": int(box.cls[0]),
                    "class_name": r.names[int(box.cls[0])],
                    "confidence": round(float(box.conf[0]), 4),
                })
        return detections

    def detect_persons(self, frame: np.ndarray) -> list[dict]:
        return [d for d in self.detect(frame) if d["class_id"] == self.PERSON_CLASS_ID]
