# CineMatch AI

Aplicacion web en Python que consume la API de TMDB y usa Google Gemini para recomendar una pelicula segun las preferencias del usuario.

## Stack

- Python
- Flask
- TMDB API
- Google Gemini API mediante REST
- Render para despliegue

## Instalacion local

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edita `.env` y configura:

```text
TMDB_API_KEY=...
GEMINI_API_KEY=...
```

Ejecuta la aplicacion:

```bash
python app.py
```

Abre `http://127.0.0.1:5000`.

## Variables de entorno

- `TMDB_API_KEY`: clave de la API de TMDB.
- `GEMINI_API_KEY`: clave de Google Gemini.
- `GEMINI_MODEL`: modelo de Gemini. Por defecto `gemini-flash-lite-latest`.
- `FLASK_DEBUG`: `True` solo en local.

Si el modelo configurado falla, la app prueba automaticamente modelos ligeros alternativos definidos en `config.py`.

## Despliegue en Render

1. Crea un repositorio en GitHub y sube este proyecto.
2. Entra en [https://render.com](https://render.com) y crea una cuenta.
3. Pulsa **New +** -> **Web Service**.
4. Conecta el repositorio de GitHub.
5. Configura:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Instance type:** Free
6. En **Environment** anade:
   - `TMDB_API_KEY`
   - `GEMINI_API_KEY`
   - `GEMINI_MODEL=gemini-flash-lite-latest`
   - `FLASK_DEBUG=False`
7. Despliega y abre la URL publica que te da Render.

Para seguir haciendo cambios:
1. Edita el codigo en local.
2. Haz commit y push a GitHub.
3. Render redespliega automaticamente la preview.

## Arquitectura

La aplicacion usa una arquitectura ligera:

- `app.py`: rutas Flask y coordinacion del flujo.
- `services/movie_api.py`: consumo de TMDB.
- `services/gemini_ai.py`: generacion de recomendacion con Gemini.
- `templates/`: interfaz HTML.
- `static/`: estilos.

## Flujo principal

1. El usuario escribe que tipo de pelicula quiere ver.
2. Flask recibe la peticion.
3. `movie_api.py` interpreta la consulta:
   - `parecida a X` usa recomendaciones de TMDB.
   - generos como `fantasia`, `terror` o `comedia` usan `/discover/movie`.
   - en el resto de casos usa busqueda por texto.
4. `gemini_ai.py` crea un prompt corto y llama a Gemini por HTTP.
5. Gemini recomienda una de las peliculas encontradas.

## Roadmap

- Login y usuarios.
- Lista de peliculas favoritas.
- Boton de recomendacion aleatoria basada en los favoritos del usuario.

Las propuestas futuras estan documentadas en `.docs/todos/`.
