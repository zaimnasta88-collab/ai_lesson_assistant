import json
from datetime import datetime
from pathlib import Path

def save_message(data: dict):
    """
    Записва съобщение в storage/storage.json
    data: {"name": ..., "email": ..., "message": ...}
    """
    # Уверяваме се, че папката storage съществува
    Path("storage").mkdir(exist_ok=True)


    try:
        with open("storage/storage.json", "r", encoding="utf-8") as f:
            messages = json.load(f)
    except FileNotFoundError:
        messages = []

    #  текущото време
    data["time"] = datetime.now().isoformat()
    messages.append(data)

    #  обратно във файла
    with open("storage/storage.json", "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=4)
