import cv2
import numpy as np


def analyze_crosshair_region(frames_gray, width, height, aim_shifts):
    """Analyze the center region of interest where an FPS crosshair sits.

    Measures local contrast/edge presence around (width//2, height//2) and
    vertical aim stability across sampled frames.
    """
    cx, cy = width // 2, height // 2
    if not frames_gray:
        return {
            "detected": False,
            "center_x": cx,
            "center_y": cy,
            "placement_consistency_pct": None,
            "vertical_drift_px": None,
            "center_contrast": 0.0,
        }

    # Frames in frames_gray are downscaled to analysis_w x analysis_h
    ah, aw = frames_gray[0].shape[:2]
    acx, acy = aw // 2, ah // 2
    roi_r = max(6, min(aw, ah) // 16)

    contrasts = []
    for gray in frames_gray:
        y1, y2 = max(0, acy - roi_r), min(ah, acy + roi_r)
        x1, x2 = max(0, acx - roi_r), min(aw, acx + roi_r)
        roi = gray[y1:y2, x1:x2]
        if roi.size == 0:
            continue
        # High-frequency edge energy near center indicates a sharp reticle/UI mark
        lap = cv2.Laplacian(roi, cv2.CV_64F)
        contrasts.append(float(np.std(lap)))

    mean_contrast = float(np.mean(contrasts)) if contrasts else 0.0
    # A blank/solid frame has ~0 contrast; real HUD/crosshair has noticeable edge std
    detected = mean_contrast > 8.0

    if detected and aim_shifts:
        dys = [abs(s["dy"]) for s in aim_shifts]
        vertical_drift = float(np.mean(dys))
        # Consistency: 100% when vertical jitter is 0, drops smoothly as vertical drift rises
        consistency = max(0.0, min(100.0, 100.0 * np.exp(-vertical_drift / 6.0)))
        consistency_out = round(float(consistency), 2)
        drift_out = round(vertical_drift, 3)
    else:
        consistency_out = None
        drift_out = None

    return {
        "detected": detected,
        "center_x": cx,
        "center_y": cy,
        "placement_consistency_pct": consistency_out,
        "vertical_drift_px": drift_out,
        "center_contrast": round(mean_contrast, 2),
    }


def compute_aim_movement(frames_gray, timestamps, frame_indices):
    """Estimate visible camera/aim movement between consecutive sampled frames
    using phase correlation on downscaled grayscale frames.
    """
    if len(frames_gray) < 2:
        return {
            "available": False,
            "shifts": [],
            "mean_magnitude_px": None,
            "peak_magnitude_px": None,
            "stability_score": None,
            "horizontal_bias_px": None,
            "vertical_bias_px": None,
        }

    shifts = []
    valid_count = 0
    prev_f = frames_gray[0].astype(np.float32)

    for idx in range(1, len(frames_gray)):
        curr_f = frames_gray[idx].astype(np.float32)
        (dx, dy), response = cv2.phaseCorrelate(prev_f, curr_f)
        # Clamp extreme outliers from scene cuts where phase correlation breaks down
        if response < 0.05:
            dx, dy = 0.0, 0.0
        else:
            valid_count += 1
        mag = float(np.hypot(dx, dy))
        diff = float(np.mean(cv2.absdiff(frames_gray[idx], frames_gray[idx - 1])))

        shifts.append({
            "timestamp_sec": round(float(timestamps[idx]), 3),
            "frame_index": int(frame_indices[idx]),
            "dx": round(float(dx), 3),
            "dy": round(float(dy), 3),
            "magnitude": round(mag, 3),
            "motion_intensity": round(diff, 3),
            "correlation_confidence": round(float(response), 3),
        })
        prev_f = curr_f

    if valid_count == 0:
        return {
            "available": False,
            "shifts": shifts,
            "mean_magnitude_px": None,
            "peak_magnitude_px": None,
            "stability_score": None,
            "horizontal_bias_px": None,
            "vertical_bias_px": None,
        }

    mags = [s["magnitude"] for s in shifts]
    dxs = [s["dx"] for s in shifts]
    dys = [s["dy"] for s in shifts]

    mean_mag = float(np.mean(mags))
    peak_mag = float(np.max(mags))
    std_mag = float(np.std(mags))

    # Stability score: rewards controlled, low-jitter aim movement
    stability = max(0.0, min(100.0, 100.0 * np.exp(-(std_mag + 0.5 * mean_mag) / 10.0)))

    return {
        "available": True,
        "shifts": shifts,
        "mean_magnitude_px": round(mean_mag, 3),
        "peak_magnitude_px": round(peak_mag, 3),
        "stability_score": round(float(stability), 2),
        "horizontal_bias_px": round(float(np.mean(dxs)), 3),
        "vertical_bias_px": round(float(np.mean(dys)), 3),
    }


def detect_observable_events(shifts, brightness_series):
    """Detect observable visual events from real frame-to-frame motion and luminance."""
    events = []
    if not shifts:
        return events

    motions = np.array([s["motion_intensity"] for s in shifts], dtype=np.float32)
    mags = np.array([s["magnitude"] for s in shifts], dtype=np.float32)

    motion_mean = float(np.mean(motions))
    motion_std = float(np.std(motions))
    mag_mean = float(np.mean(mags))
    mag_std = float(np.std(mags))

    for i, s in enumerate(shifts):
        ts = s["timestamp_sec"]
        fidx = s["frame_index"]

        # 1. Scene / round transition (large pixel-difference jump)
        if s["motion_intensity"] > max(28.0, motion_mean + 2.5 * motion_std):
            events.append({
                "timestamp_sec": ts,
                "frame_index": fidx,
                "type": "scene_cut",
                "description": f"Major visual transition (intensity {s['motion_intensity']:.1f})",
                "confidence": "high",
            })
            continue

        # 2. Rapid aim flick / camera turn
        if s["magnitude"] > max(6.0, mag_mean + 2.0 * mag_std):
            events.append({
                "timestamp_sec": ts,
                "frame_index": fidx,
                "type": "rapid_aim_movement",
                "description": f"Rapid camera/aim shift ({s['magnitude']:.1f}px)",
                "confidence": "medium",
            })

        # 3. Brightness / flash spike (e.g., utility flash or muzzle/HUD burst)
        if i + 1 < len(brightness_series) and i > 0:
            b_delta = abs(brightness_series[i + 1] - brightness_series[i])
            if b_delta > 20.0:
                events.append({
                    "timestamp_sec": ts,
                    "frame_index": fidx,
                    "type": "visual_activity_spike",
                    "description": f"Sudden luminance shift (Δ{b_delta:.1f})",
                    "confidence": "medium",
                })

    return events[:50]


def generate_performance_insights(metadata, frame_stats, crosshair, aim_movement, events):
    """Generate grounded, non-fabricated insights strictly from extracted video metrics."""
    insights = []

    fps = metadata.get("fps", 0) or 0
    width = metadata.get("width", 0) or 0
    height = metadata.get("height", 0) or 0

    if fps >= 58:
        insights.append({
            "category": "Capture Quality",
            "level": "good",
            "message": f"High frame-rate capture ({fps:.1f} FPS at {width}×{height}) provides reliable motion sampling.",
        })
    elif fps > 0:
        insights.append({
            "category": "Capture Quality",
            "level": "info",
            "message": f"Captured at {fps:.1f} FPS ({width}×{height}). 60+ FPS recordings improve micro-adjustment tracking.",
        })

    if not aim_movement.get("available") or (
        (aim_movement["mean_magnitude_px"] or 0.0) < 0.05
        and frame_stats["mean_motion_intensity"] < 0.5
    ):
        insights.append({
            "category": "Motion Signal",
            "level": "warning",
            "message": "Insufficient visual motion or texture detected across sampled frames; aim movement metrics are unavailable.",
        })
    else:
        consistency = crosshair["placement_consistency_pct"]
        if consistency is None:
            insights.append({
                "category": "Crosshair Placement",
                "level": "info",
                "message": "Crosshair reticle not reliably detected in center ROI; placement consistency is unavailable.",
            })
        elif consistency >= 75:
            insights.append({
                "category": "Crosshair Placement",
                "level": "good",
                "message": f"Vertical crosshair placement consistency is high ({consistency:.1f}%), indicating steady horizon alignment.",
            })
        else:
            insights.append({
                "category": "Crosshair Placement",
                "level": "info",
                "message": f"Vertical crosshair drift averaged {crosshair['vertical_drift_px']:.2f}px per sample ({consistency:.1f}% consistency).",
            })

        stability = aim_movement["stability_score"]
        insights.append({
            "category": "Aim Movement",
            "level": "good" if stability >= 70 else "info",
            "message": f"Aim stability score is {stability:.1f}/100 with peak camera shift of {aim_movement['peak_magnitude_px']:.1f}px.",
        })

    if events:
        insights.append({
            "category": "Timeline Events",
            "level": "info",
            "message": f"Detected {len(events)} observable visual/motion event(s) across {metadata.get('duration', 0):.1f}s.",
        })

    insights.append({
        "category": "Methodology",
        "level": "info",
        "message": "All metrics are computed strictly from video frames. Headshot accuracy and exact reaction time require game telemetry and are not fabricated.",
    })

    return insights
