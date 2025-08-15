import json, os
class Localization:
    def __init__(self, texts_dir):
        self.texts_dir = texts_dir
        self.cache = {}
    def t(self, lang_code):
        if lang_code in self.cache:
            return self.cache[lang_code]
        path = os.path.join(self.texts_dir, f"{lang_code}.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
        self.cache[lang_code] = data
        return data
