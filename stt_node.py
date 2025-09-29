import requests
from typing import Any, Dict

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
    FUNCTION = "ping"
    CATEGORY = "STT"

    def ping(self, url: str, method: str = "GET", file_url: str = "") -> tuple:
        try:
            method = method.upper()
            if method == "GET":
                r = requests.get(url, timeout=8)
            elif method == "POST":
                if file_url:
                    tmp_path = "/tmp/comfy_stt.wav"
                    with requests.get(file_url, stream=True, timeout=10) as resp:
                        resp.raise_for_status()
                        with open(tmp_path, "wb") as f:
                            for chunk in resp.iter_content(1024*16):
                                f.write(chunk)
                    files = {"file": open(tmp_path, "rb")}
                    r = requests.post(url, files=files, timeout=20)
                    files["file"].close()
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
        except Exception as e:
            return (f"⚠️ Exception: {e}",)

NODE_CLASS_MAPPINGS = {
    "STTNode": STTNode
}
