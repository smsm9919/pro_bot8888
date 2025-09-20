
import os, time, threading, requests
def _target():
    interval = int(os.getenv("KEEPALIVE_INTERVAL_SEC", "120"))
    token = os.getenv("KEEPALIVE_TOKEN", "")
    base = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("PUBLIC_BASE_URL", "").strip("/")
    while not base:
        time.sleep(interval)
        base = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("PUBLIC_BASE_URL", "").strip("/")
    url = f"{base}/healthz"
    if token:
        url = f"{url}?token={token}"
    while True:
        try: requests.get(url, timeout=10)
        except Exception as e: print(f"[keepalive] ping failed: {e}")
        time.sleep(interval)
def start(): threading.Thread(target=_target, daemon=True).start()
