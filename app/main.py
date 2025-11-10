import os
import random
import json
import logging
import re
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx
import traceback

app = FastAPI(title="Интелигентен помощник за уроци")


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "views"))

static_dir = os.path.join(BASE_DIR, "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

STORAGE_DIR = os.path.join(BASE_DIR, "storage")
os.makedirs(STORAGE_DIR, exist_ok=True)
MESSAGES_FILE = os.path.join(STORAGE_DIR, "messages.json")
PLANS_FILE = os.path.join(STORAGE_DIR, "plans.json")

# --- Логиране ---
log_dir = os.path.join(BASE_DIR, "logs")
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(log_dir, "app.log"),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# --- Мотивационни цитаты ---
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

# --- функции ---
def minutes_to_hours_minutes(minutes: int) -> str:
    minutes = int(round(minutes / 10.0) * 10)
    h = minutes // 60
    m = minutes % 60
    return f"{h} ч. {m} мин."

def save_json(file_path, data):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load_json(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_contact_message(name: str, email: str, message: str):
    messages = load_json(MESSAGES_FILE)
    messages.append({
        "name": name,
        "email": email,
        "message": message,
        "time": datetime.now().isoformat()
    })
    save_json(MESSAGES_FILE, messages)

def save_plan(plan_data):
    plans = load_json(PLANS_FILE)
    plans.append(plan_data)
    save_json(PLANS_FILE, plans)

# --- Генерация  на расписанието ---
async def generate_schedule(subjects, tasks_per_subject, hours_per_day, priorities):
    total_minutes = int(hours_per_day * 60)
    n = len(subjects)
    if len(priorities) < n:
        priorities += [1] * (n - len(priorities))
    weights = [max(1, p) for p in priorities]
    weight_sum = sum(weights)

    schedule = {}
    distributed_total = 0
    for i, subj in enumerate(subjects):
        if i == n - 1:
            mins = total_minutes - distributed_total
        else:
            mins = int(total_minutes * (weights[i] / weight_sum))
            distributed_total += mins
        schedule[subj] = mins

    study_sessions = {}
    for subj, total_subj_minutes in schedule.items():
        per_task = total_subj_minutes // tasks_per_subject
        extra = total_subj_minutes % tasks_per_subject
        sessions = []
        for t in range(tasks_per_subject):
            duration = per_task + (1 if extra > 0 else 0)
            if extra > 0:
                extra -= 1
            rest_time = max(5, duration // 5)
            sessions.append({
                "task": f"Учебна задача {t + 1}",
                "work": int(round(duration / 10.0) * 10),
                "rest": int(round(rest_time / 10.0) * 10)
            })
        study_sessions[subj] = sessions
    return schedule, study_sessions

def convert_schedule_for_display(schedule, study_sessions):
    schedule_display = {subj: minutes_to_hours_minutes(mins) for subj, mins in schedule.items()}
    study_sessions_display = {}
    for subj, sessions in study_sessions.items():
        study_sessions_display[subj] = []
        for s in sessions:
            study_sessions_display[subj].append({
                "task": s["task"],
                "duration": f"{s['work']} мин. учене + {s['rest']} мин. почивка"
            })
    return schedule_display, study_sessions_display

# --- Рекомендации ---
async def generate_recommendations(subjects, tasks_per_subject, hours_per_day, priorities):
    recs = []
    for i, subj in enumerate(subjects):
        if priorities[i] >= 3:
            recs.append(f"Препоръка: Посветете повече време на {subj}, защото е висок приоритет.")
        elif priorities[i] == 2:
            recs.append(f"Препоръка: Уделявайте нормално време за {subj}.")
        else:
            recs.append(f"Препоръка: {subj} може да се учи с умерено темпо.")
    if len(subjects) > 5:
        recs.append("Препоръка: Разделете големите предмети на по-малки блокове за по-лесно усвояване.")
    if hours_per_day < 2:
        recs.append("Препоръка: Опитайте да увеличите времето за учене, за да покриете всички задачи.")
    return recs

async def fetch_external_advice():
    url = "https://api.quotable.io/random"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            return f"📌 Допълнителна препоръка: {data.get('content', '')}"
    except Exception as e:
        logging.warning(f"External API error: {e}")
        fallback = random.choice([
            "📌 Допълнителна препоръка: Направете кратка пауза между задачите.",
            "📌 Допълнителна препоръка: Започнете с най-трудните задачи първо.",
            "📌 Допълнителна препоръка: Разделяйте големи задачи на по-малки стъпки."
        ])
        return fallback

# --- Error handler ---
@app.exception_handler(Exception)
async def all_exception_handler(request, exc):
    logging.error(f"Unhandled error: {exc}\n{traceback.format_exc()}")
    return HTMLResponse(f"<pre>{traceback.format_exc()}</pre>", status_code=500)

# --- Главна страница ---
@app.get("/", response_class=HTMLResponse)
async def index_get(request: Request):
    quote = await fetch_motivational_quote()
    form_values = {"subjects": "", "tasks_per_subject": "", "hours": "", "minutes": "", "priorities_input": ""}
    return templates.TemplateResponse("index.html", {
        "request": request,
        "title": "Интелигентен помощник за уроци",
        "quote": quote,
        "schedule": {},
        "study_sessions": {},
        "errors": {},
        "form_values": form_values,
        "recommendations": [],
        "external_advice": "",
        "info_message": "",
        "completed_subjects": [],
        "current_plan_time": ""
    })

# --- POST главна ---
@app.post("/", response_class=HTMLResponse)
async def index_post(
        request: Request,
        subjects: str = Form(""),
        tasks_per_subject: str = Form(""),
        hours: str = Form(""),
        minutes: str = Form(""),
        priorities_input: str = Form("")
):
    errors = {}
    form_values = {
        "subjects": subjects,
        "tasks_per_subject": tasks_per_subject,
        "hours": hours,
        "minutes": minutes,
        "priorities_input": priorities_input
    }

    if not subjects.strip():
        errors["subjects"] = "⚠️ Моля, въведете предмети."
    try:
        tasks_int = int(tasks_per_subject)
        if tasks_int <= 0:
            errors["tasks"] = "⚠️ Невалиден брой задачи."
    except:
        errors["tasks"] = "⚠️ Моля, въведете брой задачи."

    try:
        hours_int = int(hours)
        if hours_int < 0:
            errors["hours"] = "⚠️ Невалиден брой часове."
    except:
        errors["hours"] = "⚠️ Моля, въведете часове."

    try:
        minutes_int = int(minutes)
        if minutes_int < 0 or minutes_int > 59:
            errors["minutes"] = "⚠️ Невалиден брой минути."
    except:
        errors["minutes"] = "⚠️ Моля, въведете минути."

    if errors:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "title": "Интелигентен помощник за уроци",
            "quote": await fetch_motivational_quote(),
            "schedule": {},
            "study_sessions": {},
            "errors": errors,
            "form_values": form_values,
            "recommendations": [],
            "external_advice": "",
            "info_message": ""
        })

    subjects_list = [s.strip() for s in subjects.split(",") if s.strip()]
    priorities = []
    if priorities_input:
        for p in priorities_input.split(","):
            try:
                priorities.append(int(p.strip()))
            except:
                priorities.append(1)
    if not priorities:
        priorities = [1] * len(subjects_list)
    total_hours = hours_int + minutes_int / 60
    schedule, study_sessions = await generate_schedule(subjects_list, tasks_int, total_hours, priorities)
    schedule_display, study_sessions_display = convert_schedule_for_display(schedule, study_sessions)
    quote = await fetch_motivational_quote()
    recommendations = await generate_recommendations(subjects_list, tasks_int, total_hours, priorities)
    external_advice = await fetch_external_advice()

    plan_data = {
        "time": datetime.now().isoformat(),
        "subjects": subjects_list,
        "priorities": priorities,
        "hours": total_hours,
        "tasks_per_subject": tasks_int,
        "schedule": schedule_display,
        "study_sessions": study_sessions_display,
        "completed_subjects": []
    }
    save_plan(plan_data)

    return templates.TemplateResponse("index.html", {
        "request": request,
        "title": "Интелигентен помощник за уроци",
        "quote": quote,
        "schedule": schedule_display,
        "study_sessions": study_sessions_display,
        "errors": {},
        "form_values": form_values,
        "recommendations": recommendations,
        "external_advice": external_advice,
        "info_message": "",
        "completed_subjects": [],
        "current_plan_time": plan_data["time"]
    })

# --- Запазване  ---
@app.post("/save_completed", response_class=HTMLResponse)
async def save_completed(request: Request, plan_time: str = Form(...), completed_subjects: list[str] = Form([])):
    plans = load_json(PLANS_FILE)
    updated_plan = None
    for plan in plans:
        if plan["time"] == plan_time:
            plan["completed_subjects"] = completed_subjects
            updated_plan = plan
            break

    if updated_plan:
        save_json(PLANS_FILE, plans)
        info_message = f"✅ Запазихме {len(completed_subjects)} завършени предмета!"
    else:
        info_message = "⚠️ Планът не беше намерен."

    schedule_display = updated_plan.get("schedule", {}) if updated_plan else {}
    study_sessions_display = updated_plan.get("study_sessions", {}) if updated_plan else {}

    return templates.TemplateResponse("index.html", {
        "request": request,
        "title": "Интелигентен помощник за уроци",
        "quote": await fetch_motivational_quote(),
        "schedule": schedule_display,
        "study_sessions": study_sessions_display,
        "errors": {},
        "form_values": {},
        "recommendations": [],
        "external_advice": "",
        "info_message": info_message,
        "completed_subjects": completed_subjects,
        "current_plan_time": plan_time
    })

# --- История ---
@app.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    plans = load_json(PLANS_FILE)
    plans = sorted(plans, key=lambda x: x['time'], reverse=True)
    return templates.TemplateResponse("history.html", {
        "request": request,
        "title": "История на учебни планове",
        "plans": plans
    })

# --- Анализ ---
@app.get("/analytics", response_class=HTMLResponse)
async def analytics_page(request: Request):
    plans = load_json(PLANS_FILE)
    subjects_data = {}
    if plans:
        for p in plans:
            completed = p.get("completed_subjects", [])
            if not completed:
                continue
            for subj in completed:
                time_str = p["schedule"].get(subj, "0 ч. 0 мин.")
                match = re.findall(r"\d+", time_str)
                hours = int(match[0]) if len(match) > 0 else 0
                minutes = int(match[1]) if len(match) > 1 else 0
                total_minutes = hours * 60 + minutes
                subjects_data[subj] = subjects_data.get(subj, 0) + total_minutes
        total_plans = len(plans)
        avg_hours = sum(p["hours"] for p in plans) / total_plans
        stats = {"total_plans": total_plans, "average_hours": round(avg_hours, 2)}
    else:
        stats = {"total_plans": 0, "average_hours": 0}

    return templates.TemplateResponse("analytics.html", {
        "request": request,
        "title": "Аналитика на учебните планове",
        "stats": stats,
        "subjects_data": subjects_data
    })

# --- About & Contact ---

async def fetch_weather(city: str):
    """Връща кратка прогноза за избран град"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            url = f"https://wttr.in/{city}?format=3"
            response = await client.get(url)
            if response.status_code == 200:
                return response.text.strip()
            return "Прогнозата не е налична в момента."
    except Exception as e:
        logging.warning(f"Weather API error: {e}")
        return "Грешка при извличане на прогнозата."


# --- GET: показва страницата ---
@app.get("/about", response_class=HTMLResponse)
async def about_page(request: Request):
    return templates.TemplateResponse("about.html", {
        "request": request,
        "title": "За проекта",
        "weather_info": None,
        "city": ""
    })


# --- POST: обработва подадения град ---
@app.post("/about", response_class=HTMLResponse)
async def about_weather(request: Request, city: str = Form(...)):
    weather_info = await fetch_weather(city)
    return templates.TemplateResponse("about.html", {
        "request": request,
        "title": "За проекта",
        "weather_info": weather_info,
        "city": city
    })
@app.get("/contact", response_class=HTMLResponse)
async def contact_page(request: Request):
    return templates.TemplateResponse("contact.html", {"request": request, "title": "Контакт", "errors": {}, "form_values": {}, "info_message": None})

@app.post("/contact", response_class=HTMLResponse)
async def contact_post(request: Request, name: str = Form(...), email: str = Form(...), message: str = Form(...)):
    errors = {}
    if not name.strip(): errors["name"] = "⚠️ Моля, въведете име."
    if not email.strip(): errors["email"] = "⚠️ Моля, въведете имейл."
    if not message.strip(): errors["message"] = "⚠️ Моля, въведете съобщение."
    if errors:
        return templates.TemplateResponse("contact.html", {
            "request": request,
            "title": "Контакт",
            "errors": errors,
            "form_values": {"name": name, "email": email, "message": message},
            "info_message": None
        })
    save_contact_message(name, email, message)
    return templates.TemplateResponse("contact.html", {
        "request": request,
        "title": "Контакт",
        "errors": {},
        "form_values": {},
        "info_message": "✅ Вашето съобщение беше изпратено успешно!"
    })
