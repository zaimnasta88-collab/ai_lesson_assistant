import random
import os
import json
from datetime import datetime

# Мотивационные цитаты
quotes_list = [
    "Учението е път към успеха.",
    "Всеки ден е нов шанс да научиш нещо ново.",
    "Трудът днес носи резултати утре.",
    "Не спирай, докато не се гордееш с постигнатото.",
    "Малките стъпки водят до големи постижения.",
    "Всяка задача е шанс да станеш по-добър.",
    "Фокусирай се и ще успееш.",
    "Малко усилие всеки ден води до голям резултат."
]

async def fetch_motivational_quote():
    return random.choice(quotes_list)


# Конвертация минут в часы и минуты
def minutes_to_hours_minutes(minutes: int) -> str:
    h = minutes // 60
    m = minutes % 60
    return f"{h} ч. {m} мин."


# Преобразование расписания и сессий для отображения
def convert_schedule_for_display(schedule: dict, study_sessions: dict):
    schedule_display = {subj: minutes_to_hours_minutes(mins) for subj, mins in schedule.items()}
    study_sessions_display = {}
    for subj, sessions in study_sessions.items():
        study_sessions_display[subj] = []
        for s in sessions:
            blocks_text = f"{s['duration']} мин. учёба + 0 мин. отдых"
            study_sessions_display[subj].append({
                "task": s["task"],
                "duration": blocks_text,
                "quote": ""
            })
    return schedule_display, study_sessions_display


# Сохранение сообщений контакта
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
