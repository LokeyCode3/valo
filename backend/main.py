import asyncio
import base64
import json
import logging
import os
import shutil
import time
import uuid

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from video_processor import analyze_video
from database.models import SessionStore, init_db
from companion.receiver import FrameReceiver
from companion.pipeline import VisionPipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


class _NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

app = FastAPI(title="Project LockOn — Gameplay Companion")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://0.0.0.0:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}

store = SessionStore()
receiver = FrameReceiver()
pipeline: VisionPipeline | None = None
dashboard_clients: list[WebSocket] = []
overlay_clients: list[WebSocket] = []
agent_ws: WebSocket | None = None
overlay_settings: dict = {}


def get_pipeline() -> VisionPipeline:
    global pipeline
    if pipeline is None:
        pipeline = VisionPipeline()
    return pipeline


@app.on_event("startup")
async def startup():
    init_db()
    logger.info("Database initialised")


@app.get("/")
def home():
    return {"status": "running", "application": "Gameplay Analytics"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "agent_connected": receiver.connected,
        "frames_received": receiver.frame_count,
    }


# ── Existing video-upload analysis ──────────────────────────────────

@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    safe_name = os.path.basename(file.filename)
    _, ext = os.path.splitext(safe_name.lower())
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{ext}'. Supported: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    unique_name = f"{uuid.uuid4().hex}_{safe_name}"
    path = os.path.join(UPLOAD_DIR, unique_name)

    with open(path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    try:
        if os.path.getsize(path) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        result = analyze_video(path)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        if os.path.exists(path):
            os.remove(path)


# ── Session history ─────────────────────────────────────────────────

@app.get("/sessions")
def list_sessions(limit: int = 20):
    return store.list_sessions(limit)


@app.get("/sessions/{session_id}/analytics")
def session_analytics(session_id: int):
    return store.get_session_analytics(session_id)


@app.get("/sessions/{session_id}/detections")
def session_detections(session_id: int, limit: int = 500):
    return store.get_session_detections(session_id, limit)


# ── WebSocket: Windows agent sends frames ───────────────────────────

@app.websocket("/ws/frames")
async def ws_agent_frames(ws: WebSocket):
    global agent_ws
    await ws.accept()
    receiver.set_connected(True)
    agent_ws = ws
    logger.info("Windows agent connected")

    session_id = store.create_session(source="live")
    pipe = get_pipeline()
    frame_idx = 0
    t_start = time.time()

    try:
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.receive":
                raw = msg.get("bytes")
                if raw:
                    frame = await receiver.handle_frame(raw)
                else:
                    text = msg.get("text", "")
                    payload = json.loads(text)
                    frame_b64 = payload.get("frame", "")
                    raw = base64.b64decode(frame_b64)
                    frame = await receiver.handle_frame(raw)
            else:
                continue
            if frame is None:
                continue

            result = pipe.process_frame(frame)

            ts = time.time() - t_start
            store.save_detection(
                session_id, frame_idx, ts,
                result["persons"],
                result["tracked"],
                result["aim"],
            )

            perf = result["performance"]
            if frame_idx % 30 == 0:
                store.save_analytics(
                    session_id, perf["fps"], perf["avg_latency_ms"],
                    len(result["persons"]), perf["avg_confidence"],
                )

            _, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            b64 = base64.b64encode(jpg.tobytes()).decode("ascii")

            payload = json.dumps({
                "type": "detection",
                "frame_b64": b64,
                "frame_index": frame_idx,
                "timestamp_sec": round(ts, 3),
                **result,
            }, cls=_NumpyEncoder)
            for client in list(dashboard_clients):
                try:
                    await client.send_text(payload)
                except Exception:
                    dashboard_clients.remove(client)

            ack = json.dumps({
                "status": "ok",
                "frame_index": frame_idx,
                "detections": {
                    "persons": len(result["persons"]),
                    "heads": len(result["heads"]),
                    "tracked": len(result["tracked"]),
                    "processing_ms": result.get("processing_ms", 0),
                },
            })
            await ws.send_text(ack)
            frame_idx += 1
    except WebSocketDisconnect:
        logger.info("Windows agent disconnected")
    finally:
        receiver.set_connected(False)
        agent_ws = None
        store.end_session(session_id)


# ── WebSocket: dashboard clients receive live detections ────────────

@app.websocket("/ws/dashboard")
async def ws_dashboard(ws: WebSocket):
    await ws.accept()
    dashboard_clients.append(ws)
    logger.info("Dashboard client connected (%d total)", len(dashboard_clients))
    try:
        while True:
            msg = await ws.receive_text()
            data = json.loads(msg)
            if data.get("type") == "crosshair_update":
                pipe = get_pipeline()
                pipe.update_crosshair(data["x"], data["y"])
    except WebSocketDisconnect:
        pass
    finally:
        if ws in dashboard_clients:
            dashboard_clients.remove(ws)
        logger.info("Dashboard client disconnected (%d total)", len(dashboard_clients))


# ── WebSocket: pipeline status (lightweight polling alternative) ────

@app.get("/pipeline/status")
def pipeline_status():
    if pipeline and pipeline.latest:
        return {
            "active": True,
            "agent_connected": receiver.connected,
            "performance": pipeline.latest.get("performance"),
        }
    return {"active": False, "agent_connected": receiver.connected}


# ── Overlay settings sync ─────────────────────────────────────────

@app.post("/overlay/settings")
async def update_overlay_settings(body: dict):
    global overlay_settings
    overlay_settings = body
    payload = json.dumps({"type": "settings", **overlay_settings})
    for client in list(overlay_clients):
        try:
            await client.send_text(payload)
        except Exception:
            overlay_clients.remove(client)
    return {"status": "ok"}


@app.get("/overlay/settings")
def get_overlay_settings():
    return overlay_settings


@app.websocket("/ws/overlay")
async def ws_overlay(ws: WebSocket):
    await ws.accept()
    overlay_clients.append(ws)
    logger.info("Overlay client connected (%d total)", len(overlay_clients))
    if overlay_settings:
        await ws.send_text(json.dumps({"type": "settings", **overlay_settings}))
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        if ws in overlay_clients:
            overlay_clients.remove(ws)
        logger.info("Overlay client disconnected (%d total)", len(overlay_clients))
