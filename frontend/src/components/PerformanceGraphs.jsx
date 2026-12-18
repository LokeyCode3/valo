import React from "react";

function MiniChart({ data, maxVal, color, label, unit, width = 320, height = 100 }) {
    const padX = 30;
    const padY = 16;
    const plotW = width - padX * 2;
    const plotH = height - padY * 2;

    if (!data || data.length < 2) {
        return (
            <div style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "10px", padding: "14px" }}>
                <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>{label}</div>
                <div style={{ fontSize: "13px", color: "#52525b" }}>Waiting for data…</div>
            </div>
        );
    }

    const effectiveMax = maxVal || Math.max(1, ...data);
    const current = data[data.length - 1];

    const points = data
        .map((v, i) => {
            const x = padX + (i / (data.length - 1)) * plotW;
            const y = padY + plotH - (Math.min(v, effectiveMax) / effectiveMax) * plotH;
            return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(" ");

    const areaPoints = `${padX},${padY + plotH} ${points} ${padX + plotW},${padY + plotH}`;

    return (
        <div style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "10px", padding: "14px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: "6px" }}>
                <span style={{ fontSize: "12px", color: "#a1a1aa" }}>{label}</span>
                <span style={{ fontSize: "18px", fontWeight: "bold", color }}>{typeof current === "number" ? current.toFixed(1) : current}{unit}</span>
            </div>
            <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "auto" }}>
                <polygon points={areaPoints} fill={color} opacity="0.08" />
                <polyline fill="none" stroke={color} strokeWidth="2" points={points} />
            </svg>
        </div>
    );
}

export default function PerformanceGraphs({ performance }) {
    if (!performance) return null;

    const latHist = performance.latency_history || [];

    const fpsData = latHist.length > 1
        ? latHist.map((l) => (l > 0 ? Math.min(1000 / l, 120) : 0))
        : [];

    return (
        <section style={{ marginBottom: "24px" }}>
            <h2 style={{ fontSize: "18px", marginBottom: "14px" }}>Performance Metrics</h2>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "14px" }}>
                <MiniChart data={fpsData} maxVal={120} color="#22c55e" label="Processing FPS" unit=" fps" />
                <MiniChart data={latHist} maxVal={200} color="#38bdf8" label="Avg Latency" unit="ms" />
                <MiniChart
                    data={latHist.length > 0 ? latHist.map((_, i) => performance.avg_detections || 0) : []}
                    maxVal={10}
                    color="#a855f7"
                    label="Detections / Frame"
                    unit=""
                />
                <div style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "10px", padding: "14px" }}>
                    <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "10px" }}>Summary</div>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px", fontSize: "13px" }}>
                        <div><span style={{ color: "#71717a" }}>FPS:</span> <strong style={{ color: "#22c55e" }}>{performance.fps}</strong></div>
                        <div><span style={{ color: "#71717a" }}>Avg Latency:</span> <strong style={{ color: "#38bdf8" }}>{performance.avg_latency_ms}ms</strong></div>
                        <div><span style={{ color: "#71717a" }}>Peak Latency:</span> <strong style={{ color: "#f59e0b" }}>{performance.peak_latency_ms}ms</strong></div>
                        <div><span style={{ color: "#71717a" }}>Confidence:</span> <strong style={{ color: "#e4e4e7" }}>{(performance.avg_confidence * 100).toFixed(1)}%</strong></div>
                        <div><span style={{ color: "#71717a" }}>Total Frames:</span> <strong>{performance.total_frames}</strong></div>
                        <div><span style={{ color: "#71717a" }}>Uptime:</span> <strong>{performance.uptime_sec}s</strong></div>
                    </div>
                </div>
            </div>
        </section>
    );
}
