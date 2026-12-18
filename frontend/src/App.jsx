import React, { useCallback, useEffect, useState } from "react";
import axios from "axios";
import VideoPlayer from "./components/VideoPlayer.jsx";
import Analytics from "./components/Analytics.jsx";
import AimTrainer from "./components/AimTrainer.jsx";
import LivePreview from "./components/LivePreview.jsx";
import DetectionOverlay from "./components/DetectionOverlay.jsx";
import PerformanceGraphs from "./components/PerformanceGraphs.jsx";
import ConnectionStatus from "./components/ConnectionStatus.jsx";
import OverlaySettings, { DEFAULT_SETTINGS } from "./components/OverlaySettings.jsx";

const API_BASE_URL = import.meta.env.VITE_API_URL || `http://${window.location.hostname}:8000`;
const ALLOWED_EXTENSIONS = [".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"];

const TABS = [
    { id: "dashboard", label: "Dashboard" },
    { id: "live", label: "Live Detection" },
    { id: "upload", label: "Video Analysis" },
    { id: "trainer", label: "Aim Trainer" },
];

export default function App() {
    const [tab, setTab] = useState("dashboard");
    const [backendStatus, setBackendStatus] = useState("Checking backend...");
    const [backendOnline, setBackendOnline] = useState(false);

    const [file, setFile] = useState(null);
    const [videoUrl, setVideoUrl] = useState(null);
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [statusMessage, setStatusMessage] = useState("");
    const [error, setError] = useState(null);
    const [seekRequest, setSeekRequest] = useState(null);

    const [liveDetection, setLiveDetection] = useState(null);
    const [livePerformance, setLivePerformance] = useState(null);
    const [overlaySettings, setOverlaySettings] = useState(() => {
        try { const saved = localStorage.getItem("lockon_overlay"); return saved ? JSON.parse(saved) : DEFAULT_SETTINGS; }
        catch { return DEFAULT_SETTINGS; }
    });

    useEffect(() => {
        localStorage.setItem("lockon_overlay", JSON.stringify(overlaySettings));
        axios.post(`${API_BASE_URL}/overlay/settings`, overlaySettings).catch(() => {});
    }, [overlaySettings]);

    useEffect(() => {
        let active = true;
        axios
            .get(`${API_BASE_URL}/`)
            .then((res) => {
                if (!active) return;
                setBackendOnline(true);
                setBackendStatus(`Connected (${res.data?.application || "Backend"})`);
            })
            .catch(() => {
                if (!active) return;
                setBackendOnline(false);
                setBackendStatus("Disconnected — start FastAPI backend on port 8000");
            });
        return () => { active = false; };
    }, []);

    useEffect(() => {
        return () => { if (videoUrl) URL.revokeObjectURL(videoUrl); };
    }, [videoUrl]);

    function handleFileSelect(e) {
        const selected = e.target.files?.[0] || null;
        setError(null);
        setResult(null);
        setUploadProgress(0);
        setStatusMessage("");

        if (!selected) { setFile(null); setVideoUrl(null); return; }

        const lowerName = selected.name.toLowerCase();
        const valid = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
        if (!valid) {
            setError(`Unsupported file type. Please select a video (${ALLOWED_EXTENSIONS.join(", ")}).`);
            setFile(null); setVideoUrl(null); return;
        }
        if (selected.size === 0) {
            setError("Selected video file is empty.");
            setFile(null); setVideoUrl(null); return;
        }

        if (videoUrl) URL.revokeObjectURL(videoUrl);
        setFile(selected);
        setVideoUrl(URL.createObjectURL(selected));
    }

    async function analyze() {
        if (!file) { setError("Please choose a gameplay video file before analyzing."); return; }
        const formData = new FormData();
        formData.append("file", file);
        setLoading(true); setError(null); setUploadProgress(0); setStatusMessage("Uploading video...");
        try {
            const response = await axios.post(`${API_BASE_URL}/analyze`, formData, {
                onUploadProgress: (p) => {
                    if (p.total) {
                        const pct = Math.round((p.loaded * 100) / p.total);
                        setUploadProgress(pct);
                        if (pct >= 100) setStatusMessage("Processing video frames...");
                    }
                },
            });
            setResult(response.data);
            setStatusMessage("Analysis complete");
        } catch (err) {
            setError(err.response?.data?.detail || err.message || "Video analysis failed");
            setStatusMessage("");
        } finally { setLoading(false); }
    }

    function handleSeek(ts) { setSeekRequest({ time: ts, nonce: Date.now() }); }

    const onDetection = useCallback((data) => {
        setLiveDetection(data);
        if (data?.performance) setLivePerformance(data.performance);
    }, []);

    return (
        <main style={{ background: "#09090b", color: "#ffffff", minHeight: "100vh", fontFamily: "Arial, sans-serif" }}>
            <div style={{ maxWidth: "1120px", margin: "0 auto", padding: "24px 24px 48px" }}>
                {/* Header */}
                <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "8px" }}>
                    <div>
                        <h1 style={{ margin: 0, fontSize: "28px" }}>Project LockOn</h1>
                        <p style={{ margin: "4px 0 0", color: "#a1a1aa", fontSize: "14px" }}>Gameplay Companion — Detection • Tracking • Training</p>
                    </div>
                    <div style={{ padding: "8px 14px", borderRadius: "999px", background: "#18181b", border: "1px solid #27272a", fontSize: "13px", color: backendOnline ? "#22c55e" : "#ef4444" }}>
                        ● {backendStatus}
                    </div>
                </header>

                {/* Tab bar */}
                <nav style={{ display: "flex", gap: "4px", marginBottom: "24px", borderBottom: "1px solid #27272a", paddingBottom: "0" }}>
                    {TABS.map((t) => (
                        <button
                            key={t.id}
                            onClick={() => setTab(t.id)}
                            style={{
                                padding: "10px 18px",
                                background: "transparent",
                                border: "none",
                                borderBottom: tab === t.id ? "2px solid #ef4444" : "2px solid transparent",
                                color: tab === t.id ? "#ffffff" : "#71717a",
                                fontWeight: tab === t.id ? "bold" : "normal",
                                fontSize: "14px",
                                cursor: "pointer",
                                transition: "all 0.15s",
                            }}
                        >
                            {t.label}
                        </button>
                    ))}
                </nav>

                {/* ── Dashboard ────────────────────── */}
                {tab === "dashboard" && (
                    <>
                        <ConnectionStatus />
                        <div style={{ marginTop: "24px" }}>
                            <OverlaySettings settings={overlaySettings} onChange={setOverlaySettings} />
                        </div>
                        {livePerformance && <div style={{ marginTop: "24px" }}><PerformanceGraphs performance={livePerformance} /></div>}
                        {!livePerformance && (
                            <div style={{ marginTop: "24px", background: "#18181b", border: "1px solid #27272a", borderRadius: "12px", padding: "32px", textAlign: "center", color: "#52525b" }}>
                                Performance graphs populate when the live detection pipeline is active.
                                <br />Switch to <strong style={{ color: "#a1a1aa" }}>Live Detection</strong> and connect the Windows agent to begin.
                            </div>
                        )}
                    </>
                )}

                {/* ── Live Detection ───────────────── */}
                {tab === "live" && (
                    <>
                        <LivePreview onDetection={onDetection} />
                        <DetectionOverlay detection={liveDetection} settings={overlaySettings} />
                        {livePerformance && <PerformanceGraphs performance={livePerformance} />}
                    </>
                )}

                {/* ── Video Upload Analysis ────────── */}
                {tab === "upload" && (
                    <>
                        <section style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "12px", padding: "20px", marginBottom: "24px" }}>
                            <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: "14px" }}>
                                <input type="file" accept="video/*" onChange={handleFileSelect} style={{ color: "#e4e4e7" }} />
                                <button
                                    onClick={analyze}
                                    disabled={loading || !file}
                                    style={{
                                        padding: "10px 20px",
                                        background: loading || !file ? "#27272a" : "#ef4444",
                                        color: "#ffffff", border: "none", borderRadius: "8px",
                                        fontWeight: "bold", cursor: loading || !file ? "not-allowed" : "pointer",
                                    }}
                                >
                                    {loading ? "Analyzing..." : "Analyze Video"}
                                </button>
                                {statusMessage && (
                                    <span style={{ fontSize: "13px", color: "#a1a1aa" }}>
                                        {statusMessage}{loading && uploadProgress > 0 && uploadProgress < 100 ? ` (${uploadProgress}%)` : ""}
                                    </span>
                                )}
                            </div>
                            {loading && (
                                <div style={{ marginTop: "14px", height: "6px", background: "#09090b", borderRadius: "999px", overflow: "hidden" }}>
                                    <div style={{ width: `${uploadProgress || 15}%`, height: "100%", background: "#ef4444", transition: "width 0.2s ease" }} />
                                </div>
                            )}
                            {error && (
                                <div role="alert" style={{ marginTop: "14px", padding: "10px 14px", background: "rgba(239,68,68,0.12)", border: "1px solid #ef4444", borderRadius: "8px", color: "#fca5a5", fontSize: "14px" }}>
                                    {error}
                                </div>
                            )}
                        </section>
                        <VideoPlayer videoUrl={videoUrl} seekRequest={seekRequest} crosshairInfo={result?.crosshair_analysis} />
                        <Analytics result={result} onSeek={handleSeek} />
                    </>
                )}

                {/* ── Aim Trainer ──────────────────── */}
                {tab === "trainer" && <AimTrainer />}
            </div>
        </main>
    );
}
