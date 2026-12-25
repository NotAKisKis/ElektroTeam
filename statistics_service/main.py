from contextlib import asynccontextmanager

from fastapi import FastAPI

from event_contract import StatisticsReport
from statistics_service.database import get_report, init_db


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/statistics", response_model=StatisticsReport)
def statistics():
    return get_report()
