import re
import unicodedata

import requests
from flask import current_app


class MovieApiError(Exception):
    pass


GENRE_IDS = {
    "accion": 28,
    "aventura": 12,
    "animacion": 16,
    "comedia": 35,
    "crimen": 80,
    "documental": 99,
    "drama": 18,
    "familiar": 10751,
    "familia": 10751,
    "fantasia": 14,
    "historia": 36,
    "historica": 36,
    "terror": 27,
    "horror": 27,
    "musica": 10402,
    "musical": 10402,
    "misterio": 9648,
    "romance": 10749,
    "romantica": 10749,
    "ciencia ficcion": 878,
    "sci-fi": 878,
    "scifi": 878,
    "thriller": 53,
    "suspense": 53,
    "belica": 10752,
    "guerra": 10752,
    "western": 37,
}

STOP_WORDS = {
    "dime",
    "dame",
    "quiero",
    "busco",
    "recomienda",
    "recomendame",
    "pelicula",
    "peliculas",
    "peli",
    "pelis",
    "filme",
    "filmes",
    "movie",
    "movies",
    "de",
    "del",
    "la",
    "las",
    "el",
    "los",
    "un",
    "una",
    "unos",
    "unas",
    "algo",
    "sobre",
    "con",
    "para",
    "ver",
    "tipo",
    "genero",
}


def search_movies(query, limit=12):
    api_key = current_app.config["TMDB_API_KEY"]
    if not api_key:
        raise MovieApiError("Falta configurar TMDB_API_KEY en las variables de entorno.")

    reference_title = _extract_reference_title(query)
    if reference_title:
        reference_movie = _find_first_movie(reference_title, api_key)
        if reference_movie:
            recommendations = _get_recommendations(reference_movie["id"], api_key, limit)
            if recommendations:
                return recommendations

    genre_ids = _extract_genre_ids(query)
    if genre_ids:
        movies = _discover_by_genres(genre_ids, api_key, limit)
        if movies:
            return movies

    cleaned_query = _clean_search_query(query)
    if cleaned_query:
        movies = _search_by_text(cleaned_query, api_key, limit)
        if movies:
            return movies

    return _search_by_text(query, api_key, limit)


def _discover_by_genres(genre_ids, api_key, limit):
    url = f"{current_app.config['TMDB_BASE_URL']}/discover/movie"
    params = {
        "api_key": api_key,
        "language": "es-ES",
        "include_adult": "false",
        "include_video": "false",
        "sort_by": "vote_average.desc",
        "vote_count.gte": 500,
        "with_genres": ",".join(str(genre_id) for genre_id in genre_ids),
        "page": 1,
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
    except requests.RequestException as error:
        raise MovieApiError("No se pudo consultar peliculas por genero en TMDB.") from error

    results = response.json().get("results", [])[:limit]
    movies = [_normalize_movie(movie) for movie in results]
    if movies:
        return movies

    params.pop("vote_count.gte", None)
    params["sort_by"] = "popularity.desc"
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
    except requests.RequestException as error:
        raise MovieApiError("No se pudo consultar peliculas por genero en TMDB.") from error

    results = response.json().get("results", [])[:limit]
    return [_normalize_movie(movie) for movie in results]


def _search_by_text(query, api_key, limit):
    results = _search_raw_movies(query, api_key, limit)
    return [_normalize_movie(movie) for movie in results]


def _find_first_movie(query, api_key):
    results = _search_raw_movies(query, api_key, limit=1)
    return results[0] if results else None


def _get_recommendations(movie_id, api_key, limit):
    url = f"{current_app.config['TMDB_BASE_URL']}/movie/{movie_id}/recommendations"
    params = {
        "api_key": api_key,
        "language": "es-ES",
        "page": 1,
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
    except requests.RequestException as error:
        raise MovieApiError("No se pudieron obtener recomendaciones de TMDB.") from error

    results = response.json().get("results", [])[:limit]
    return [_normalize_movie(movie) for movie in results]


def _search_raw_movies(query, api_key, limit):
    url = f"{current_app.config['TMDB_BASE_URL']}/search/movie"
    params = {
        "api_key": api_key,
        "query": query,
        "language": "es-ES",
        "include_adult": "false",
        "page": 1,
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
    except requests.RequestException as error:
        raise MovieApiError("No se pudo conectar con TMDB.") from error

    return response.json().get("results", [])[:limit]


def _extract_reference_title(query):
    normalized_query = _normalize_text(query)
    markers = [
        "parecida a ",
        "parecido a ",
        "similar a ",
        "como ",
    ]

    for marker in markers:
        if marker in normalized_query:
            original_lower = query.lower()
            marker_index = original_lower.find(marker)
            if marker_index == -1:
                continue
            return query[marker_index + len(marker) :].strip(" .,;:!?")

    return ""


def _extract_genre_ids(query):
    normalized_query = f" {_normalize_text(query)} "
    found = []

    for genre_name, genre_id in sorted(GENRE_IDS.items(), key=lambda item: len(item[0]), reverse=True):
        pattern = f" {genre_name} "
        if pattern in normalized_query and genre_id not in found:
            found.append(genre_id)

    return found


def _clean_search_query(query):
    normalized_query = _normalize_text(query)
    tokens = [
        token
        for token in re.split(r"\s+", normalized_query)
        if token and token not in STOP_WORDS and token not in GENRE_IDS
    ]
    return " ".join(tokens).strip()


def _normalize_text(value):
    value = value.lower().strip()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = re.sub(r"[^a-z0-9\s\-]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _normalize_movie(movie):
    poster_path = movie.get("poster_path")
    poster_url = None
    if poster_path:
        poster_url = f"{current_app.config['TMDB_IMAGE_BASE_URL']}{poster_path}"

    release_date = movie.get("release_date") or ""
    year = release_date[:4] if release_date else "Sin fecha"
    overview = movie.get("overview") or "Sin sinopsis disponible."

    return {
        "tmdb_id": movie.get("id"),
        "title": movie.get("title") or "Titulo desconocido",
        "year": year,
        "overview": overview,
        "rating": round(movie.get("vote_average") or 0, 1),
        "poster_url": poster_url,
    }


def get_recommendations_for_movie(movie_id, limit=12):
    api_key = current_app.config["TMDB_API_KEY"]
    if not api_key:
        raise MovieApiError("Falta configurar TMDB_API_KEY en las variables de entorno.")
    return _get_recommendations(movie_id, api_key, limit)
