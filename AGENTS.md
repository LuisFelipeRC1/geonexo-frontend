# GeoNexo frontend agent guide

Read [AI_CONTEXT.md](AI_CONTEXT.md) for the current architecture and documentation map before making changes. `STATUS.md`, `PLAN.md` and dated validation notes also contain historical states.

## Product context

GeoNexo helps specialists inspect acoustic wellbore images and communicates uncertainty. The MVP should work for a juror without account setup and must not present estimates as measurements or alerts as diagnoses.

## Repository role

This repository owns the Streamlit host, premium React component, navigation, accessibility, plots, Copilot, session notes and reports. The sibling `geonexo-backend` owns WAID ingestion, image processing, training, reconstruction, metrics, uncertainty and anomaly detection. The public app installs its `geonexo-engine` Python package and runs CPU inference in the Streamlit process. Do not duplicate scientific processing locally.

## Architecture and conventions

- Python 3.11–3.15, Streamlit, React and Plotly.
- `app.py` selects `premium_workspace.py` by default; `mvp_workspace.py` remains the classic fallback. `runtime.py` pins and caches the model. `premium_bridge.py` serializes backend results for React.
- Treat the backend Python package, its tests and `docs/API_CONTRACT.md` as the source of truth for scientific fields. FastAPI is optional locally; the public app does not call a separately hosted API.
- Display matrices as `[depth row][azimuth column]`; azimuth is sample index, not degrees.
- Preserve the distinction between measured, estimated, abstained and naturally missing values.
- V2 uses `risk_db` and `uncertainty_score = risk_db / 10 dB`; neither is a probability. Do not calculate error without a true reference or modify scientific thresholds to improve the UI.
- For authorized public WAID analyses, Copilot may send a sanitized question and limited qualitative context to the selected provider. Imported/private data use local synthesis; do not claim free-text sanitization is complete.
- Keep code and tests inside this repository; do not create sibling workspace directories.

## Validation and workflow

- Run `python -m pytest -q` and `python -m compileall -q app.py runtime.py premium_workspace.py mvp_workspace.py tests`. For React changes, run `npm.cmd test` and `npm.cmd run build` inside `frontend_premium/`.
- Test the installed engine contract and local Streamlit flow for integration changes; coordinate backend changes in the sibling repository.
- Inspect Git state before changes and commits; do not overwrite another contributor's work.
- Use Conventional Commits and never force push.
- Do not close issues until their stated acceptance criteria have been checked.
