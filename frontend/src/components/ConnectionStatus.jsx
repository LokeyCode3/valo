import React, { useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL || `http://${window.location.hostname}:8000`;

export default function ConnectionStatus() {
    const [status, setStatus] = useState(null);

    useEffect(() => {
        let active = true;
        function poll() {
            fetch(`${API}/pipeline/status`)
                .then((r) => r.json())
                .then((d) => { if (active) setStatus(d); })
                .catch(() => { if (active) setStatus(null); });
        }
        poll();
        const id = setInterval(poll, 3000);
        return () => { active = false; clearInterval(id); };
    }, []);

    const online = status !== null;
    const agentConnected = status?.agent_connected || false;
    const pipelineActive = status?.active || false;
    const perf = status?.performance;

    const dot = (on) => (
        <span style={{ display: "inline-block", width: "8px", height: "8px", borderRadius: "50%", background: on ? "#22c55e" : "#ef4444", marginRight: "8px" }} />
    );

    return (
        <section style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "12px", padding: "20px", marginBottom: "24px" }}>
            <h2 style={{ margin: "0 0 14px", fontSize: "18px" }}>Connection Status</h2>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "14px" }}>
                <div style={{ padding: "12px", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>
                    <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>Mac Backend</div>
                    <div style={{ fontSize: "14px" }}>{dot(online)}{online ? "Online" : "Offline"}</div>
                </div>
                <div style={{ padding: "12px", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>
                    <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>Windows Agent</div>
                    <div style={{ fontSize: "14px" }}>{dot(agentConnected)}{agentConnected ? "Connected" : "Disconnected"}</div>
                </div>
                <div style={{ padding: "12px", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>
                    <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>Vision Pipeline</div>
                    <div style={{ fontSize: "14px" }}>{dot(pipelineActive)}{pipelineActive ? "Active" : "Idle"}</div>
                </div>
                {perf && (<>
                    <div style={{ padding: "12px", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>
                        <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>Pipeline FPS</div>
                        <div style={{ fontSize: "22px", fontWeight: "bold", color: perf.fps >= 30 ? "#22c55e" : perf.fps >= 15 ? "#f59e0b" : "#ef4444" }}>{perf.fps}</div>
                    </div>
                    <div style={{ padding: "12px", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>
                        <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>Latency</div>
                        <div style={{ fontSize: "22px", fontWeight: "bold", color: perf.avg_latency_ms < 50 ? "#22c55e" : perf.avg_latency_ms < 100 ? "#f59e0b" : "#ef4444" }}>{perf.avg_latency_ms?.toFixed(0) || 0}ms</div>
                    </div>
                    <div style={{ padding: "12px", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>
                        <div style={{ fontSize: "12px", color: "#a1a1aa", marginBottom: "6px" }}>Detections/frame</div>
                        <div style={{ fontSize: "22px", fontWeight: "bold", color: "#c084fc" }}>{perf.avg_detections?.toFixed(1) || 0}</div>
                    </div>
                </>)}
            </div>
        </section>
    );
}
