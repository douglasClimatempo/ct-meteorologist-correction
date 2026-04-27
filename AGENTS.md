# Repository Guidelines

## Project Scope
This repository contains:

- `backend/`: FastAPI API for ingest and weather endpoints.
- `frontend/`: Next.js UI for docs and status pages.
- `capitals.json`: source of capital names and coordinates for weather queries.

## Weather Response Rules
When changing the weather integration or its response shape, preserve these normalization rules unless the user explicitly requests a change:

- `precipitation.data`: do not return `daily`.
- `temperature.data`: do not return `daily`.
- `temperature.data.dawn`: do not return `average` or `range`.
- `temperature.data.morning`: do not return `average` or `range`.
- `temperature.data.afternoon`: do not return `average` or `range`.
- `temperature.data.night`: do not return `average` or `range`.
- `icon.data`: do not return `daily`.
- `icon.data.dawn`: preserve `id` and `resource` when the provider sends them; if the provider returns an empty object, preserve `{}` and do not synthesize a fallback.
- `icon.data.dawn`: do not return `shortPhraseEs`, `descriptionPt`, `descriptionEn`, or `descriptionEs`.
- `icon.data.morning`: preserve `id` and `resource`; `resource` is the canonical field for app consumption/display.
- `icon.data.morning`: do not return `shortPhraseEs`, `descriptionPt`, `descriptionEn`, or `descriptionEs`.
- `icon.data.afternoon`: preserve `id` and `resource`; `resource` is the canonical field for app consumption/display.
- `icon.data.afternoon`: do not return `shortPhraseEs`, `descriptionPt`, `descriptionEn`, or `descriptionEs`.
- `icon.data.night`: preserve `id` and `resource`; `resource` is the canonical field for app consumption/display.
- `icon.data.night`: do not return `shortPhraseEs`, `descriptionPt`, `descriptionEn`, or `descriptionEs`.

## Change Discipline
- Keep the code and tests as the source of truth for behavior.
- If a weather normalization rule changes, update both:
  - backend implementation
  - backend tests
- Update this file only when a response-shape rule becomes a durable project convention.
