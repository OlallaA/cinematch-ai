import requests
from flask import current_app


class GeminiServiceError(Exception):
    pass


def generate_recommendation(user_preference, movies):
    api_key = current_app.config["GEMINI_API_KEY"]
    if not api_key:
        raise GeminiServiceError("Falta configurar GEMINI_API_KEY en las variables de entorno.")

    prompt = _build_prompt(user_preference, movies)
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
            last_error = error

    raise last_error or GeminiServiceError("Gemini no ha respondido correctamente.")


def _candidate_models():
    configured_model = current_app.config["GEMINI_MODEL"]
    models = [configured_model, *current_app.config["GEMINI_FALLBACK_MODELS"]]
    return list(dict.fromkeys(model for model in models if model))


def _request_gemini(model, api_key, payload):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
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
        return "No se pudo conectar con Gemini."

    api_message = _extract_api_error_message(response)
    detail = f" Detalle: {api_message}" if api_message else ""

    if response.status_code == 429:
        return f"Gemini ha rechazado la peticion por limite de cuota o plan gratuito no disponible para {model}.{detail}"

    if response.status_code == 400:
        return f"Gemini ha rechazado la peticion usando {model}.{detail}"

    if response.status_code == 403:
        return f"La clave de Gemini no tiene permisos para usar este servicio.{detail}"

    if response.status_code == 404:
        return f"El modelo de Gemini {model} no esta disponible.{detail}"

    return f"Gemini ha devuelto un error HTTP {response.status_code}.{detail}"


def _extract_api_error_message(response):
    try:
        data = response.json()
    except ValueError:
        return response.text[:300]

    return data.get("error", {}).get("message", "")[:300]


def _build_prompt(user_preference, movies):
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
