import random
import asyncio

async def fetch_motivational_quote():
    quotes = [
        "Учението е път към успеха.",
        "Всеки ден е нов шанс да научиш нещо ново.",
        "Трудът днес носи резултати утре.",
        "Не спирай, докато не се гордееш с постигнатото.",
        "Малките стъпки водят до големи постижения."
    ]
    return random.choice(quotes)
