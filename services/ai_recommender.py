import logging

from flask import current_app

from services.gemini_ai import GeminiServiceError
from services.gemini_ai import build_prompt
from services.gemini_ai import generate_recommendation as generate_with_gemini
from services.groq_ai import GroqServiceError
from services.groq_ai import generate_recommendation as generate_with_groq


logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    pass


def generate_recommendation(user_preference, movies):
    prompt = build_prompt(user_preference, movies)
    providers = _provider_order()
    errors = []

    for provider in providers:
        try:
            if provider == "groq":
                return generate_with_groq(user_preference, movies, prompt), "Groq"
            if provider == "gemini":
                return generate_with_gemini(user_preference, movies, prompt), "Gemini"
        except (GroqServiceError, GeminiServiceError) as error:
            logger.warning("Provider %s failed: %s", provider, error)
            errors.append(f"{provider}: {error}")

    if not providers:
        raise AIServiceError(
            "No hay proveedor de IA configurado. Anade GROQ_API_KEY o GEMINI_API_KEY."
        )

    raise AIServiceError(" | ".join(errors))


def _provider_order():
    configured = (current_app.config.get("AI_PROVIDER") or "auto").strip().lower()
    has_groq = bool((current_app.config.get("GROQ_API_KEY") or "").strip())
    has_gemini = bool((current_app.config.get("GEMINI_API_KEY") or "").strip())

    if configured == "groq":
        return ["groq"] if has_groq else []
    if configured == "gemini":
        return ["gemini"] if has_gemini else []

    # auto: prioriza Groq porque Gemini suele fallar por ubicacion en Render
    order = []
    if has_groq:
        order.append("groq")
    if has_gemini:
        order.append("gemini")
    return order
