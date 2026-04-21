import os

class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "LocalScript API")
    FRONTEND_URLS: list[str] = [
        url.strip()
        for url in os.getenv("FRONTEND_URLS", "http://localhost:5173").split(",")
        if url.strip()
    ]

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./localscript.db")

    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b-instruct-q4_K_M")
    OLLAMA_NUM_CTX: int = int(os.getenv("OLLAMA_NUM_CTX", "4096"))
    OLLAMA_NUM_PREDICT: int = int(os.getenv("OLLAMA_NUM_PREDICT", "256"))
    OLLAMA_BATCH: int = int(os.getenv("OLLAMA_BATCH", "1"))


settings = Settings()