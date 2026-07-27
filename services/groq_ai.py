import logging

import requests
from flask import current_app


logger = logging.getLogger(__name__)


class GroqServiceError(Exception):
    pass


def generate_recommendation(user_preference, movies, prompt):
    api_key = (current_app.config.get("GROQ_API_KEY") or "").strip()
    if not api_key:
        raise GroqServiceError("Falta configurar GROQ_API_KEY en las variables de entorno.")

    model = current_app.config.get("GROQ_MODEL") or "llama-3.1-8b-instant"
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.6,
        "max_tokens": 220,
        "messages": [
            {
                "role": "system",
                "content": "Eres un recomendador de cine breve y claro. Responde siempre en espanol.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
    except requests.RequestException as error:
        raise GroqServiceError(_build_error_message(error, model)) from error

    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        raise GroqServiceError("Groq devolvio una respuesta vacia.")

    text = ((choices[0].get("message") or {}).get("content") or "").strip()
    if not text:
        raise GroqServiceError("Groq devolvio una respuesta vacia.")

    logger.info("Recommendation generated with Groq model %s", model)
    return text


def _build_error_message(error, model):
    response = getattr(error, "response", None)
    if response is None:
        return "No se pudo conectar con Groq desde el servidor."

    detail = ""
    try:
        message = response.json().get("error", {}).get("message", "")
        if message:
            detail = f" Detalle: {message[:300]}"
    except ValueError:
        if response.text:
            detail = f" Detalle: {response.text[:300]}"

    if response.status_code == 401:
        return f"La clave de Groq no es valida.{detail}"
    if response.status_code == 429:
        return f"Groq ha alcanzado el limite de cuota para {model}.{detail}"
    return f"Groq ha devuelto un error HTTP {response.status_code}.{detail}"
