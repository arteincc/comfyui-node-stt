import os
import shutil
import requests
import whisper
from typing import Any, Dict


# --- wybór najlepszego FS na pliki tymczasowe ---
def pick_best_fs():
    candidates = ["/tmp", "/workspace", "/content", "/runpod-volume", "/"]
    best_path = "/tmp"
    best_free = -1
    for path in candidates:
        if os.path.exists(path):
            try:
                total, used, free = shutil.disk_usage(path)
                if free > best_free:
                    best_free = free
                    best_path = path
            except Exception:
                pass
    return best_path


WORKDIR = os.path.join(pick_best_fs(), "comfyui-node-stt")
os.makedirs(WORKDIR, exist_ok=True)


# --- ładujemy model z katalogu ComfyUI ---
# przykład: models/checkpoints/ggml-tiny.bin
MODEL_PATH = os.path.join("models", "checkpoints", "ggml-tiny.bin")

if os.path.exists(MODEL_PATH):
    model = whisper.load_model(MODEL_PATH)
else:
    model = None  # jeśli model nie istnieje, node nadal działa jako "ping"


class STTNode:
    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "url": ("STRING", {"default": "https://stt.arte-in.cc/health"}),
                "method": ("STRING", {"default": "GET"}),
                "file_url": ("STRING", {"default": ""}),
            }
        }

    RETURN_TYPES = ("STRING",)
    FUNCTION = "process"
    CATEGORY = "STT"

    def process(self, url: str, method: str = "GET", file_url: str = "") -> tuple:
        try:
            # tryb 1: ping do endpointa
            if method.upper() in ["GET", "POST"]:
                return self._ping(url, method, file_url)

            # tryb 2: lokalna transkrypcja
            if method.upper() == "TRANSCRIBE" and file_url and model:
                tmp_path = os.path.join(WORKDIR, "input.wav")
                with requests.get(file_url, stream=True, timeout=15) as resp:
                    resp.raise_for_status()
                    with open(tmp_path, "wb") as f:
                        for chunk in resp.iter_content(1024 * 16):
                            f.write(chunk)

                result = model.transcribe(tmp_path)
                return (result.get("text", "(no text)"),)

            return ("⚠️ Unsupported method or no model",)

        except Exception as e:
            return (f"⚠️ Exception: {e}",)

    # --- wewnętrzne pingowanie ---
    def _ping(self, url: str, method: str, file_url: str = "") -> tuple:
        method = method.upper()
        if method == "GET":
            r = requests.get(url, timeout=8)
        elif method == "POST":
            if file_url:
                tmp_path = os.path.join(WORKDIR, "ping.wav")
                with requests.get(file_url, stream=True, timeout=10) as resp:
                    resp.raise_for_status()
                    with open(tmp_path, "wb") as f:
                        for chunk in resp.iter_content(1024 * 16):
                            f.write(chunk)
                with open(tmp_path, "rb") as f:
                    r = requests.post(url, files={"file": f}, timeout=20)
            else:
                r = requests.post(url, json={"ping": True}, timeout=8)
        else:
            return (f"⚠️ Unsupported method: {method}",)

        if r.ok:
            text = r.text
            if len(text) > 400:
                text = text[:400] + "...(truncated)"
            return (f"✅ {r.status_code} {r.reason}: {text}",)
        else:
            return (f"❌ {r.status_code} {r.reason}: {r.text[:200]}",)


NODE_CLASS_MAPPINGS = {
    "STTNode": STTNode
}

