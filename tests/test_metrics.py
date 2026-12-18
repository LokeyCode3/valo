import os
import tempfile
import unittest
import cv2
import numpy as np

from backend.analytics.metrices import (
    analyze_crosshair_region,
    compute_aim_movement,
    detect_observable_events,
    generate_performance_insights,
)
from backend.video_processor import analyze_video


class TestVideoAnalytics(unittest.TestCase):
    def test_analyze_video_with_motion_and_reticle(self):
        tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        tmp.close()
        try:
            out = cv2.VideoWriter(
                tmp.name, cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (640, 360)
            )
            for i in range(30):
                frame = np.zeros((360, 640, 3), dtype=np.uint8)
                # Moving background block to simulate camera pan
                x = 60 + i * 8
                cv2.rectangle(frame, (x, 100), (x + 80, 220), (180, 180, 180), -1)
                # Fixed center crosshair mark
                cv2.line(frame, (310, 180), (330, 180), (0, 255, 0), 2)
                cv2.line(frame, (320, 170), (320, 190), (0, 255, 0), 2)
                out.write(frame)
            out.release()

            result = analyze_video(tmp.name)

            self.assertEqual(result["width"], 640)
            self.assertEqual(result["height"], 360)
            self.assertEqual(result["total_frames"], 30)
            self.assertIn("frame_stats", result)
            self.assertGreater(result["frame_stats"]["sampled_frames"], 1)
            self.assertTrue(result["crosshair_analysis"]["detected"])
            self.assertGreater(result["aim_movement"]["mean_magnitude_px"], 0.0)
            self.assertIsInstance(result["timeline"], list)
            self.assertIsInstance(result["events"], list)
            self.assertIsInstance(result["insights"], list)
        finally:
            if os.path.exists(tmp.name):
                os.remove(tmp.name)

    def test_empty_inputs_are_safe(self):
        aim = compute_aim_movement([], [], [])
        self.assertFalse(aim["available"])
        self.assertIsNone(aim["mean_magnitude_px"])
        self.assertIsNone(aim["stability_score"])
        crosshair = analyze_crosshair_region([], 1920, 1080, [])
        self.assertFalse(crosshair["detected"])
        self.assertIsNone(crosshair["placement_consistency_pct"])
        events = detect_observable_events([], [])
        self.assertEqual(events, [])
        insights = generate_performance_insights(
            {"fps": 60, "width": 1920, "height": 1080, "duration": 10},
            {"mean_motion_intensity": 0.0},
            crosshair,
            aim,
            events,
        )
        self.assertGreater(len(insights), 0)


if __name__ == "__main__":
    unittest.main()
