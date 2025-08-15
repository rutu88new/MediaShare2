import json, os, threading, uuid, time
class LinkManager:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        if not os.path.exists(self.path):
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({}, f)
    def _read(self):
        with self.lock:
            with open(self.path, "r", encoding="utf-8") as f:
                try:
                    return json.load(f)
                except Exception:
                    return {}
    def _write(self, data):
        with self.lock:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
    def create_post(self, post_obj):
        data = self._read()
        code = uuid.uuid4().hex[:10]
        data[code] = {"media": post_obj.get("media", []), "caption": post_obj.get("caption",""), "active": True, "created_at": int(time.time())}
        self._write(data)
        return code
    def get_post(self, code):
        data = self._read()
        return data.get(code)
    def deactivate_post(self, code):
        data = self._read()
        if code in data:
            data[code]["active"] = False
            self._write(data)
            return True
        return False
