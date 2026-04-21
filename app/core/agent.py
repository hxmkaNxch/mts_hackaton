from __future__ import annotations
import logging
from sqlalchemy.orm import Session
from app.services.llm_client import call_ollama, extract_code
from app.services.validator import LuaValidator
from app.core.prompts import LUA_SYSTEM_PROMPT, SYSTEM_PROMPT


from app.core.prompts import (
    SYSTEM_PROMPT,
    CLARIFICATION_PROMPT,
    GENERATE_PROMPT,
    GENERATE_WITH_CLARIFICATION_PROMPT,
    REFINE_PROMPT,
)
from app.models.chat import ChatSession, Message
from app.services.llm_client import call_ollama, extract_code
from app.services.validator import LuaValidator, clean_code

logger = logging.getLogger(__name__)

# й константы и валидатор
MAX_RETRIES = 3
validator = LuaValidator()


# получаем существующую сессию или создаэм новую
def get_or_create_session(db: Session, session_id: int | None) -> ChatSession:
    # проверяем, есть ли идентификатор сессии
    if session_id and session_id > 0:
        # ищем сессию в БД
        session = db.get(ChatSession, session_id)
        if session is None:
            raise ValueError(f"Session {session_id} not found")
        return session
    # создаем новую сессию, если ID не трансмиттин
    session = ChatSession()
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


# сохраняем сообщение в историю номопани
def save_message(
    db: Session,
    session_id: int,
    role: str,
    message_type: str = "text",
    text: str | None = None,
    code: str | None = None,
    validation_ok: bool | None = None,
    validation_output: str | None = None,
    refine_iterations: int = 0,
) -> Message:
    # создаем новое сообщение
    msg = Message(
        session_id=session_id,
        role=role,
        message_type=message_type,
        text=text,
        code=code,
        validation_ok=validation_ok,
        validation_output=validation_output,
        refine_iterations=refine_iterations,
    )
    db.add(msg)
    # сохраняем в БД
    db.commit()
    db.refresh(msg)
    return msg


# получаем всю историю чата для сессии
def get_session_history(db: Session, session_id: int) -> list[Message]:
    # выбираем сообщения в порядке сохранения
    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )


# формируем блок с похожими примерами из RAG
def _build_rag_block(rag_context: str) -> str:
    if not rag_context:
        return ""
    # возвращаем соформатированный блок
    return f"\nПохожие примеры:\n{rag_context}\n"


# агент для кларификации запроса
async def clarification_agent(task: str) -> str:
    # формируем промпт для кларификации
    prompt = CLARIFICATION_PROMPT.format(task=task)
    # вызываем LLM для ответа
    raw = await call_ollama(prompt)
    # очисткг двнес
    result = raw.strip()
    logger.debug(f"[Clarification] → {result[:60]}")
    return result


# агент для генерации луа-кода
async def generator_agent(
    task: str,
    clarification: str = "",
    rag_context: str = "",
    ctx_json: str = "",
) -> str:
    # формируем дополнительные блоки
    rag_block = _build_rag_block(rag_context)
    # добавляем контекст
    ctx_block = f"\nКонтекст wf:\n{ctx_json}\n" if ctx_json else ""

    if clarification:
        # генерируем с учотом кларификации
        # В промпте ожидаются: task, clarification, rag_context, context_json
        prompt = GENERATE_WITH_CLARIFICATION_PROMPT.format(
            task=task,
            clarification=clarification,
            rag_context=rag_block,
            context_json=ctx_block,
        )
    else:
        # генерируем без кларификации
        # В промпте ожидаются: task, rag_context, context_json
        prompt = GENERATE_PROMPT.format(
            task=task,
            rag_context=rag_block,
            context_json=ctx_block,
        )

    # вызываем LLM и истьогелим код
    raw = await call_ollama(prompt, system=SYSTEM_PROMPT)
    # очищаем и добываем код
    code = clean_code(extract_code(raw))
    logger.debug(f"[Generator] {len(code)} chars")
    return code


# агент для энманция ошибічного кода
async def refiner_agent(
    task: str,
    code: str,
    errors: list[str],
    rag_context: str = "",
) -> str:
    # формируем RAG-блок
    rag_block = _build_rag_block(rag_context)
    # тормируем текст ошибок
    errors_text = "\n".join(f"- {e}" for e in errors)
    
    # составляем промпт для иправления
    # В промпте ожидаются: task, code, errors, rag_context
    prompt = REFINE_PROMPT.format(
        task=task,
        code=code,
        errors=errors_text,
        rag_context=rag_block,
    )
    # вызываем LLM для исправления
    raw = await call_ollama(prompt, system=SYSTEM_PROMPT)
    # очищаем и добываем исправленный код
    refined = clean_code(extract_code(raw))
    logger.debug(f"[Refiner] {len(refined)} chars")
    return refined



# основная функция для генерации lua кода
async def generate_lua_code(db: Session, user_query: str, session_id: int):
    # используем помпт для lua
    validator = LuaValidator()
    from app.core.prompts import LUA_SYSTEM_PROMPT 

    # формируем запрос к Чату
    current_prompt = f"Задача: {user_query}"
    # при ошибках пытаемся исправить
    max_tries = 3
    final_code = ""
    is_valid = False
    errors = []

    # итерируем по прыбам на исправление
    for i in range(max_tries):
        # получаем ответ от LLM
        raw_response = await call_ollama(current_prompt, system=LUA_SYSTEM_PROMPT)
        # добываем код из ответа
        code = extract_code(raw_response)

        # проверяем валидность кода
        is_valid, errors = validator.validate(code)
        final_code = code
        
        # если код валиден, выходим из цикла
        if is_valid:
            break
        
        # иначе переходим на следующая итерация
        error_report = "\n".join(errors)
        current_prompt = f"твой код содержит ошибки:\n{error_report}\n\nИсправь этот код:\n{code}"

    # сохраняем ответ в историю
    save_message(
        db, session_id, role="assistant", message_type="code",
        code=final_code, validation_ok=is_valid, 
        validation_output="OK" if is_valid else "\n".join(errors),
        refine_iterations=i + 1
    )

    # возвращаем результат
    return {
        "text": "Код готов" if is_valid else "Ошибка валидации",
        "code": final_code,
        "validation_ok": is_valid,
        "refine_iterations": i + 1
    }