# ADR 0001: Arquitectura inicial

## Estado

Aceptada

## Contexto

El proyecto debe servir para practicar una prueba tecnica de DAW. Necesita consumir una API externa, usar IA y ser facil de desplegar en un servidor gratuito.

## Decision

Usaremos Flask con una arquitectura ligera basada en servicios:

- `app.py` para rutas y coordinacion.
- `services/movie_api.py` para TMDB.
- `services/gemini_ai.py` para Gemini.
- `templates/` para vistas HTML.
- `static/` para estilos.

## Consecuencias

- El proyecto es facil de entender y explicar.
- La logica externa queda separada de las rutas Flask.
- No se introduce una arquitectura pesada innecesaria.
- La aplicacion se puede desplegar en Render con `gunicorn app:app`.
