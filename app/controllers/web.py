#  нужните библиотеки от FastAPI
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

# модела за формата
from app.models.forms import ContactForm

# Импортираме mock AI функции (ще създадем след това)
from app.services.mock_ai import generate_schedule_async
from app.services.external_api import fetch_motivational_quote


import asyncio

# Импортираме функция за запис в JSON
from app.utils.storage_utils import save_message


router = APIRouter()

# Указваме къде са шаблоните
templates = Jinja2Templates(directory="templates")


# --- Главна страница "/" ---
@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    # Създаваме асинхронни задачи за mock AI и цитат
    quote_task = asyncio.create_task(fetch_motivational_quote())
    schedule = await generate_schedule_async(["Математика", "История", "Английски"])
    quote = await quote_task

    # Връщаме шаблона index.html с данните
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "Начало", "schedule": schedule, "quote": quote}
    )


# --- Страница /about ---
@router.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse("about.html", {"request": request, "title": "За проекта"})


# --- Страница /contact (GET) ---
@router.get("/contact", response_class=HTMLResponse)
async def contact_get(request: Request):
    return templates.TemplateResponse("contact.html", {"request": request, "title": "Контакт", "errors": None})


# --- Страница /contact (POST) ---
@router.post("/contact")
async def contact_post(
        request: Request,
        name: str = Form(...),
        email: str = Form(...),
        message: str = Form(...)
):

    form = ContactForm(name=name, email=email, message=message)


    errors = form.validate()

    if errors:
        return templates.TemplateResponse("contact.html", {"request": request, "title": "Контакт", "errors": errors})


    save_message({"name": name, "email": email, "message": message})


    return RedirectResponse(url="/?sent=1", status_code=303)
