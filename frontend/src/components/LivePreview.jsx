import React, { useEffect, useRef, useState } from "react";

const WS_URL = import.meta.env.VITE_WS_URL || `ws://${window.location.hostname}:8000/ws/dashboard`;

export default function LivePreview({ onDetection }) {
    const wsRef = useRef(null);
    const imgRef = useRef(null);
    const [connected, setConnected] = useState(false);
    const [frameCount, setFrameCount] = useState(0);
    const reconnectTimer = useRef(null);

    useEffect(() => {
        let active = true;

        function connect() {
            if (!active) return;
            const ws = new WebSocket(WS_URL);
            wsRef.current = ws;

            ws.onopen = () => {
                setConnected(true);
            };

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.type === "detection" && data.frame_b64 && imgRef.current) {
                        imgRef.current.src = `data:image/jpeg;base64,${data.frame_b64}`;
                        setFrameCount((c) => c + 1);
                    }
                    if (onDetection) onDetection(data);
                } catch {}
            };

            ws.onclose = () => {
                setConnected(false);
                if (active) reconnectTimer.current = setTimeout(connect, 2000);
            };

            ws.onerror = () => ws.close();
        }

        connect();
        return () => {
            active = false;
            clearTimeout(reconnectTimer.current);
            wsRef.current?.close();
        };
    }, [onDetection]);

    function sendCrosshairUpdate(e) {
        const rect = e.currentTarget.getBoundingClientRect();
        const x = ((e.clientX - rect.left) / rect.width) * 1280;
        const y = ((e.clientY - rect.top) / rect.height) * 720;
        wsRef.current?.send(JSON.stringify({ type: "crosshair_update", x, y }));
    }

    return (
        <section style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "12px", padding: "20px", marginBottom: "24px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
                <div>
                    <h2 style={{ margin: 0, fontSize: "18px" }}>Live Preview</h2>
                    <span style={{ fontSize: "13px", color: "#a1a1aa" }}>
                        {connected ? `Receiving — ${frameCount} frames` : "Waiting for agent connection…"}
                    </span>
                </div>
                <div style={{ padding: "6px 12px", borderRadius: "999px", background: "#09090b", border: "1px solid #27272a", fontSize: "12px", color: connected && frameCount > 0 ? "#22c55e" : connected ? "#f59e0b" : "#71717a" }}>
                    ● {connected && frameCount > 0 ? "Live" : connected ? "Waiting for agent" : "Offline"}
                </div>
            </div>
            <div
                onClick={sendCrosshairUpdate}
                style={{ position: "relative", width: "100%", background: "#09090b", borderRadius: "8px", overflow: "hidden", aspectRatio: "16/9", cursor: "crosshair" }}
            >
                {connected && frameCount > 0 ? (
                    <img ref={imgRef} alt="Live feed" style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }} />
                ) : (
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#52525b", fontSize: "15px" }}>
                        No live feed — start the Windows agent and connect
                    </div>
                )}
            </div>
        </section>
    );
}
