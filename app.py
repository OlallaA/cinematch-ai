import json
import logging
import random
import secrets
import sqlite3
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from config import BASE_DIR, Config, load_settings
from services.ai_recommender import AIServiceError, generate_recommendation
from services.db import (
    add_favorite,
    close_db,
    create_user,
    get_favorite_ids,
    get_user_by_id,
    init_db,
    list_favorites,
    remove_favorite,
    verify_user,
)
from services.movie_api import MovieApiError, get_recommendations_for_movie, search_movies


logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
app.config.from_object(Config)
app.config.update(load_settings(override=False))
app.teardown_appcontext(close_db)

RESULTS_DIR = BASE_DIR / "data" / "results"


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Inicia sesion para usar esta funcion.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def _results_path(token):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return RESULTS_DIR / f"{token}.json"


def save_results_payload(payload):
    # Guardamos en disco porque la cookie de sesion no aguanta tantas peliculas.
    token = session.get("results_token") or secrets.token_hex(16)
    path = _results_path(token)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    session["results_token"] = token
    session.modified = True


def load_results_payload():
    token = session.get("results_token")
    if not token:
        return None

    path = _results_path(token)
    if not path.exists():
        return None

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _clear_results():
    token = session.get("results_token")
    if token:
        path = _results_path(token)
        if path.exists():
            path.unlink()


def redirect_after_favorite_change():
    referrer = request.referrer
    if referrer:
        path = urlparse(referrer).path or ""
        if path.rstrip("/").endswith("/results"):
            return redirect(url_for("results"))
        if "/favorites" in path:
            return redirect(url_for("favorites"))
    if load_results_payload():
        return redirect(url_for("results"))
    return redirect(url_for("favorites"))


@app.before_request
def prepare_request():
    settings = load_settings(override=False)
    # No regenerar SECRET_KEY en cada request si ya existe en la app.
    settings.pop("SECRET_KEY", None)
    app.config.update(settings)

    init_db()
    user_id = session.get("user_id")
    g.user = get_user_by_id(user_id) if user_id else None


@app.context_processor
def inject_user():
    return {"current_user": g.get("user")}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "tmdb_configured": bool(app.config.get("TMDB_API_KEY")),
        "gemini_configured": bool(app.config.get("GEMINI_API_KEY")),
        "groq_configured": bool(app.config.get("GROQ_API_KEY")),
        "ai_provider": app.config.get("AI_PROVIDER"),
        "gemini_model": app.config.get("GEMINI_MODEL"),
        "groq_model": app.config.get("GROQ_MODEL"),
    }


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if len(username) < 3:
            flash("El usuario debe tener al menos 3 caracteres.", "warning")
        elif len(password) < 6:
            flash("La contrasena debe tener al menos 6 caracteres.", "warning")
        elif password != confirm:
            flash("Las contrasenas no coinciden.", "warning")
        else:
            try:
                user = create_user(username, password)
            except sqlite3.IntegrityError:
                flash("Ese usuario ya existe.", "warning")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash("Cuenta creada. Ya puedes guardar favoritos.", "success")
                return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = verify_user(username, password)
        if user is None:
            flash("Usuario o contrasena incorrectos.", "warning")
        else:
            session.clear()
            session["user_id"] = user["id"]
            next_url = request.args.get("next") or url_for("index")
            flash(f"Hola, {user['username']}.", "success")
            return redirect(next_url)

    return render_template("login.html")


@app.post("/logout")
def logout():
    _clear_results()
    session.clear()
    flash("Sesion cerrada.", "success")
    return redirect(url_for("index"))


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

    save_results_payload(
        {
            "preference": user_preference,
            "movies": movies,
            "ai_recommendation": ai_recommendation,
            "ai_provider_label": ai_provider_label,
            "mode": "search",
            "seed_movie": None,
        }
    )
    return redirect(url_for("results"))


@app.get("/results")
def results():
    payload = load_results_payload()
    if not payload:
        flash("Haz una busqueda para ver resultados.", "warning")
        return redirect(url_for("index"))

    favorite_ids = get_favorite_ids(g.user["id"]) if g.user else set()
    return render_template(
        "results.html",
        preference=payload.get("preference"),
        movies=payload.get("movies") or [],
        ai_recommendation=payload.get("ai_recommendation"),
        ai_provider_label=payload.get("ai_provider_label") or "IA",
        favorite_ids=favorite_ids,
        mode=payload.get("mode") or "search",
        seed_movie=payload.get("seed_movie"),
    )


@app.get("/favorites")
@login_required
def favorites():
    movies = list_favorites(g.user["id"])
    return render_template("favorites.html", movies=movies)


@app.post("/favorites/add")
@login_required
def favorites_add():
    movie = {
        "tmdb_id": request.form.get("tmdb_id", type=int),
        "title": request.form.get("title", "").strip(),
        "year": request.form.get("year", "").strip(),
        "overview": request.form.get("overview", "").strip(),
        "rating": request.form.get("rating", type=float) or 0,
        "poster_url": request.form.get("poster_url", "").strip() or None,
    }

    if not movie["tmdb_id"] or not movie["title"]:
        flash("No se pudo guardar la pelicula.", "warning")
    else:
        add_favorite(g.user["id"], movie)
        flash(f"'{movie['title']}' anadida a favoritos.", "success")

    return redirect_after_favorite_change()


@app.post("/favorites/remove")
@login_required
def favorites_remove():
    tmdb_id = request.form.get("tmdb_id", type=int)
    if tmdb_id:
        remove_favorite(g.user["id"], tmdb_id)
        flash("Pelicula eliminada de favoritos.", "success")
    return redirect_after_favorite_change()


@app.post("/surprise")
@login_required
def surprise():
    favorites_list = list_favorites(g.user["id"])
    if not favorites_list:
        flash("Guarda al menos una pelicula favorita para usar Sorprendeme.", "warning")
        return redirect(url_for("favorites"))

    seed_movie = random.choice(favorites_list)
    try:
        movies = get_recommendations_for_movie(seed_movie["tmdb_id"], limit=12)
    except MovieApiError as error:
        flash(str(error), "warning")
        return redirect(url_for("favorites"))

    # Evitar recomendar peliculas que ya estan en favoritos si hay alternativas.
    favorite_ids = {item["tmdb_id"] for item in favorites_list}
    filtered = [movie for movie in movies if movie.get("tmdb_id") not in favorite_ids]
    movies = filtered or movies

    if not movies:
        flash(
            "No he encontrado recomendaciones nuevas a partir de tus favoritos.",
            "warning",
        )
        return redirect(url_for("favorites"))

    preference = (
        "Recomendacion aleatoria basada en mis favoritos. "
        f"Pelicula semilla: {seed_movie['title']}. "
        "Favoritos del usuario: "
        + ", ".join(item["title"] for item in favorites_list[:8])
    )

    ai_provider_label = "IA"
    try:
        ai_recommendation, ai_provider_label = generate_recommendation(
            preference,
            movies[:5],
        )
    except AIServiceError as error:
        ai_recommendation = (
            "No se pudo generar la recomendacion con IA ahora mismo. "
            f"Motivo: {error}"
        )

    save_results_payload(
        {
            "preference": f"Sorpresa a partir de {seed_movie['title']}",
            "movies": movies,
            "ai_recommendation": ai_recommendation,
            "ai_provider_label": ai_provider_label,
            "mode": "surprise",
            "seed_movie": seed_movie,
        }
    )
    return redirect(url_for("results"))


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
