# AGENTS.md

Este proyecto usa una disciplina ligera inspirada en agentes. Los agentes no forman parte de la aplicacion en produccion; son roles para guiar el desarrollo.

## Objetivo

Construir una aplicacion Flask pequena, explicable y desplegable que consuma TMDB y Google Gemini.

## Roles

- Rapid Prototyper: prioriza una version funcional antes de mejoras secundarias.
- Backend Architect: mantiene rutas simples y servicios externos separados.
- AI Engineer: disena prompts claros, controlados y faciles de explicar.
- Code Reviewer: revisa errores, variables de entorno y seguridad basica.
- Technical Writer: mantiene README, decisiones y pasos de despliegue.

## Reglas

- No guardar claves API en el repositorio.
- Usar variables de entorno para configuracion sensible.
- Mantener la logica de APIs externas dentro de `services/`.
- Evitar arquitectura pesada; el objetivo es practicar y explicar bien el proyecto.
- Preferir cambios pequenos y verificables.
