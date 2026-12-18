import React, { useCallback, useEffect, useRef, useState } from "react";

const DEFAULT_SETTINGS = {
    targetSize: 28,
    targetSpeed: 3.5,
    spawnRate: 1200,
    targetLifetime: 2500,
    sensitivity: 1.0,
    smoothing: 0.0,
};

function lerp(a, b, t) {
    return a + (b - a) * t;
}

export default function AimTrainer() {
    const canvasRef = useRef(null);
    const stateRef = useRef({
        targets: [],
        cursor: { x: 0, y: 0 },
        smoothCursor: { x: 0, y: 0 },
        running: false,
        stats: { hits: 0, misses: 0, shots: 0, totalReaction: 0, tracking: [] },
        lastSpawn: 0,
        animId: null,
    });
    const [settings, setSettings] = useState(DEFAULT_SETTINGS);
    const [running, setRunning] = useState(false);
    const [stats, setStats] = useState({ hits: 0, misses: 0, shots: 0, accuracy: 0, avgReaction: 0, trackingAcc: 0 });

    const W = 900;
    const H = 520;

    const spawnTarget = useCallback((now) => {
        const margin = 60;
        const x = margin + Math.random() * (W - margin * 2);
        const y = margin + Math.random() * (H - margin * 2);
        const angle = Math.random() * Math.PI * 2;
        return {
            x, y,
            vx: Math.cos(angle) * settings.targetSpeed,
            vy: Math.sin(angle) * settings.targetSpeed,
            radius: settings.targetSize / 2,
            spawnedAt: now,
            lifetime: settings.targetLifetime,
            hit: false,
        };
    }, [settings]);

    const start = useCallback(() => {
        const s = stateRef.current;
        s.targets = [];
        s.stats = { hits: 0, misses: 0, shots: 0, totalReaction: 0, tracking: [] };
        s.lastSpawn = performance.now();
        s.running = true;
        setRunning(true);
        setStats({ hits: 0, misses: 0, shots: 0, accuracy: 0, avgReaction: 0, trackingAcc: 0 });
    }, []);

    const stop = useCallback(() => {
        stateRef.current.running = false;
        setRunning(false);
    }, []);

    const reset = useCallback(() => {
        stop();
        stateRef.current.targets = [];
        stateRef.current.stats = { hits: 0, misses: 0, shots: 0, totalReaction: 0, tracking: [] };
        setStats({ hits: 0, misses: 0, shots: 0, accuracy: 0, avgReaction: 0, trackingAcc: 0 });
    }, [stop]);

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");

        function onMove(e) {
            const rect = canvas.getBoundingClientRect();
            const scaleX = W / rect.width;
            const scaleY = H / rect.height;
            stateRef.current.cursor.x = (e.clientX - rect.left) * scaleX;
            stateRef.current.cursor.y = (e.clientY - rect.top) * scaleY;
        }

        function onClick(e) {
            const s = stateRef.current;
            if (!s.running) return;
            const rect = canvas.getBoundingClientRect();
            const scaleX = W / rect.width;
            const scaleY = H / rect.height;
            const mx = (e.clientX - rect.left) * scaleX;
            const my = (e.clientY - rect.top) * scaleY;

            s.stats.shots++;
            let hitAny = false;
            const now = performance.now();

            for (let i = s.targets.length - 1; i >= 0; i--) {
                const t = s.targets[i];
                if (t.hit) continue;
                const dx = mx - t.x;
                const dy = my - t.y;
                if (dx * dx + dy * dy <= t.radius * t.radius) {
                    t.hit = true;
                    s.stats.hits++;
                    s.stats.totalReaction += now - t.spawnedAt;
                    hitAny = true;
                    break;
                }
            }
            if (!hitAny) s.stats.misses++;
        }

        canvas.addEventListener("mousemove", onMove);
        canvas.addEventListener("click", onClick);

        let prevTime = performance.now();

        function loop(now) {
            const s = stateRef.current;
            const dt = now - prevTime;
            prevTime = now;

            // Smooth cursor
            const sm = settings.smoothing;
            s.smoothCursor.x = sm > 0 ? lerp(s.smoothCursor.x, s.cursor.x, 1 - sm) : s.cursor.x;
            s.smoothCursor.y = sm > 0 ? lerp(s.smoothCursor.y, s.cursor.y, 1 - sm) : s.cursor.y;

            if (s.running) {
                // Spawn
                if (now - s.lastSpawn > settings.spawnRate) {
                    s.targets.push(spawnTarget(now));
                    s.lastSpawn = now;
                }

                // Update targets
                for (let i = s.targets.length - 1; i >= 0; i--) {
                    const t = s.targets[i];
                    if (t.hit || now - t.spawnedAt > t.lifetime) {
                        if (!t.hit) s.stats.misses++;
                        s.targets.splice(i, 1);
                        continue;
                    }
                    t.x += t.vx;
                    t.y += t.vy;
                    if (t.x - t.radius < 0 || t.x + t.radius > W) t.vx *= -1;
                    if (t.y - t.radius < 0 || t.y + t.radius > H) t.vy *= -1;
                    t.x = Math.max(t.radius, Math.min(W - t.radius, t.x));
                    t.y = Math.max(t.radius, Math.min(H - t.radius, t.y));

                    // Track distance for tracking accuracy
                    const dx = s.smoothCursor.x - t.x;
                    const dy = s.smoothCursor.y - t.y;
                    s.stats.tracking.push(Math.sqrt(dx * dx + dy * dy));
                    if (s.stats.tracking.length > 600) s.stats.tracking = s.stats.tracking.slice(-600);
                }

                // Update displayed stats
                const total = s.stats.hits + s.stats.misses;
                const acc = total > 0 ? Math.round((s.stats.hits / s.stats.shots) * 100) : 0;
                const avgR = s.stats.hits > 0 ? Math.round(s.stats.totalReaction / s.stats.hits) : 0;
                const avgTrack = s.stats.tracking.length > 0
                    ? s.stats.tracking.reduce((a, b) => a + b, 0) / s.stats.tracking.length
                    : 0;
                const trackAcc = Math.max(0, Math.round(100 * Math.exp(-avgTrack / 120)));
                setStats({ hits: s.stats.hits, misses: s.stats.misses, shots: s.stats.shots, accuracy: acc, avgReaction: avgR, trackingAcc: trackAcc });
            }

            // Draw
            ctx.fillStyle = "#0a0a0b";
            ctx.fillRect(0, 0, W, H);

            // Grid
            ctx.strokeStyle = "#1a1a1e";
            ctx.lineWidth = 1;
            for (let gx = 0; gx < W; gx += 60) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke(); }
            for (let gy = 0; gy < H; gy += 60) { ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke(); }

            // Targets
            for (const t of s.targets) {
                if (t.hit) continue;
                const age = (now - t.spawnedAt) / t.lifetime;
                const alpha = age < 0.1 ? age / 0.1 : age > 0.8 ? (1 - age) / 0.2 : 1;
                ctx.globalAlpha = alpha;

                // Outer ring
                ctx.beginPath();
                ctx.arc(t.x, t.y, t.radius, 0, Math.PI * 2);
                ctx.strokeStyle = "#ef4444";
                ctx.lineWidth = 2.5;
                ctx.stroke();

                // Inner fill
                ctx.beginPath();
                ctx.arc(t.x, t.y, t.radius * 0.45, 0, Math.PI * 2);
                ctx.fillStyle = "#ef4444";
                ctx.fill();

                // Head dot
                ctx.beginPath();
                ctx.arc(t.x, t.y - t.radius * 0.5, t.radius * 0.18, 0, Math.PI * 2);
                ctx.fillStyle = "#fbbf24";
                ctx.fill();

                ctx.globalAlpha = 1;
            }

            // Crosshair
            const cx = s.smoothCursor.x;
            const cy = s.smoothCursor.y;
            ctx.strokeStyle = "#22c55e";
            ctx.lineWidth = 2;
            ctx.beginPath(); ctx.moveTo(cx - 14, cy); ctx.lineTo(cx - 5, cy); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(cx + 5, cy); ctx.lineTo(cx + 14, cy); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(cx, cy - 14); ctx.lineTo(cx, cy - 5); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(cx, cy + 5); ctx.lineTo(cx, cy + 14); ctx.stroke();
            ctx.beginPath();
            ctx.arc(cx, cy, 2, 0, Math.PI * 2);
            ctx.fillStyle = "#ef4444";
            ctx.fill();

            s.animId = requestAnimationFrame(loop);
        }

        stateRef.current.animId = requestAnimationFrame(loop);
        return () => {
            cancelAnimationFrame(stateRef.current.animId);
            canvas.removeEventListener("mousemove", onMove);
            canvas.removeEventListener("click", onClick);
        };
    }, [settings, spawnTarget]);

    const card = {
        background: "#18181b",
        border: "1px solid #27272a",
        borderRadius: "10px",
        padding: "14px",
    };

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
                <div>
                    <h2 style={{ margin: 0, fontSize: "20px" }}>Aim Training Simulator</h2>
                    <span style={{ fontSize: "13px", color: "#a1a1aa" }}>
                        Standalone target practice — click the targets as fast as you can
                    </span>
                </div>
                <div style={{ display: "flex", gap: "10px" }}>
                    {!running ? (
                        <button onClick={start} style={{ padding: "8px 18px", background: "#22c55e", color: "#000", border: "none", borderRadius: "8px", fontWeight: "bold", cursor: "pointer" }}>Start</button>
                    ) : (
                        <button onClick={stop} style={{ padding: "8px 18px", background: "#ef4444", color: "#fff", border: "none", borderRadius: "8px", fontWeight: "bold", cursor: "pointer" }}>Stop</button>
                    )}
                    <button onClick={reset} style={{ padding: "8px 18px", background: "#27272a", color: "#e4e4e7", border: "1px solid #3f3f46", borderRadius: "8px", cursor: "pointer" }}>Reset</button>
                </div>
            </div>

            <div style={{ display: "flex", gap: "20px", flexWrap: "wrap" }}>
                <div style={{ flex: "1 1 640px" }}>
                    <canvas
                        ref={canvasRef}
                        width={W}
                        height={H}
                        style={{ width: "100%", height: "auto", borderRadius: "12px", border: "1px solid #27272a", cursor: "crosshair", display: "block" }}
                    />
                </div>

                <div style={{ flex: "0 0 240px", display: "flex", flexDirection: "column", gap: "12px" }}>
                    <div style={card}>
                        <div style={{ fontSize: "11px", color: "#a1a1aa", textTransform: "uppercase", letterSpacing: "0.04em" }}>Accuracy</div>
                        <div style={{ fontSize: "28px", fontWeight: "bold", color: stats.accuracy >= 70 ? "#22c55e" : stats.accuracy >= 40 ? "#f59e0b" : "#ef4444" }}>{stats.accuracy}%</div>
                        <div style={{ fontSize: "12px", color: "#71717a" }}>{stats.hits} hits / {stats.shots} shots</div>
                    </div>
                    <div style={card}>
                        <div style={{ fontSize: "11px", color: "#a1a1aa", textTransform: "uppercase", letterSpacing: "0.04em" }}>Avg Reaction</div>
                        <div style={{ fontSize: "28px", fontWeight: "bold", color: "#38bdf8" }}>{stats.avgReaction}ms</div>
                    </div>
                    <div style={card}>
                        <div style={{ fontSize: "11px", color: "#a1a1aa", textTransform: "uppercase", letterSpacing: "0.04em" }}>Tracking Accuracy</div>
                        <div style={{ fontSize: "28px", fontWeight: "bold", color: "#a855f7" }}>{stats.trackingAcc}%</div>
                    </div>
                    <div style={card}>
                        <div style={{ fontSize: "11px", color: "#a1a1aa", textTransform: "uppercase", letterSpacing: "0.04em" }}>Missed Targets</div>
                        <div style={{ fontSize: "28px", fontWeight: "bold", color: "#f59e0b" }}>{stats.misses}</div>
                    </div>

                    <div style={{ ...card, fontSize: "13px" }}>
                        <div style={{ fontWeight: "bold", marginBottom: "10px", color: "#e4e4e7" }}>Settings</div>
                        {[
                            { label: "Target Size", key: "targetSize", min: 12, max: 60, step: 2 },
                            { label: "Speed", key: "targetSpeed", min: 0.5, max: 10, step: 0.5 },
                            { label: "Spawn Rate (ms)", key: "spawnRate", min: 300, max: 3000, step: 100 },
                            { label: "Lifetime (ms)", key: "targetLifetime", min: 800, max: 5000, step: 200 },
                            { label: "Smoothing", key: "smoothing", min: 0, max: 0.95, step: 0.05 },
                        ].map(({ label, key, min, max, step }) => (
                            <div key={key} style={{ marginBottom: "8px" }}>
                                <div style={{ display: "flex", justifyContent: "space-between", color: "#a1a1aa", fontSize: "12px" }}>
                                    <span>{label}</span>
                                    <span>{settings[key]}</span>
                                </div>
                                <input
                                    type="range" min={min} max={max} step={step}
                                    value={settings[key]}
                                    onChange={(e) => setSettings((s) => ({ ...s, [key]: Number(e.target.value) }))}
                                    style={{ width: "100%", accentColor: "#ef4444" }}
                                />
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}
