import os
import random
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Интелигентен помощник за уроци")

# templates и static — относительные к app/
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
static_dir = os.path.join(BASE_DIR, "static")
# если папки static нет — создайте или смонтируйте пустую, но проверим существование
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


# --- Утилиты: цитата, расписание, сессии ---
async def fetch_motivational_quote():
    quotes = [
        "Учението е път към успеха.",
        "Всеки ден е нов шанс да научиш нещо ново.",
        "Трудът днес носи резултати утре.",
        "Не спирай, докато не се гордееш с постигнатото.",
        "Малките стъпки водят до големи постижения."
    ]
    return random.choice(quotes)


async def generate_schedule_exact(subjects: list, hours_per_day: int):
    """
    Равномерно распределяет целевые часы hours_per_day по предметам так,
    чтобы сумма значений в schedule == hours_per_day.
    Проще: даёт каждому base_hours, а остаток распределяет по случайным предметам.
    Возвращает dict subject -> hours (целые часы).
    """
    n = len(subjects)
    if n == 0 or hours_per_day <= 0:
        return {s: 0 for s in subjects}

    base = hours_per_day // n
    remainder = hours_per_day % n
    schedule = {s: base for s in subjects}

    if remainder > 0:
        # случайно распределим остаток, чтобы не всегда у первых предметов
        chosen = random.sample(subjects, k=remainder)
        for s in chosen:
            schedule[s] += 1
    return schedule


async def generate_study_sessions(schedule: dict, tasks_per_subject: int):
    """
    Генерирует список задач (по tasks_per_subject) для каждого предмета.
    Здесь каждая задача — 30 минут (duration).
    """
    sessions = {}
    for subj in schedule.keys():
        sessions[subj] = [{"task": f"Учебна задача {i+1}", "duration": 30} for i in range(tasks_per_subject)]
    return sessions


# ---------------- Routes ----------------
@app.get("/", response_class=HTMLResponse)
async def index_get(request: Request):
    # дефолтные значения для начальной страницы
    default_subjects = "Математика, История, Английски, Физика, Български език"

    subjects_list = [s.strip() for s in default_subjects.split(",") if s.strip()]
    hours_per_day = 4
    tasks_per_subject = 2
    schedule = await generate_schedule_exact(subjects_list, hours_per_day)
    study_sessions = await generate_study_sessions(schedule, tasks_per_subject)
    quote = await fetch_motivational_quote()

    return templates.TemplateResponse("index.html", {
        "request": request,
        "title": "Интелигентен помощник за уроци",
        "quote": quote,
        "subjects": default_subjects,
        "tasks_per_subject": tasks_per_subject,
        "hours_per_day": hours_per_day,
        "schedule": schedule,
        "study_sessions": study_sessions
    })


@app.post("/", response_class=HTMLResponse)
async def index_post(
    request: Request,
    subjects: str = Form(...),
    tasks_per_subject: int = Form(...),
    goal: str = Form(...),
    hours_per_day: int = Form(...)
):
    subjects_list = [s.strip() for s in subjects.split(",") if s.strip()]
    schedule = await generate_schedule_exact(subjects_list, hours_per_day)
    study_sessions = await generate_study_sessions(schedule, tasks_per_subject)
    quote = await fetch_motivational_quote()

    return templates.TemplateResponse("index.html", {
        "request": request,
        "title": "Интелигентен помощник за уроци",
        "quote": quote,
        "subjects": subjects,
        "tasks_per_subject": tasks_per_subject,
        "goal": goal,
        "hours_per_day": hours_per_day,
        "schedule": schedule,
        "study_sessions": study_sessions
    })


@app.get("/about", response_class=HTMLResponse)
async def about_page(request: Request):
    return templates.TemplateResponse("about.html", {"request": request, "title": "За проекта"})


@app.get("/contact", response_class=HTMLResponse)
async def contact_page(request: Request):
    return templates.TemplateResponse("contact.html", {"request": request, "title": "Контакт"})

