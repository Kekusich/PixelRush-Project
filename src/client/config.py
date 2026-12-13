import os

_port = os.getenv("PORT", "8000")

API_BASE_URL = os.getenv("API_BASE_URL", f"http://127.0.0.1:{_port}")
WS_BASE_URL = os.getenv("WS_BASE_URL", f"ws://127.0.0.1:{_port}")
