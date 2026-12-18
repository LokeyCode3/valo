import React from "react";

function StatCard({ label, value, subtext, accent = "#e4e4e7" }) {
    return (
        <div
            style={{
                background: "#18181b",
                border: "1px solid #27272a",
                borderRadius: "10px",
                padding: "16px",
            }}
        >
            <div style={{ fontSize: "12px", color: "#a1a1aa", textTransform: "uppercase", letterSpacing: "0.04em" }}>
                {label}
            </div>
            <div style={{ fontSize: "24px", fontWeight: "bold", marginTop: "6px", color: accent }}>
                {value}
            </div>
            {subtext && (
                <div style={{ fontSize: "12px", color: "#71717a", marginTop: "4px" }}>
                    {subtext}
                </div>
            )}
        </div>
    );
}

function MotionTimelineChart({ timeline, onSeek }) {
    if (!timeline || timeline.length === 0) {
        return (
            <p style={{ color: "#a1a1aa", fontSize: "14px" }}>
                Not enough sampled frames to plot a motion timeline.
            </p>
        );
    }

    const width = 760;
    const height = 200;
    const padX = 36;
    const padY = 20;
    const plotW = width - padX * 2;
    const plotH = height - padY * 2;

    const maxAim = Math.max(1, ...timeline.map((p) => p.aim_magnitude));
    const maxMotion = Math.max(1, ...timeline.map((p) => p.motion_intensity));

    const getX = (idx) =>
        timeline.length === 1
            ? padX + plotW / 2
            : padX + (idx / (timeline.length - 1)) * plotW;

    const aimPoints = timeline
        .map((p, i) => {
            const x = getX(i);
            const y = padY + plotH - (p.aim_magnitude / maxAim) * plotH;
            return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(" ");

    const motionPoints = timeline
        .map((p, i) => {
            const x = getX(i);
            const y = padY + plotH - (p.motion_intensity / maxMotion) * plotH;
            return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(" ");

    return (
        <div>
            <div style={{ display: "flex", gap: "18px", fontSize: "12px", marginBottom: "10px", color: "#d4d4d8" }}>
                <span style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                    <span style={{ width: "12px", height: "3px", background: "#ef4444", display: "inline-block" }} />
                    Aim Shift Magnitude (max {maxAim.toFixed(1)}px)
                </span>
                <span style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                    <span style={{ width: "12px", height: "3px", background: "#38bdf8", display: "inline-block" }} />
                    Visual Motion Intensity (max {maxMotion.toFixed(1)})
                </span>
            </div>

            <svg
                viewBox={`0 0 ${width} ${height}`}
                style={{ width: "100%", height: "auto", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}
            >
                <line x1={padX} y1={padY} x2={padX} y2={height - padY} stroke="#27272a" strokeWidth="1" />
                <line x1={padX} y1={height - padY} x2={width - padX} y2={height - padY} stroke="#27272a" strokeWidth="1" />

                <polyline
                    fill="none"
                    stroke="#38bdf8"
                    strokeWidth="2"
                    strokeOpacity="0.85"
                    points={motionPoints}
                />
                <polyline
                    fill="none"
                    stroke="#ef4444"
                    strokeWidth="2.2"
                    points={aimPoints}
                />

                {timeline.map((p, i) => {
                    const x = getX(i);
                    const y = padY + plotH - (p.aim_magnitude / maxAim) * plotH;
                    return (
                        <circle
                            key={`${p.frame_index}-${i}`}
                            cx={x}
                            cy={y}
                            r="3.5"
                            fill="#ef4444"
                            style={{ cursor: "pointer" }}
                            onClick={() => onSeek(p.timestamp_sec)}
                        >
                            <title>
                                {`${p.timestamp_sec.toFixed(2)}s — Aim: ${p.aim_magnitude}px, Motion: ${p.motion_intensity}`}
                            </title>
                        </circle>
                    );
                })}
            </svg>
            <div style={{ fontSize: "12px", color: "#71717a", marginTop: "6px" }}>
                Tip: Click any point on the chart to jump the video player to that timestamp.
            </div>
        </div>
    );
}

export default function Analytics({ result, onSeek }) {
    if (!result) {
        return null;
    }

    const {
        fps,
        width,
        height,
        total_frames,
        duration,
        frame_stats,
        crosshair_analysis,
        aim_movement,
        timeline,
        events,
        insights,
    } = result;

    const levelColor = (level) => {
        if (level === "good") return "#22c55e";
        if (level === "warning") return "#f59e0b";
        return "#38bdf8";
    };

    const eventBadgeColor = (type) => {
        if (type === "scene_cut") return "#a855f7";
        if (type === "rapid_aim_movement") return "#ef4444";
        return "#f59e0b";
    };

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
            <div
                style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
                    gap: "14px",
                }}
            >
                <StatCard
                    label="Video Capture"
                    value={`${width}×${height}`}
                    subtext={`${Number(fps).toFixed(2)} FPS • ${total_frames} frames`}
                />
                <StatCard
                    label="Duration & Sampling"
                    value={`${Number(duration).toFixed(2)}s`}
                    subtext={
                        frame_stats
                            ? `${frame_stats.sampled_frames} frames analyzed in ${frame_stats.processing_time_ms}ms`
                            : "Metadata only"
                    }
                />
                <StatCard
                    label="Crosshair Consistency"
                    value={
                        crosshair_analysis?.placement_consistency_pct != null
                            ? `${crosshair_analysis.placement_consistency_pct}%`
                            : "Unavailable"
                    }
                    accent={
                        crosshair_analysis?.placement_consistency_pct != null
                            ? "#22c55e"
                            : "#71717a"
                    }
                    subtext={
                        crosshair_analysis
                            ? crosshair_analysis.detected
                                ? `Reticle ROI contrast: ${crosshair_analysis.center_contrast}`
                                : `Reticle not reliably detected (contrast ${crosshair_analysis.center_contrast})`
                            : "Unavailable"
                    }
                />
                <StatCard
                    label="Aim Stability Score"
                    value={
                        aim_movement?.stability_score != null
                            ? `${aim_movement.stability_score}/100`
                            : "Unavailable"
                    }
                    accent={
                        aim_movement?.stability_score != null
                            ? "#38bdf8"
                            : "#71717a"
                    }
                    subtext={
                        aim_movement?.mean_magnitude_px != null
                            ? `Mean shift: ${aim_movement.mean_magnitude_px}px • Peak: ${aim_movement.peak_magnitude_px}px`
                            : "Insufficient motion/texture signal"
                    }
                />
            </div>

            <section
                style={{
                    background: "#18181b",
                    border: "1px solid #27272a",
                    borderRadius: "12px",
                    padding: "20px",
                }}
            >
                <h2 style={{ marginTop: 0, fontSize: "18px" }}>Aim Movement & Visual Motion Timeline</h2>
                <MotionTimelineChart timeline={timeline} onSeek={onSeek} />
            </section>

            <div
                style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
                    gap: "20px",
                }}
            >
                <section
                    style={{
                        background: "#18181b",
                        border: "1px solid #27272a",
                        borderRadius: "12px",
                        padding: "20px",
                    }}
                >
                    <h2 style={{ marginTop: 0, fontSize: "18px" }}>Observable Event Timeline</h2>
                    {events && events.length > 0 ? (
                        <div style={{ display: "flex", flexDirection: "column", gap: "10px", maxHeight: "280px", overflowY: "auto" }}>
                            {events.map((ev, idx) => (
                                <button
                                    key={`${ev.frame_index}-${idx}`}
                                    type="button"
                                    onClick={() => onSeek(ev.timestamp_sec)}
                                    style={{
                                        display: "flex",
                                        justifyContent: "space-between",
                                        alignItems: "center",
                                        gap: "12px",
                                        background: "#09090b",
                                        border: "1px solid #27272a",
                                        borderRadius: "8px",
                                        padding: "10px 12px",
                                        color: "#f4f4f5",
                                        cursor: "pointer",
                                        textAlign: "left",
                                    }}
                                >
                                    <div>
                                        <span
                                            style={{
                                                display: "inline-block",
                                                fontSize: "11px",
                                                fontWeight: "bold",
                                                padding: "2px 7px",
                                                borderRadius: "4px",
                                                background: eventBadgeColor(ev.type),
                                                color: "#09090b",
                                                marginRight: "8px",
                                            }}
                                        >
                                            {ev.type.replace(/_/g, " ")}
                                        </span>
                                        <span style={{ fontSize: "13px" }}>{ev.description}</span>
                                    </div>
                                    <span style={{ fontSize: "13px", color: "#a1a1aa", whiteSpace: "nowrap" }}>
                                        {ev.timestamp_sec.toFixed(2)}s
                                    </span>
                                </button>
                            ))}
                        </div>
                    ) : (
                        <p style={{ color: "#a1a1aa", fontSize: "14px", margin: 0 }}>
                            No major visual transitions or rapid aim spikes detected in this clip.
                        </p>
                    )}
                </section>

                <section
                    style={{
                        background: "#18181b",
                        border: "1px solid #27272a",
                        borderRadius: "12px",
                        padding: "20px",
                    }}
                >
                    <h2 style={{ marginTop: 0, fontSize: "18px" }}>Performance Insights</h2>
                    {insights && insights.length > 0 ? (
                        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                            {insights.map((item, idx) => (
                                <div
                                    key={idx}
                                    style={{
                                        background: "#09090b",
                                        borderLeft: `3px solid ${levelColor(item.level)}`,
                                        borderRadius: "6px",
                                        padding: "10px 12px",
                                    }}
                                >
                                    <div style={{ fontSize: "12px", fontWeight: "bold", color: levelColor(item.level) }}>
                                        {item.category}
                                    </div>
                                    <div style={{ fontSize: "13px", color: "#e4e4e7", marginTop: "3px" }}>
                                        {item.message}
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <p style={{ color: "#a1a1aa", fontSize: "14px", margin: 0 }}>
                            No insights available.
                        </p>
                    )}
                </section>
            </div>
        </div>
    );
}
