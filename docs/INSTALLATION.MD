# Project LockOn — Installation & Startup

## Prerequisites

- **macOS** (companion/backend) or **Windows** (capture agent)
- Python 3.10+
- Node.js 18+
- npm 9+

---

## 1. Mac Companion (Backend)

```bash
cd backend

# Create and activate a virtual environment
python3 -m venv ../venv
source ../venv/bin/activate

# Install dependencies (includes YOLO, OpenCV, FastAPI)
pip install -r requirements.txt

# Start the server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API is now available at `http://localhost:8000`.
Docs at `http://localhost:8000/docs`.

### Endpoints

| Endpoint              | Method    | Purpose                              |
|-----------------------|-----------|--------------------------------------|
| `/`                   | GET       | Health/status check                  |
| `/analyze`            | POST      | Upload a video file for analysis     |
| `/sessions`           | GET       | List past analysis sessions          |
| `/pipeline/status`    | GET       | Live pipeline state                  |
| `/ws/frames`          | WebSocket | Windows agent sends frames here      |
| `/ws/dashboard`       | WebSocket | Dashboard receives live detections   |

---

## 2. Frontend (Dashboard)

```bash
cd frontend

# Install dependencies
npm install

# Development mode (browser)
npm run dev
```

Open `http://localhost:5173` in a browser.

### Electron Desktop App

```bash
# Dev mode with Electron window
npm run electron:dev

# Production build
npm run electron:build
```

---

## 3. Windows Agent

Run this on the **Windows PC** that is capturing gameplay.

```bash
cd windows_agent

pip install -r requirements.txt

# Set the Mac's IP address
set LOCKON_MAC_HOST=192.168.1.100

# Optional: adjust settings
set LOCKON_FPS=30
set LOCKON_QUALITY=75
set LOCKON_WIDTH=1280
set LOCKON_HEIGHT=720

python agent.py
```

### Environment Variables

| Variable           | Default         | Description                    |
|--------------------|-----------------|--------------------------------|
| `LOCKON_MAC_HOST`  | `192.168.1.100` | Mac companion's IP address     |
| `LOCKON_MAC_PORT`  | `8000`          | Mac companion's port           |
| `LOCKON_FPS`       | `30`            | Target capture frame rate      |
| `LOCKON_QUALITY`   | `75`            | JPEG encoding quality (1-100)  |
| `LOCKON_MONITOR`   | `1`             | Monitor index to capture       |
| `LOCKON_WIDTH`     | `1280`          | Resize width before sending    |
| `LOCKON_HEIGHT`    | `720`           | Resize height before sending   |

---

## 4. Aim Training Simulator

The aim trainer is built into the dashboard — no separate setup needed.

1. Start the frontend (`npm run dev`).
2. Click the **Aim Trainer** tab.
3. Click **Start** to begin; adjust settings in the right panel.

The simulator is fully standalone and does not require the backend.

---

## Architecture

```
Windows PC                          Mac
+---------------+     WebSocket    +--------------------+
| Screen        | -- /ws/frames -> | Frame Receiver     |
| Capture       |                  |   |                |
| Agent         |                  | YOLO Detector      |
+---------------+                  | Head Detector      |
                                   | Object Tracker     |
                                   | Aim Analyzer       |
                                   |   |                |
                                   | /ws/dashboard ->   |
                                   +--------------------+
                                          |
                                   +--------------------+
                                   | Electron/React     |
                                   | Dashboard          |
                                   | - Live Preview     |
                                   | - Detection Overlay|
                                   | - Performance      |
                                   | - Aim Trainer      |
                                   +--------------------+
```

---

## Troubleshooting

| Issue                          | Fix                                                      |
|--------------------------------|----------------------------------------------------------|
| YOLO model not found           | First run auto-downloads yolov8n.pt (~6 MB)              |
| Agent can't connect            | Check firewall, verify Mac IP, ensure port 8000 is open  |
| Low FPS                        | Reduce LOCKON_WIDTH/LOCKON_HEIGHT or LOCKON_QUALITY      |
| CORS errors                    | Ensure frontend origin is listed in main.py              |
| Electron won't start           | Run npm install first; ensure Vite dev server is up      |
