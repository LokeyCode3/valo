import React from "react";
import { DEFAULT_SETTINGS } from "./OverlaySettings";

export default function DetectionOverlay({ detection, settings }) {
    if (!detection || !detection.persons || detection.persons.length === 0) {
        return null;
    }

    const s = { ...DEFAULT_SETTINGS, ...settings };
    const { persons, heads, tracked, target, aim } = detection;
    const fw = 1280;
    const fh = 720;
    const opacity = s.espOpacity / 100;
    const sw = s.lineThickness;

    return (
        <section style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "12px", padding: "20px", marginBottom: "24px" }}>
            <h2 style={{ margin: "0 0 14px", fontSize: "18px" }}>Detection overlay</h2>
            <svg viewBox={`0 0 ${fw} ${fh}`} style={{ width: "100%", height: "auto", background: "#09090b", borderRadius: "8px", border: "1px solid #27272a" }}>

                {s.espEnabled && (<g opacity={opacity}>
                    {/* Person bounding boxes */}
                    {s.showPersonBox && persons.map((p, i) => {
                        const [x1, y1, x2, y2] = p.bbox;
                        return (
                            <g key={`p${i}`}>
                                <rect x={x1} y={y1} width={x2 - x1} height={y2 - y1} fill="none" stroke={s.personBoxColor} strokeWidth={sw} strokeDasharray="6 3" />
                                {s.showConfidence && (
                                    <text x={x1 + 4} y={y1 - 4} fill={s.personBoxColor} fontSize="12" fontFamily="monospace">
                                        {(p.confidence * 100).toFixed(0)}%
                                    </text>
                                )}
                            </g>
                        );
                    })}

                    {/* Head regions */}
                    {s.showHeadBox && (heads || []).map((h, i) => {
                        const [x1, y1, x2, y2] = h.bbox;
                        return (
                            <rect key={`h${i}`} x={x1} y={y1} width={x2 - x1} height={y2 - y1} fill="none" stroke={s.headBoxColor} strokeWidth={sw} />
                        );
                    })}

                    {/* Tracked IDs */}
                    {s.showTrackingId && tracked && Object.entries(tracked).map(([id, obj]) => (
                        <g key={`t${id}`}>
                            <text x={obj.centroid[0]} y={obj.centroid[1] - 8} fill={s.trackingColor} fontSize="13" fontFamily="monospace" textAnchor="middle">
                                ID:{id}
                            </text>
                            {s.showVelocity && obj.velocity && (Math.abs(obj.velocity[0]) > 2 || Math.abs(obj.velocity[1]) > 2) && (
                                <line
                                    x1={obj.centroid[0]} y1={obj.centroid[1]}
                                    x2={obj.centroid[0] + obj.velocity[0] * 0.5} y2={obj.centroid[1] + obj.velocity[1] * 0.5}
                                    stroke={s.trackingColor} strokeWidth="1.5" markerEnd="url(#arrowhead)"
                                />
                            )}
                        </g>
                    ))}

                    {/* Target indicator */}
                    {s.showTargetReticle && target && (
                        <g>
                            <circle cx={target.center[0]} cy={target.center[1]} r="20" fill="none" stroke={s.targetColor} strokeWidth={sw} />
                            <line x1={target.center[0] - 28} y1={target.center[1]} x2={target.center[0] - 8} y2={target.center[1]} stroke={s.targetColor} strokeWidth={sw * 0.75} />
                            <line x1={target.center[0] + 8} y1={target.center[1]} x2={target.center[0] + 28} y2={target.center[1]} stroke={s.targetColor} strokeWidth={sw * 0.75} />
                            <line x1={target.center[0]} y1={target.center[1] - 28} x2={target.center[0]} y2={target.center[1] - 8} stroke={s.targetColor} strokeWidth={sw * 0.75} />
                            <line x1={target.center[0]} y1={target.center[1] + 8} x2={target.center[0]} y2={target.center[1] + 28} stroke={s.targetColor} strokeWidth={sw * 0.75} />
                        </g>
                    )}

                    {/* Aim line from center to target */}
                    {s.showAimLine && aim && aim.has_target && target && (
                        <line x1={fw / 2} y1={fh / 2} x2={target.center[0]} y2={target.center[1]} stroke={aim.on_target ? "#22c55e" : s.aimLineColor} strokeWidth="1" strokeDasharray="4 4" opacity="0.7" />
                    )}
                </g>)}

                {/* Crosshair — independent of ESP toggle */}
                {s.showCrosshair && (
                    <g opacity="0.7">
                        <line x1={fw / 2 - 16} y1={fh / 2} x2={fw / 2 - 5} y2={fh / 2} stroke={s.crosshairColor} strokeWidth="2" />
                        <line x1={fw / 2 + 5} y1={fh / 2} x2={fw / 2 + 16} y2={fh / 2} stroke={s.crosshairColor} strokeWidth="2" />
                        <line x1={fw / 2} y1={fh / 2 - 16} x2={fw / 2} y2={fh / 2 - 5} stroke={s.crosshairColor} strokeWidth="2" />
                        <line x1={fw / 2} y1={fh / 2 + 5} x2={fw / 2} y2={fh / 2 + 16} stroke={s.crosshairColor} strokeWidth="2" />
                        <circle cx={fw / 2} cy={fh / 2} r="2" fill={s.crosshairColor} />
                    </g>
                )}
            </svg>

            {/* Stats row */}
            <div style={{ display: "flex", gap: "20px", flexWrap: "wrap", marginTop: "12px", fontSize: "13px", color: "#a1a1aa" }}>
                <span>Persons: <strong style={{ color: s.personBoxColor }}>{persons.length}</strong></span>
                <span>Heads: <strong style={{ color: s.headBoxColor }}>{(heads || []).length}</strong></span>
                <span>Tracked: <strong style={{ color: s.trackingColor }}>{tracked ? Object.keys(tracked).length : 0}</strong></span>
                {aim && aim.has_target && (
                    <>
                        <span>Distance: <strong style={{ color: aim.on_target ? "#22c55e" : s.targetColor }}>{aim.distance_px}px</strong></span>
                        <span>On target: <strong style={{ color: aim.on_target ? "#22c55e" : "#71717a" }}>{aim.on_target ? "Yes" : "No"}</strong></span>
                    </>
                )}
                <span>Latency: <strong style={{ color: "#e4e4e7" }}>{detection.processing_ms}ms</strong></span>
            </div>
        </section>
    );
}
