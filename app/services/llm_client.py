from __future__ import annotations

import re

import httpx
from fastapi import HTTPException

from app.config.config import settings


# используем markdown-блоки ис модели, если такие добавы
def extract_code(raw: str) -> str:
    """убирает markdown-блоки если модель их добавила."""
    # очищаем файл от пробелов
    raw = raw.strip()
    # ищем код в markdown-блоках ```lua...```
    m = re.search(r"```(?:lua)?\s*(.*?)```", raw, re.DOTALL | re.IGNORECASE)
    if m:
        # если найден markdown-блок, вернем содержимое
        return m.group(1).strip()
    # альтернативный формат lua{...}lua
    m2 = re.match(r"^lua\{(.+)\}lua$", raw, re.DOTALL)
    if m2:
        # возвращаем код из альтернативного формата
        return m2.group(1).strip()
    # если ничего не найдено, вернем оригинал
    return raw.strip()


# вызываем Ollama API для генерации текста
async def call_ollama(prompt: str, system: str | None = None) -> str:
    # получаем базовый URL для Ollama
    base = settings.OLLAMA_BASE_URL
    # настраиваем топики и сПараметры модели
    opts = {
        "num_ctx": settings.OLLAMA_NUM_CTX,
        "num_predict": settings.OLLAMA_NUM_PREDICT,
        "temperature": 0.1,
        "repeat_penalty": 1.1,
        "top_p": 0.9,
    }

    # логика выбора endpoint в зависимости от системного помпта
    if system:
        # используем chat endpoint где можно передать системных помпт
        url = f"{base}/api/chat"
        # формируем payload для chat API
        payload = {
            "model": settings.OLLAMA_MODEL,
            "stream": False,
            "options": opts,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        # ключ для экстракции ответа из chat API
        resp_key = None  # экстракцион из data["message"]["content"]
    else:
        # используем generate endpoint для сразу генерации
        url = f"{base}/api/generate"
        # формируем payload для generate API
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": opts,
        }
        # ключ для экстракции ответа из generate API
        resp_key = "response"

    # выполняем HTTP запрос к Ollama
    try:
        # выполняем async POST запрос
        async with httpx.AsyncClient(timeout=180.0) as client:
            # сендим плюс и получаем ответ
            response = await client.post(url, json=payload)
            # обыскняем ошибки
            response.raise_for_status()
            # ачисляем JSON ответ
            data = response.json()
    except httpx.HTTPError as exc:
        # если ошибка в Ollama, возвращаем 502
        raise HTTPException(status_code=502, detail=f"Ollama error: {exc}") from exc

    # экстракцию ответа в зависимости от API концебпта
    if resp_key:
        # для generate API
        raw = data.get(resp_key, "")
    else:
        # для chat API
        raw = data.get("message", {}).get("content", "")

    # проверяен что ответ не пустой
    if not raw.strip():
        # возвращаем ошибку, если ответ пуст
        raise HTTPException(status_code=502, detail="Ollama returned empty response")

    # возвращаем очищенный ответ
    return raw.strip()