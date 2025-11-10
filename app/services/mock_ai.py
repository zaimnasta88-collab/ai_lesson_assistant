import random
import asyncio

async def generate_schedule_async(subjects: list):
    return {subj: random.randint(1, 3) for subj in subjects}

async def generate_study_sessions(subjects: list, schedule: dict):
    sessions = {}
    for subj in subjects:
        hrs = schedule.get(subj, 2)
        sessions[subj] = [{"task": f"Учебна задача {i+1}", "duration": 30} for i in range(hrs*2)]
    return sessions
