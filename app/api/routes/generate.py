from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.agent import generate_lua_code, get_session_history
from app.db.session import get_db
from app.schemas.generate import GenerateRequest, GenerateResponse, HistoryItem

router = APIRouter(tags=["generate"])

# генерирует lua код и сохраняет в историю
@router.post("/api/generate", response_model=GenerateResponse)
@router.post("/api/generate", response_model=GenerateResponse)
async def generate(
    request: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    try:
        # используем переданный session_id или создаём новый
        effective_session_id = request.session_id if request.session_id is not None else 1
        
        # вызываем агента для генерации кода
        result = await generate_lua_code(db, request.prompt, effective_session_id)
        
        result["session_id"] = effective_session_id
        
        return GenerateResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# получает историю всех сообщений для сессии
@router.get("/sessions/{session_id}/history", response_model=list[HistoryItem])
def history(session_id: int, db: Session = Depends(get_db)) -> list[HistoryItem]:
    # получаем сообщения из БД и преобразуем в HistoryItem
    messages = get_session_history(db, session_id)
    return [
        HistoryItem(
            role=msg.role,
            message_type=msg.message_type,
            text=msg.text,
            code=msg.code,
            validation_ok=msg.validation_ok,
            validation_output=msg.validation_output,
            refine_iterations=msg.refine_iterations or 0,
            created_at=msg.created_at,
        )
        for msg in messages
    ]


# удаляет сессию и всю её историю
@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)) -> dict:
    from app.models.chat import ChatSession

    # ищем сессию по ID
    session = db.get(ChatSession, session_id)
    if not session:
        # если сессия не найдена, возвращаем ошибку
        raise HTTPException(status_code=404, detail="Session not found")
    # удаляем сессию и сохраняем изменения
    db.delete(session)
    db.commit()
    return {"ok": True}