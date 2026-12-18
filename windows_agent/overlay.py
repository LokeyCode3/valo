"""
LockOn Overlay — transparent HUD over your game.

Displays:
  - Real-time FPS and latency counters
  - YOLO detection bounding boxes, head regions, tracking IDs
  - Aim line and target indicator
  - FPS Boost toggle (F5) for real Windows performance optimizations

All elements are individually togglable from the web dashboard.

Controls:
  F5  = toggle FPS Boost
  F9  = toggle overlay visibility
  ESC = exit overlay

Usage:
    set LOCKON_MAC_HOST=192.168.1.8
    python overlay.py
"""

import asyncio
import json
import os
import sys
import threading
import time
import tkinter as tk

try:
    import websockets
except ImportError:
    print("Run: pip install websockets")
    sys.exit(1)

MAC_HOST = os.environ.get("LOCKON_MAC_HOST", "192.168.1.8")
MAC_PORT = int(os.environ.get("LOCKON_MAC_PORT", "8000"))
WS_DASHBOARD = f"ws://{MAC_HOST}:{MAC_PORT}/ws/dashboard"
WS_OVERLAY = f"ws://{MAC_HOST}:{MAC_PORT}/ws/overlay"

C_WHITE = "#FFFFFF"
C_GREEN = "#22C55E"
C_RED = "#EF4444"
C_AMBER = "#F59E0B"
C_MUTED = "#6B7280"
C_BOOST_ON = "#22D3EE"
C_BOOST_OFF = "#6B7280"
C_HUD_BG = "#111111"


class Overlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("LockOn Overlay")
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="black")
        self.root.attributes("-alpha", 0.88)
        self.root.wm_attributes("-transparentcolor", "black")

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.canvas = tk.Canvas(
            self.root, width=self.screen_w, height=self.screen_h,
            bg="black", highlightthickness=0,
        )
        self.canvas.pack()
        self._make_click_through()

        # State
        self.detections = None
        self.connected = False
        self.pipeline_fps = 0
        self.pipeline_latency = 0
        self.detection_count = 0
        self._visible = True

        # Overlay FPS tracking
        self._frame_times = []
        self._overlay_fps = 0

        # FPS Boost
        self.booster = None
        self._boost_active = False
        self._init_booster()

        # Settings from dashboard (defaults match OverlaySettings.jsx)
        self.settings = {
            "espEnabled": True,
            "showPersonBox": True,
            "showHeadBox": True,
            "showTrackingId": True,
            "showAimLine": True,
            "showTargetReticle": True,
            "showCrosshair": False,
            "showConfidence": True,
            "showVelocity": False,
            "espOpacity": 80,
            "lineThickness": 2,
            "personBoxColor": "#3B82F6",
            "headBoxColor": "#FACC15",
            "targetColor": "#EF4444",
            "aimLineColor": "#EF4444",
            "crosshairColor": "#4ADE80",
            "trackingColor": "#C084FC",
        }

        # Keybinds
        self.root.bind("<Escape>", lambda e: self._shutdown())
        self.root.bind("<F9>", lambda e: self._toggle_visibility())
        self.root.bind("<F5>", lambda e: self._toggle_boost())

        # Start WebSocket threads
        threading.Thread(target=self._ws_dashboard_loop, daemon=True).start()
        threading.Thread(target=self._ws_settings_loop, daemon=True).start()

        self._render_loop()

    def _init_booster(self):
        try:
            from fps_boost import FPSBooster
            self.booster = FPSBooster()
        except ImportError:
            self.booster = None

    def _make_click_through(self):
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        except Exception:
            pass

    def _toggle_visibility(self):
        self._visible = not self._visible
        if self._visible:
            self.root.deiconify()
        else:
            self.root.withdraw()

    def _toggle_boost(self):
        if not self.booster:
            return
        if self._boost_active:
            self.booster.revert()
            self._boost_active = False
        else:
            self.booster.boost()
            self._boost_active = True

    def _shutdown(self):
        if self.booster and self._boost_active:
            self.booster.revert()
        self.root.destroy()

    # ── WebSocket: detection data ─────────────────────────────────────

    def _ws_dashboard_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self._ws_dashboard_connect())

    async def _ws_dashboard_connect(self):
        while True:
            try:
                async with websockets.connect(WS_DASHBOARD) as ws:
                    self.connected = True
                    while True:
                        msg = await ws.recv()
                        data = json.loads(msg)
                        if data.get("type") == "detection":
                            self.detections = data
                            perf = data.get("performance", {})
                            self.pipeline_fps = perf.get("fps", 0)
                            self.pipeline_latency = perf.get("avg_latency_ms", 0)
                            self.detection_count = len(data.get("persons", []))
            except Exception:
                self.connected = False
                self.detections = None
                await asyncio.sleep(2)

    # ── WebSocket: settings from dashboard ────────────────────────────

    def _ws_settings_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self._ws_settings_connect())

    async def _ws_settings_connect(self):
        while True:
            try:
                async with websockets.connect(WS_OVERLAY) as ws:
                    while True:
                        msg = await ws.recv()
                        data = json.loads(msg)
                        if data.get("type") == "settings":
                            data.pop("type", None)
                            self.settings.update(data)
            except Exception:
                await asyncio.sleep(2)

    # ── Render ────────────────────────────────────────────────────────

    def _render_loop(self):
        now = time.perf_counter()
        self._frame_times.append(now)
        self._frame_times = [t for t in self._frame_times if now - t < 1.0]
        self._overlay_fps = len(self._frame_times)

        self.canvas.delete("hud")

        if self._visible:
            if self.detections:
                self._draw_detections(self.detections)
            self._draw_hud()

        self.root.after(16, self._render_loop)

    def _scale(self, bbox, fw=1920, fh=1080):
        sx = self.screen_w / fw
        sy = self.screen_h / fh
        return [bbox[0] * sx, bbox[1] * sy, bbox[2] * sx, bbox[3] * sy]

    def _draw_detections(self, data):
        s = self.settings
        if not s.get("espEnabled", True):
            if s.get("showCrosshair", False):
                self._draw_crosshair()
            return

        opacity = s.get("espOpacity", 80) / 100.0
        lw = int(s.get("lineThickness", 2))

        persons = data.get("persons", [])
        heads = data.get("heads", [])
        tracked = data.get("tracked", {})
        target = data.get("target")
        fw, fh = 1920, 1080

        # Person bounding boxes
        if s.get("showPersonBox", True):
            color = s.get("personBoxColor", "#3B82F6")
            for p in persons:
                b = self._scale(p["bbox"], fw, fh)
                self.canvas.create_rectangle(
                    b[0], b[1], b[2], b[3],
                    outline=color, width=lw, tags="hud",
                )
                if s.get("showConfidence", True):
                    conf = p.get("confidence", 0)
                    self.canvas.create_text(
                        b[0] + 4, b[1] - 4,
                        text=f"{conf:.0%}", fill=color,
                        font=("Consolas", 9), anchor="sw", tags="hud",
                    )

        # Head regions
        if s.get("showHeadBox", True):
            color = s.get("headBoxColor", "#FACC15")
            for h in heads:
                b = self._scale(h["bbox"], fw, fh)
                self.canvas.create_rectangle(
                    b[0], b[1], b[2], b[3],
                    outline=color, width=lw, dash=(3, 2), tags="hud",
                )

        # Tracking IDs
        if s.get("showTrackingId", True):
            color = s.get("trackingColor", "#C084FC")
            for oid, obj in tracked.items():
                cx = obj["centroid"][0] * (self.screen_w / fw)
                cy = obj["centroid"][1] * (self.screen_h / fh)

                self.canvas.create_text(
                    cx, cy - 24, text=f"ID:{oid}",
                    fill=color, font=("Consolas", 10, "bold"),
                    anchor="s", tags="hud",
                )

                if s.get("showVelocity", False):
                    vx = obj.get("velocity", [0, 0])[0]
                    vy = obj.get("velocity", [0, 0])[1]
                    if abs(vx) > 2 or abs(vy) > 2:
                        sc = 0.3
                        self.canvas.create_line(
                            cx, cy, cx + vx * sc, cy + vy * sc,
                            fill=color, width=1, arrow=tk.LAST, tags="hud",
                        )

        # Target indicator
        if s.get("showTargetReticle", True) and target:
            color = s.get("targetColor", "#EF4444")
            center = target.get("center", [0, 0])
            tx = center[0] * (self.screen_w / fw)
            ty = center[1] * (self.screen_h / fh)

            r = 20
            self.canvas.create_oval(
                tx - r, ty - r, tx + r, ty + r,
                outline=color, width=lw, tags="hud",
            )
            for args in [
                (tx - r - 6, ty, tx - r + 4, ty),
                (tx + r - 4, ty, tx + r + 6, ty),
                (tx, ty - r - 6, tx, ty - r + 4),
                (tx, ty + r - 4, tx, ty + r + 6),
            ]:
                self.canvas.create_line(*args, fill=color, width=lw, tags="hud")

            # Aim line
            if s.get("showAimLine", True):
                aim_color = s.get("aimLineColor", "#EF4444")
                scx, scy = self.screen_w / 2, self.screen_h / 2
                self.canvas.create_line(
                    scx, scy, tx, ty,
                    fill=aim_color, width=1, dash=(8, 4), tags="hud",
                )

        # Crosshair
        if s.get("showCrosshair", False):
            self._draw_crosshair()

    def _draw_crosshair(self):
        color = self.settings.get("crosshairColor", "#4ADE80")
        cx, cy = self.screen_w / 2, self.screen_h / 2
        s_len, gap = 16, 4
        for args in [
            (cx - s_len, cy, cx - gap, cy),
            (cx + gap, cy, cx + s_len, cy),
            (cx, cy - s_len, cx, cy - gap),
            (cx, cy + gap, cx, cy + s_len),
        ]:
            self.canvas.create_line(*args, fill=color, width=2, tags="hud")
        self.canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill=color, outline="", tags="hud")

    def _draw_hud(self):
        sw = self.screen_w
        y = 12

        # ── Top-left: FPS + Latency panel
        self.canvas.create_rectangle(
            0, 0, 320, 70, fill=C_HUD_BG, outline="", stipple="gray50", tags="hud",
        )

        fps_color = C_GREEN if self.pipeline_fps >= 30 else C_AMBER if self.pipeline_fps >= 15 else C_RED
        self.canvas.create_text(14, y, text="PIPELINE", fill=C_MUTED, font=("Consolas", 9), anchor="nw", tags="hud")
        self.canvas.create_text(14, y + 14, text=f"{self.pipeline_fps:.0f} FPS", fill=fps_color, font=("Consolas", 18, "bold"), anchor="nw", tags="hud")

        lat_color = C_GREEN if self.pipeline_latency < 50 else C_AMBER if self.pipeline_latency < 100 else C_RED
        self.canvas.create_text(130, y, text="LATENCY", fill=C_MUTED, font=("Consolas", 9), anchor="nw", tags="hud")
        self.canvas.create_text(130, y + 14, text=f"{self.pipeline_latency:.0f}ms", fill=lat_color, font=("Consolas", 18, "bold"), anchor="nw", tags="hud")

        self.canvas.create_text(240, y, text="OVERLAY", fill=C_MUTED, font=("Consolas", 9), anchor="nw", tags="hud")
        self.canvas.create_text(240, y + 14, text=f"{self._overlay_fps} FPS", fill=C_WHITE, font=("Consolas", 18, "bold"), anchor="nw", tags="hud")

        self.canvas.create_text(14, y + 46, text=f"TARGETS: {self.detection_count}", fill=C_WHITE, font=("Consolas", 10), anchor="nw", tags="hud")

        # ── Top-right: Connection + Boost + ESP status
        self.canvas.create_rectangle(sw - 280, 0, sw, 90, fill=C_HUD_BG, outline="", stipple="gray50", tags="hud")

        conn_text = "CONNECTED" if self.connected else "DISCONNECTED"
        conn_color = C_GREEN if self.connected else C_RED
        self.canvas.create_oval(sw - 268, y + 2, sw - 258, y + 12, fill=conn_color, outline="", tags="hud")
        self.canvas.create_text(sw - 252, y, text=conn_text, fill=conn_color, font=("Consolas", 10, "bold"), anchor="nw", tags="hud")

        boost_on = self._boost_active
        boost_text = "FPS BOOST: ON" if boost_on else "FPS BOOST: OFF"
        boost_color = C_BOOST_ON if boost_on else C_BOOST_OFF
        self.canvas.create_text(sw - 268, y + 20, text=boost_text, fill=boost_color, font=("Consolas", 11, "bold"), anchor="nw", tags="hud")

        if boost_on and self.booster:
            status = self.booster.get_status()
            self.canvas.create_text(sw - 268, y + 38, text=f"{status['count']} optimizations active", fill=C_BOOST_ON, font=("Consolas", 9), anchor="nw", tags="hud")
        else:
            self.canvas.create_text(sw - 268, y + 38, text="Press F5 to activate", fill=C_MUTED, font=("Consolas", 9), anchor="nw", tags="hud")

        esp_on = self.settings.get("espEnabled", True)
        esp_text = "ESP: ON" if esp_on else "ESP: OFF"
        esp_color = C_GREEN if esp_on else C_RED
        self.canvas.create_text(sw - 268, y + 56, text=esp_text, fill=esp_color, font=("Consolas", 10, "bold"), anchor="nw", tags="hud")

        # ── Bottom bar: controls
        self.canvas.create_rectangle(sw / 2 - 200, self.screen_h - 30, sw / 2 + 200, self.screen_h, fill=C_HUD_BG, outline="", stipple="gray50", tags="hud")
        self.canvas.create_text(sw / 2, self.screen_h - 15, text="F5 Boost  |  F9 Toggle  |  ESC Exit", fill=C_MUTED, font=("Consolas", 10), anchor="center", tags="hud")

    def run(self):
        print(f"╔══════════════════════════════════════╗")
        print(f"║       LockOn Overlay v2.0            ║")
        print(f"╠══════════════════════════════════════╣")
        print(f"║  Connecting to {MAC_HOST}:{MAC_PORT:<13}║")
        print(f"║  Screen: {self.screen_w}x{self.screen_h:<23}║")
        print(f"╠══════════════════════════════════════╣")
        print(f"║  F5  = Toggle FPS Boost              ║")
        print(f"║  F9  = Toggle Overlay Visibility     ║")
        print(f"║  ESC = Exit                          ║")
        print(f"║                                      ║")
        print(f"║  Settings sync from web dashboard    ║")
        print(f"╚══════════════════════════════════════╝")
        self.root.mainloop()


if __name__ == "__main__":
    overlay = Overlay()
    overlay.run()
