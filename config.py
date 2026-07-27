import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"


def _clean_secret(value):
    value = (value or "").strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1].strip()
    return value


def load_settings(override=False):
    # En local cargamos .env. En Render priorizamos las variables del panel.
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=override)

    secret_key = _clean_secret(os.getenv("SECRET_KEY", "")) or "dev-only-change-me"
    database_path = _clean_secret(os.getenv("DATABASE_PATH", ""))
    if not database_path:
        database_path = str(BASE_DIR / "data" / "cinematch.db")

    return {
        "DEBUG": os.getenv("FLASK_DEBUG", "False").lower() == "true",
        "SECRET_KEY": secret_key,
        "DATABASE_PATH": database_path,
        "TMDB_API_KEY": _clean_secret(os.getenv("TMDB_API_KEY", "")),
        "AI_PROVIDER": _clean_secret(os.getenv("AI_PROVIDER", "auto")) or "auto",
        "GEMINI_API_KEY": _clean_secret(os.getenv("GEMINI_API_KEY", "")),
        "GEMINI_MODEL": _clean_secret(os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest"))
        or "gemini-flash-lite-latest",
        "GEMINI_FALLBACK_MODELS": [
            "gemini-flash-lite-latest",
            "gemini-3.1-flash-lite",
            "gemini-3.5-flash-lite",
            "gemini-2.0-flash",
        ],
        "GROQ_API_KEY": _clean_secret(os.getenv("GROQ_API_KEY", "")),
        "GROQ_MODEL": _clean_secret(os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"))
        or "llama-3.1-8b-instant",
        "TMDB_BASE_URL": "https://api.themoviedb.org/3",
        "TMDB_IMAGE_BASE_URL": "https://image.tmdb.org/t/p/w342",
    }


class Config:
    DEBUG = False
    SECRET_KEY = "dev"
    DATABASE_PATH = str(BASE_DIR / "data" / "cinematch.db")
    TMDB_API_KEY = ""
    AI_PROVIDER = "auto"
    GEMINI_API_KEY = ""
    GEMINI_MODEL = "gemini-flash-lite-latest"
    GEMINI_FALLBACK_MODELS = [
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-2.0-flash",
    ]
    GROQ_API_KEY = ""
    GROQ_MODEL = "llama-3.1-8b-instant"
    TMDB_BASE_URL = "https://api.themoviedb.org/3"
    TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w342"


_settings = load_settings(override=False)
for _key, _value in _settings.items():
    setattr(Config, _key, _value)
