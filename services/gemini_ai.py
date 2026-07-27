import logging

import requests
from flask import current_app


logger = logging.getLogger(__name__)


class GeminiServiceError(Exception):
    pass


def generate_recommendation(user_preference, movies, prompt=None):
    api_key = (current_app.config.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise GeminiServiceError(
            "Falta configurar GEMINI_API_KEY en las variables de entorno de Render."
        )

    prompt = prompt or build_prompt(user_preference, movies)
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.6,
            "maxOutputTokens": 220,
        },
    }

    last_error = None
    for model in _candidate_models():
        try:
            response = _request_gemini(model, api_key, payload)
            text = _extract_text(response.json())
            if not text:
                raise GeminiServiceError("Gemini devolvio una respuesta vacia.")
            return text
        except GeminiServiceError as error:
            logger.warning("Gemini failed with model %s: %s", model, error)
            last_error = error

    raise last_error or GeminiServiceError("Gemini no ha respondido correctamente.")


def _candidate_models():
    configured_model = current_app.config.get("GEMINI_MODEL") or "gemini-flash-lite-latest"
    models = [configured_model, *current_app.config.get("GEMINI_FALLBACK_MODELS", [])]
    return list(dict.fromkeys(model for model in models if model))


def _request_gemini(model, api_key, payload):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        # Algunos entornos aceptan mejor la key por query param.
        if response.status_code in {400, 401, 403}:
            response = requests.post(
                url,
                params={"key": api_key},
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30,
            )
        response.raise_for_status()
        return response
    except requests.RequestException as error:
        raise GeminiServiceError(_build_error_message(error, model)) from error


def _extract_text(data):
    candidates = data.get("candidates", [])
    if not candidates:
        return ""

    parts = candidates[0].get("content", {}).get("parts", [])
    return "\n".join(part.get("text", "") for part in parts).strip()


def _build_error_message(error, model):
    response = getattr(error, "response", None)
    if response is None:
        return "No se pudo conectar con Gemini desde el servidor."

    api_message = _extract_api_error_message(response)
    detail = f" Detalle: {api_message}" if api_message else ""

    if response.status_code == 429:
        return (
            f"Gemini ha rechazado la peticion por limite de cuota para {model}.{detail}"
        )

    if response.status_code in {400, 401}:
        return (
            f"Gemini ha rechazado la clave o el modelo {model}.{detail} "
            "Revisa GEMINI_API_KEY en Render."
        )

    if response.status_code == 403:
        return (
            f"La clave de Gemini no tiene permisos para usar este servicio.{detail}"
        )

    if response.status_code == 404:
        return f"El modelo de Gemini {model} no esta disponible.{detail}"

    return f"Gemini ha devuelto un error HTTP {response.status_code}.{detail}"


def _extract_api_error_message(response):
    try:
        data = response.json()
    except ValueError:
        return response.text[:300]

    return data.get("error", {}).get("message", "")[:300]


def build_prompt(user_preference, movies):
    movie_lines = []
    for index, movie in enumerate(movies, start=1):
        overview = _shorten_text(movie["overview"], 140)
        movie_lines.append(
            f"{index}. {movie['title']} ({movie['year']}) | {movie['rating']}/10 | {overview}"
        )

    return (
        "Recomienda 1 pelicula de la lista. Responde en espanol, breve (maximo 2 parrafos). "
        "No inventes titulos fuera de la lista.\n"
        f"Preferencia: {user_preference}\n"
        "Lista:\n"
        f"{chr(10).join(movie_lines)}"
    )


def _shorten_text(value, max_length):
    value = (value or "").strip()
    if len(value) <= max_length:
        return value
    return value[: max_length - 3].rstrip() + "..."
