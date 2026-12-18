import React, { useEffect, useRef, useState } from "react";

export default function VideoPlayer({ videoUrl, seekRequest, crosshairInfo }) {
    const videoRef = useRef(null);
    const [showCrosshairGuide, setShowCrosshairGuide] = useState(true);
    const [currentTime, setCurrentTime] = useState(0);

    useEffect(() => {
        if (seekRequest && videoRef.current) {
            videoRef.current.currentTime = seekRequest.time;
            setCurrentTime(seekRequest.time);
        }
    }, [seekRequest]);

    if (!videoUrl) {
        return null;
    }

    return (
        <section
            style={{
                background: "#18181b",
                border: "1px solid #27272a",
                borderRadius: "12px",
                padding: "20px",
                marginBottom: "24px",
            }}
        >
            <div
                style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: "12px",
                    marginBottom: "14px",
                }}
            >
                <div>
                    <h2 style={{ margin: 0, fontSize: "18px" }}>Gameplay Playback</h2>
                    <span style={{ fontSize: "13px", color: "#a1a1aa" }}>
                        Current Time: {currentTime.toFixed(2)}s
                        {crosshairInfo
                            ? ` • Center ROI: (${crosshairInfo.center_x}, ${crosshairInfo.center_y})`
                            : ""}
                    </span>
                </div>

                <label
                    style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "8px",
                        fontSize: "13px",
                        color: "#e4e4e7",
                        cursor: "pointer",
                        userSelect: "none",
                    }}
                >
                    <input
                        type="checkbox"
                        checked={showCrosshairGuide}
                        onChange={(e) => setShowCrosshairGuide(e.target.checked)}
                    />
                    Crosshair Center Guide
                </label>
            </div>

            <div
                style={{
                    position: "relative",
                    width: "100%",
                    background: "#09090b",
                    borderRadius: "8px",
                    overflow: "hidden",
                }}
            >
                <video
                    ref={videoRef}
                    src={videoUrl}
                    controls
                    onTimeUpdate={(e) => setCurrentTime(e.target.currentTime)}
                    style={{
                        width: "100%",
                        maxHeight: "480px",
                        display: "block",
                    }}
                />

                {showCrosshairGuide && (
                    <div
                        aria-hidden="true"
                        style={{
                            position: "absolute",
                            top: "50%",
                            left: "50%",
                            transform: "translate(-50%, -50%)",
                            pointerEvents: "none",
                            width: "28px",
                            height: "28px",
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                        }}
                    >
                        <div
                            style={{
                                position: "absolute",
                                width: "20px",
                                height: "2px",
                                background: "rgba(34, 197, 94, 0.75)",
                            }}
                        />
                        <div
                            style={{
                                position: "absolute",
                                width: "2px",
                                height: "20px",
                                background: "rgba(34, 197, 94, 0.75)",
                            }}
                        />
                        <div
                            style={{
                                width: "6px",
                                height: "6px",
                                borderRadius: "50%",
                                border: "1.5px solid rgba(239, 68, 68, 0.9)",
                            }}
                        />
                    </div>
                )}
            </div>
        </section>
    );
}
