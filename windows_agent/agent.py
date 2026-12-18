"""
Windows screen-capture agent for Project LockOn.
Captures frames from a monitor and streams them to the Mac companion over WebSocket.

Usage:
    set LOCKON_MAC_HOST=<mac-ip>
    python agent.py
"""

import asyncio
import logging
import sys
import time

import cv2
import numpy as np

try:
    import mss
except ImportError:
    mss = None

try:
    import websockets
except ImportError:
    websockets = None

from config import AgentConfig

logger = logging.getLogger(__name__)


class ScreenCaptureAgent:
    def __init__(self, config: AgentConfig):
        self.config = config
        self._running = False
        self._ws = None
        self._frame_count = 0
        self._reconnect_delay = 1.0

    async def _connect(self):
        url = f"ws://{self.config.mac_host}:{self.config.mac_port}/ws/frames"
        try:
            self._ws = await websockets.connect(url, max_size=10 * 1024 * 1024)
            self._reconnect_delay = 1.0
            logger.info("Connected to %s", url)
            return True
        except Exception as e:
            logger.error("Connection failed: %s", e)
            return False

    async def _reconnect(self):
        while self._running:
            logger.info("Reconnecting in %.1fs…", self._reconnect_delay)
            await asyncio.sleep(self._reconnect_delay)
            if await self._connect():
                return True
            self._reconnect_delay = min(self._reconnect_delay * 2, 30.0)
        return False

    def _capture(self, sct):
        monitor = sct.monitors[self.config.monitor_index]
        if self.config.capture_region:
            monitor = self.config.capture_region
        raw = sct.grab(monitor)
        frame = np.array(raw)[:, :, :3]
        if self.config.resize_width and self.config.resize_height:
            frame = cv2.resize(frame, (self.config.resize_width, self.config.resize_height))
        return frame

    def _encode(self, frame):
        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.config.jpeg_quality])
        return buf.tobytes()

    async def run(self):
        if mss is None:
            logger.error("mss is required: pip install mss")
            return
        if websockets is None:
            logger.error("websockets is required: pip install websockets")
            return

        self._running = True
        if not await self._connect():
            if not await self._reconnect():
                return

        interval = 1.0 / self.config.target_fps

        with mss.mss() as sct:
            logger.info(
                "Capturing monitor %d at %d FPS (quality %d)",
                self.config.monitor_index, self.config.target_fps, self.config.jpeg_quality,
            )
            while self._running:
                t0 = time.perf_counter()
                try:
                    frame = self._capture(sct)
                    data = self._encode(frame)
                    await self._ws.send(data)
                    self._frame_count += 1
                    if self._frame_count % 300 == 0:
                        logger.info("Sent %d frames", self._frame_count)
                except websockets.ConnectionClosed:
                    logger.warning("Connection lost, reconnecting…")
                    if not await self._reconnect():
                        break
                    continue
                except Exception as e:
                    logger.error("Capture error: %s", e)

                sleep = max(0, interval - (time.perf_counter() - t0))
                if sleep > 0:
                    await asyncio.sleep(sleep)

    def stop(self):
        self._running = False


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    for lib, name in [(mss, "mss"), (websockets, "websockets")]:
        if lib is None:
            print(f"Missing dependency: pip install {name}")
            sys.exit(1)

    config = AgentConfig()
    agent = ScreenCaptureAgent(config)
    try:
        await agent.run()
    except KeyboardInterrupt:
        agent.stop()
        logger.info("Agent stopped")


if __name__ == "__main__":
    asyncio.run(main())
