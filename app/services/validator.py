import subprocess
import os
import tempfile

# очищаем код от markdown маркеров ```lua
def clean_code(code: str) -> str:
    return code.replace("```lua", "").replace("```", "").strip()

# валидатор кода на lua с использованием luac
class LuaValidator:
    # проверяем синтаксис lua кода
    def validate(self, code: str):
        # очищаем markdown маркеры
        code = clean_code(code)
        # сохраняем код в временный lua-файл
        with tempfile.NamedTemporaryFile(suffix=".lua", delete=False, mode='w', encoding='utf-8') as tmp:
            tmp.write(code)
            path = tmp.name
        
        try:
            # вызываем luac для проверки синтаксиса
            res = subprocess.run(["luac", "-p", path], capture_output=True, text=True, timeout=5)
            # если luac возвратил успех, код валиден
            if res.returncode == 0:
                return True, []
            return False, [res.stderr or "Синтаксическая ошибка"]
        except Exception as e:
            return False, [str(e)]
        finally:
            # удаляем временный файл
            if os.path.exists(path):
                os.unlink(path)