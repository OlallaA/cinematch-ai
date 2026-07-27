import logging

from flask import Flask, render_template, request

from config import Config, load_settings
from services.ai_recommender import AIServiceError, generate_recommendation
from services.movie_api import MovieApiError, search_movies


logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
app.config.from_object(Config)
app.config.update(load_settings(override=False))


@app.before_request
def refresh_runtime_settings():
    # En produccion no pisamos las env vars de Render con un .env inexistente.
    settings = load_settings(override=False)
    app.config.update(settings)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/health")
def health():
    has_tmdb = bool(app.config.get("TMDB_API_KEY"))
    has_gemini = bool(app.config.get("GEMINI_API_KEY"))
    has_groq = bool(app.config.get("GROQ_API_KEY"))
    return {
        "status": "ok",
        "tmdb_configured": has_tmdb,
        "gemini_configured": has_gemini,
        "groq_configured": has_groq,
        "ai_provider": app.config.get("AI_PROVIDER"),
        "gemini_model": app.config.get("GEMINI_MODEL"),
        "groq_model": app.config.get("GROQ_MODEL"),
    }


@app.post("/recommend")
def recommend():
    user_preference = request.form.get("preference", "").strip()

    if not user_preference:
        return render_template(
            "index.html",
            error="Escribe que tipo de pelicula te apetece ver.",
        )

    try:
        movies = search_movies(user_preference)
    except MovieApiError as error:
        return render_template("index.html", error=str(error), preference=user_preference)

    if not movies:
        return render_template(
            "index.html",
            error="No he encontrado peliculas para esa busqueda. Prueba con otra idea.",
            preference=user_preference,
        )

    ai_provider_label = "IA"
    try:
        ai_recommendation, ai_provider_label = generate_recommendation(
            user_preference,
            movies[:5],
        )
    except AIServiceError as error:
        ai_recommendation = (
            "No se pudo generar la recomendacion con IA ahora mismo. "
            f"Motivo: {error}"
        )

    return render_template(
        "results.html",
        preference=user_preference,
        movies=movies,
        ai_recommendation=ai_recommendation,
        ai_provider_label=ai_provider_label,
    )


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
