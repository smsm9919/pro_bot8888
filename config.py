
import os, threading
_lock = threading.Lock()
_runtime = {"API_KEY": None, "API_SECRET": None}
def set_keys(api_key: str, api_secret: str):
    with _lock:
        _runtime["API_KEY"] = api_key.strip() if api_key else None
        _runtime["API_SECRET"] = api_secret.strip() if api_secret else None
def get_keys():
    with _lock:
        k = _runtime.copy()
    if not k["API_KEY"]:
        k["API_KEY"] = os.getenv("API_KEY", "")
    if not k["API_SECRET"]:
        k["API_SECRET"] = os.getenv("API_SECRET", "")
    return k["API_KEY"], k["API_SECRET"]
