# app/main.py

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import app.models  # noqa: F401
from app.api.routes.generate import router as generate_router
from app.config.config import settings
from app.db.session import init_db

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

# настраиваем CORS для работы с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_URLS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# подключаем роутеры для API
app.include_router(generate_router)

# базовая директория проекта
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

# если есть папка frontend/, отдаём статику
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


# инициализируем БД при запуске приложения
@app.on_event("startup")
def on_startup() -> None:
    init_db()


# возвращаем главную страницу фронтенда или статус
@app.get("/")
def root():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"status": "ok", "message": "Frontend not found"}


# проверка здоровья приложения
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}