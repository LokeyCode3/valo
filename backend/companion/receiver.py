import asyncio
import logging

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class FrameReceiver:
    def __init__(self, max_queue=5):
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=max_queue)
        self._connected = False
        self._frame_count = 0

    @property
    def connected(self):
        return self._connected

    @property
    def frame_count(self):
        return self._frame_count

    async def handle_frame(self, data: bytes):
        arr = np.frombuffer(data, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None:
            logger.warning("Failed to decode incoming frame")
            return None

        self._frame_count += 1

        if self._queue.full():
            try:
                self._queue.get_nowait()
            except asyncio.QueueEmpty:
                pass

        await self._queue.put(frame)
        return frame

    async def get_frame(self, timeout=1.0):
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=timeout)
        except asyncio.TimeoutError:
            return None

    def set_connected(self, connected: bool):
        self._connected = connected
        if not connected:
            while not self._queue.empty():
                try:
                    self._queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
