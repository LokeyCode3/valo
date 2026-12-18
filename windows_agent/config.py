import os


class AgentConfig:
    def __init__(self):
        self.mac_host = os.environ.get("LOCKON_MAC_HOST", "192.168.1.100")
        self.mac_port = int(os.environ.get("LOCKON_MAC_PORT", "8000"))
        self.target_fps = int(os.environ.get("LOCKON_FPS", "30"))
        self.jpeg_quality = int(os.environ.get("LOCKON_QUALITY", "75"))
        self.monitor_index = int(os.environ.get("LOCKON_MONITOR", "1"))
        self.resize_width = int(os.environ.get("LOCKON_WIDTH", "1280"))
        self.resize_height = int(os.environ.get("LOCKON_HEIGHT", "720"))
        self.capture_region = None
