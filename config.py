import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"


def load_settings(override=True):
    load_dotenv(ENV_PATH, override=override)
    return {
        "DEBUG": os.getenv("FLASK_DEBUG", "False").lower() == "true",
        "TMDB_API_KEY": os.getenv("TMDB_API_KEY", "").strip(),
        "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY", "").strip(),
        "GEMINI_MODEL": os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest").strip(),
        "GEMINI_FALLBACK_MODELS": [
            "gemini-flash-lite-latest",
            "gemini-3.1-flash-lite",
            "gemini-3.5-flash-lite",
        ],
        "TMDB_BASE_URL": "https://api.themoviedb.org/3",
        "TMDB_IMAGE_BASE_URL": "https://image.tmdb.org/t/p/w342",
    }


class Config:
    DEBUG = False
    TMDB_API_KEY = ""
    GEMINI_API_KEY = ""
    GEMINI_MODEL = "gemini-flash-lite-latest"
    GEMINI_FALLBACK_MODELS = [
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash-lite",
    ]
    TMDB_BASE_URL = "https://api.themoviedb.org/3"
    TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w342"


_settings = load_settings()
for _key, _value in _settings.items():
    setattr(Config, _key, _value)
