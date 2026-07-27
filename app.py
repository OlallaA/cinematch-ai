from flask import Flask, render_template, request

from config import Config, load_settings
from services.gemini_ai import GeminiServiceError, generate_recommendation
from services.movie_api import MovieApiError, search_movies


app = Flask(__name__)
app.config.from_object(Config)


@app.before_request
def refresh_runtime_settings():
    settings = load_settings(override=True)
    app.config.update(settings)


@app.get("/")
def index():
    return render_template("index.html")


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

    try:
        ai_recommendation = generate_recommendation(user_preference, movies[:5])
    except GeminiServiceError as error:
        ai_recommendation = (
            "No se pudo generar la recomendacion con IA ahora mismo. "
            f"Motivo: {error}"
        )

    return render_template(
        "results.html",
        preference=user_preference,
        movies=movies,
        ai_recommendation=ai_recommendation,
    )


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
