import React from "react";

const SECTION = { marginBottom: "18px" };
const LABEL = { display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "13px", color: "#d4d4d8", marginBottom: "6px" };
const SLIDER = { width: "100%", accentColor: "#ef4444", cursor: "pointer" };
const TOGGLE_TRACK = (on) => ({
    position: "relative", width: "36px", height: "20px", borderRadius: "10px",
    background: on ? "#22c55e" : "#3f3f46", cursor: "pointer", transition: "background 0.2s", flexShrink: 0,
});
const TOGGLE_THUMB = (on) => ({
    position: "absolute", top: "2px", left: on ? "18px" : "2px", width: "16px", height: "16px",
    borderRadius: "50%", background: "#fff", transition: "left 0.2s",
});
const DIVIDER = { borderTop: "1px solid #27272a", margin: "14px 0" };
const COLOR_DOT = (color) => ({
    display: "inline-block", width: "10px", height: "10px", borderRadius: "50%",
    background: color, marginRight: "8px", verticalAlign: "middle",
});

function Toggle({ label, value, onChange, color }) {
    return (
        <div style={LABEL}>
            <span>{color && <span style={COLOR_DOT(color)} />}{label}</span>
            <div style={TOGGLE_TRACK(value)} onClick={() => onChange(!value)}>
                <div style={TOGGLE_THUMB(value)} />
            </div>
        </div>
    );
}

function Slider({ label, value, onChange, min = 0, max = 100, step = 1, suffix = "" }) {
    return (
        <div style={SECTION}>
            <div style={LABEL}>
                <span>{label}</span>
                <span style={{ color: "#a1a1aa" }}>{value}{suffix}</span>
            </div>
            <input type="range" min={min} max={max} step={step} value={value} onChange={e => onChange(Number(e.target.value))} style={SLIDER} />
        </div>
    );
}

export const DEFAULT_SETTINGS = {
    espEnabled: true,
    showPersonBox: true,
    showHeadBox: true,
    showTrackingId: true,
    showAimLine: true,
    showTargetReticle: true,
    showCrosshair: false,
    showConfidence: true,
    showVelocity: false,
    showHud: true,
    showFpsCounter: true,
    showLatency: true,
    showTargetCount: true,
    showBoostStatus: true,
    espOpacity: 80,
    lineThickness: 2,
    personBoxColor: "#3B82F6",
    headBoxColor: "#FACC15",
    targetColor: "#EF4444",
    aimLineColor: "#EF4444",
    crosshairColor: "#4ADE80",
    trackingColor: "#C084FC",
};

export default function OverlaySettings({ settings, onChange }) {
    const s = { ...DEFAULT_SETTINGS, ...settings };
    const set = (key) => (val) => onChange({ ...s, [key]: val });

    return (
        <section style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "12px", padding: "20px" }}>
            <h2 style={{ margin: "0 0 16px", fontSize: "18px" }}>Overlay settings</h2>

            {/* Master ESP toggle */}
            <Toggle label="ESP overlay" value={s.espEnabled} onChange={set("espEnabled")} />
            <div style={DIVIDER} />

            {/* Individual element toggles */}
            <div style={{ opacity: s.espEnabled ? 1 : 0.4, pointerEvents: s.espEnabled ? "auto" : "none" }}>
                <div style={{ fontSize: "11px", color: "#71717a", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "10px" }}>Elements</div>

                <Toggle label="Player bounding box" value={s.showPersonBox} onChange={set("showPersonBox")} color={s.personBoxColor} />
                <Toggle label="Head region" value={s.showHeadBox} onChange={set("showHeadBox")} color={s.headBoxColor} />
                <Toggle label="Tracking ID" value={s.showTrackingId} onChange={set("showTrackingId")} color={s.trackingColor} />
                <Toggle label="Target reticle" value={s.showTargetReticle} onChange={set("showTargetReticle")} color={s.targetColor} />
                <Toggle label="Aim line" value={s.showAimLine} onChange={set("showAimLine")} color={s.aimLineColor} />
                <Toggle label="Confidence %" value={s.showConfidence} onChange={set("showConfidence")} />
                <Toggle label="Velocity arrow" value={s.showVelocity} onChange={set("showVelocity")} />

                <div style={DIVIDER} />
                <div style={{ fontSize: "11px", color: "#71717a", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "10px" }}>Crosshair</div>
                <Toggle label="Custom crosshair" value={s.showCrosshair} onChange={set("showCrosshair")} color={s.crosshairColor} />
                <p style={{ fontSize: "11px", color: "#52525b", margin: "0 0 10px" }}>Turn off if using the game's built-in crosshair</p>

                <div style={DIVIDER} />
                <div style={{ fontSize: "11px", color: "#71717a", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "10px" }}>Appearance</div>

                <Slider label="ESP opacity" value={s.espOpacity} onChange={set("espOpacity")} min={10} max={100} step={5} suffix="%" />
                <Slider label="Line thickness" value={s.lineThickness} onChange={set("lineThickness")} min={1} max={5} step={0.5} suffix="px" />

                <div style={DIVIDER} />
                <div style={{ fontSize: "11px", color: "#71717a", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "10px" }}>HUD</div>
                <Toggle label="Show HUD" value={s.showHud} onChange={set("showHud")} />
                <div style={{ opacity: s.showHud ? 1 : 0.4, pointerEvents: s.showHud ? "auto" : "none", paddingLeft: "12px" }}>
                    <Toggle label="FPS counter" value={s.showFpsCounter} onChange={set("showFpsCounter")} />
                    <Toggle label="Latency" value={s.showLatency} onChange={set("showLatency")} />
                    <Toggle label="Target count" value={s.showTargetCount} onChange={set("showTargetCount")} />
                    <Toggle label="Boost status" value={s.showBoostStatus} onChange={set("showBoostStatus")} />
                </div>
            </div>
        </section>
    );
}
