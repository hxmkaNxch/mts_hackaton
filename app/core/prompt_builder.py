def build_generation_prompt(user_prompt: str) -> str:
    return f"""
Ты — локальный помощник по генерации Lua-кода.

Задача пользователя:
{user_prompt}

Требования:
1. Верни только Lua-код.
2. Не добавляй markdown.
3. Код должен быть синтаксически корректным.
4. Если нужны проверки входных данных — добавь их.
5. Пиши компактно и понятно.
""".strip()


def build_refine_prompt(user_prompt: str, broken_code: str, error_text: str) -> str:
    return f"""
Исправь Lua-код так, чтобы он стал синтаксически корректным.

Исходная задача:
{user_prompt}

Текущий код:
{broken_code}

Ошибка валидации:
{error_text}

Верни только исправленный Lua-код без пояснений.
""".strip()
