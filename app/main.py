from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routes import categories, products

#жизнь проги от запуска до смерти
@asynccontextmanager
async def lifespan(app):
    print("Приложение запускается")
    init_db()
    yield
    print("Приложение останавливается")

#инициализация
app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5000", "http://localhost:5000"],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)


# импорты роутеров
app.include_router(categories.router)
app.include_router(products.router)


#статус
@app.get("/health")
def health():
    return {"status": "ok"}



