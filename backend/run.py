import sys
import os
import time
import threading
import webbrowser
from pathlib import Path


def _setup_working_dir():
    if getattr(sys, "frozen", False):
        os.chdir(Path(sys.executable).parent)


def _wait_and_open_browser(host: str, port: int, timeout: float = 15.0):
    import urllib.request
    url = f"http://{host}:{port}"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url + "/health", timeout=1)
            break
        except Exception:
            time.sleep(0.3)
    webbrowser.open(url)


def main():
    _setup_working_dir()

    from app.config import settings

    host = settings.host if settings.host != "0.0.0.0" else "127.0.0.1"
    port = settings.port

    threading.Thread(
        target=_wait_and_open_browser,
        args=(host, port),
        daemon=True,
    ).start()

    from app.main import app
    import uvicorn
    uvicorn.run(
        app,
        host=settings.host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
