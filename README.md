# CineMatch AI

Aplicacion web en Python que consume la API de TMDB y usa IA para recomendar una pelicula segun las preferencias del usuario.

## Stack

- Python
- Flask
- TMDB API
- Groq API (recomendada en Render)
- Google Gemini API (funciona bien en local)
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
SECRET_KEY=...
TMDB_API_KEY=...
GROQ_API_KEY=...
GEMINI_API_KEY=...
AI_PROVIDER=auto
```

Ejecuta la aplicacion:

```bash
python app.py
```

Abre `http://127.0.0.1:5000`.

## Variables de entorno

- `SECRET_KEY`: clave secreta de Flask para sesiones.
- `DATABASE_PATH`: ruta del SQLite local. Por defecto `data/cinematch.db`.
- `TMDB_API_KEY`: clave de la API de TMDB.
- `AI_PROVIDER`: `auto`, `groq` o `gemini`.
- `GROQ_API_KEY`: clave de Groq. Recomendada para Render.
- `GROQ_MODEL`: modelo de Groq. Por defecto `llama-3.1-8b-instant`.
- `GEMINI_API_KEY`: clave de Google Gemini.
- `GEMINI_MODEL`: modelo de Gemini. Por defecto `gemini-flash-lite-latest`.
- `FLASK_DEBUG`: `True` solo en local.

Con `AI_PROVIDER=auto`, la app prioriza Groq si hay clave y, si no, usa Gemini.

## Por que Groq en Render

Gemini puede devolver este error en servidores cloud:

```text
User location is not supported for the API use.
```

Eso no es un fallo de tu codigo: Google bloquea el uso de la API segun la ubicacion del servidor. Groq suele funcionar bien desde Render y tiene capa gratuita.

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
   - `SECRET_KEY` (una cadena larga aleatoria)
   - `TMDB_API_KEY`
   - `GROQ_API_KEY`
   - `AI_PROVIDER=auto`
   - `GROQ_MODEL=llama-3.1-8b-instant`
   - `FLASK_DEBUG=False`
   - opcional: `GEMINI_API_KEY`

Nota: en el plan free de Render el disco es efimero, asi que la base SQLite de usuarios/favoritos puede reiniciarse en redespliegues.
7. Despliega y abre la URL publica que te da Render.

Para seguir haciendo cambios:
1. Edita el codigo en local.
2. Haz commit y push a GitHub.
3. Render redespliega automaticamente la preview.

## Arquitectura

La aplicacion usa una arquitectura ligera:

- `app.py`: rutas Flask y coordinacion del flujo.
- `services/db.py`: usuarios y favoritos con SQLite.
- `services/movie_api.py`: consumo de TMDB.
- `services/ai_recommender.py`: selecciona proveedor de IA.
- `services/groq_ai.py`: generacion con Groq.
- `services/gemini_ai.py`: generacion con Gemini.
- `templates/`: interfaz HTML.
- `static/`: estilos.

## Flujo principal

1. El usuario escribe que tipo de pelicula quiere ver.
2. Flask recibe la peticion.
3. `movie_api.py` interpreta la consulta:
   - `parecida a X` usa recomendaciones de TMDB.
   - generos como `fantasia`, `terror` o `comedia` usan `/discover/movie`.
   - en el resto de casos usa busqueda por texto.
4. `ai_recommender.py` llama a Groq o Gemini con un prompt corto.
5. La IA recomienda una de las peliculas encontradas.

## Funciones de cuenta

- Registro e inicio de sesion.
- Lista de favoritos por usuario.
- Boton `Sorprendeme` basado en un favorito aleatorio + IA.

Las propuestas futuras estan documentadas en `.docs/todos/`.

