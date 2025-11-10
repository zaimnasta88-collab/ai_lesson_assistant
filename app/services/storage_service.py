import json
from datetime import datetime
import os

STORAGE_FILE = "storage/storage.json"

def save_message(data: dict):
    os.makedirs("storage", exist_ok=True)
    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            messages = json.load(f)
    except FileNotFoundError:
        messages = []

    data["time"] = datetime.now().isoformat()
    messages.append(data)

    with open(STORAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=4)
