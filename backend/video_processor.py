import time
import cv2
import numpy as np

try:
    from analytics.metrices import (
        analyze_crosshair_region,
        compute_aim_movement,
        detect_observable_events,
        generate_performance_insights,
    )
except ImportError:
    from .analytics.metrices import (
        analyze_crosshair_region,
        compute_aim_movement,
        detect_observable_events,
        generate_performance_insights,
    )


MAX_SAMPLED_FRAMES = 120
ANALYSIS_WIDTH = 320
ANALYSIS_HEIGHT = 180


def analyze_video(video_path: str) -> dict:
    start_time = time.perf_counter()
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError("Unable to open video")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        reported_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

        sample_step = max(1, reported_frames // MAX_SAMPLED_FRAMES) if reported_frames > 0 else 2

        frames_gray = []
        timestamps = []
        frame_indices = []
        brightness_series = []

        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_step == 0:
                if width == 0 or height == 0:
                    height, width = frame.shape[:2]

                small = cv2.resize(
                    frame,
                    (ANALYSIS_WIDTH, ANALYSIS_HEIGHT),
                    interpolation=cv2.INTER_AREA,
                )
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

                frames_gray.append(gray)
                frame_indices.append(frame_idx)
                ts = (frame_idx / fps) if fps > 0 else (cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
                timestamps.append(ts)
                brightness_series.append(float(np.mean(gray)))

                if len(frames_gray) >= MAX_SAMPLED_FRAMES:
                    # If reported_frames was unknown (0), stop at cap
                    if reported_frames <= 0:
                        break

            frame_idx += 1

        total_frames = reported_frames if reported_frames > 0 else frame_idx
        duration = (total_frames / fps) if fps > 0 else (timestamps[-1] if timestamps else 0.0)

        if not frames_gray:
            raise ValueError("Video contains no decodable frames")

        aim_result = compute_aim_movement(frames_gray, timestamps, frame_indices)
        shifts = aim_result["shifts"]

        crosshair_analysis = analyze_crosshair_region(frames_gray, width, height, shifts)
        events = detect_observable_events(shifts, brightness_series)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        mean_motion = float(np.mean([s["motion_intensity"] for s in shifts])) if shifts else 0.0

        frame_stats = {
            "sampled_frames": len(frames_gray),
            "sample_step": sample_step,
            "processing_time_ms": round(elapsed_ms, 2),
            "mean_brightness": round(float(np.mean(brightness_series)), 2),
            "mean_motion_intensity": round(mean_motion, 3),
        }

        aim_movement = {
            "mean_magnitude_px": aim_result["mean_magnitude_px"],
            "peak_magnitude_px": aim_result["peak_magnitude_px"],
            "stability_score": aim_result["stability_score"],
            "horizontal_bias_px": aim_result["horizontal_bias_px"],
            "vertical_bias_px": aim_result["vertical_bias_px"],
        }

        timeline = [
            {
                "timestamp_sec": s["timestamp_sec"],
                "frame_index": s["frame_index"],
                "aim_magnitude": s["magnitude"],
                "motion_intensity": s["motion_intensity"],
            }
            for s in shifts
        ]

        metadata = {
            "fps": round(fps, 3),
            "width": width,
            "height": height,
            "total_frames": total_frames,
            "duration": round(float(duration), 3),
        }

        insights = generate_performance_insights(
            metadata, frame_stats, crosshair_analysis, aim_movement, events
        )

        return {
            **metadata,
            "frame_stats": frame_stats,
            "crosshair_analysis": crosshair_analysis,
            "aim_movement": aim_movement,
            "timeline": timeline,
            "events": events,
            "insights": insights,
        }
    finally:
        cap.release()
