# GeoNexo frontend agent guide

## Product context

GeoNexo helps specialists inspect acoustic wellbore images and communicates uncertainty. The MVP should work for a juror without account setup and must not present estimates as measurements or alerts as diagnoses.

## Repository role

This repository owns the Streamlit user experience, navigation, accessibility, plotting, API client and presentation of loading/error states. The sibling `geonexo-backend` exclusively owns WAID ingestion, image processing, training, reconstruction, metrics, uncertainty and anomaly detection. Do not duplicate scientific processing locally.

## Architecture and conventions

- Python 3.11–3.15, Streamlit and Plotly.
- Use `geonexo/api_client.py` for backend requests; base URL is `GEONEXO_API_URL`.
- Treat OpenAPI and backend `docs/API_CONTRACT.md` as the source of truth.
- Display matrices as `[depth row][azimuth column]`; azimuth is sample index, not degrees.
- Preserve the distinction between measured, estimated, abstained and naturally missing values.
- Do not invent fallback inference. When the API is unavailable, show a concrete connection/error state.
- Keep code and tests inside this repository; do not create sibling workspace directories.

## Validation and workflow

- Run `python -m pytest -q` and `python -m compileall -q app.py geonexo tests`.
- Test the client against local API for integration changes.
- Inspect Git state before changes and commits; do not overwrite another contributor's work.
- Use Conventional Commits and never force push.
- Do not close issues until their stated acceptance criteria have been checked.
