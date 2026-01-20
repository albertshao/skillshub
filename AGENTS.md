# Repository Guidelines

## Project Structure & Module Organization
`app/` contains the Flask application. Core pieces live in `app/config.py` (settings), `app/db.py` (SQLAlchemy setup), `app/models.py` (ORM models), and `app/routes.py` (HTTP routes). Server-rendered views are in `app/templates/`, and static assets are in `app/static/`. Sample skill bundles live under `skills/` with per-skill `skill.yaml` and supporting README/example content. The SQLite database is created at runtime in `data/skillshub.db`. Design and requirements docs are in `docs/`. Entrypoints are `run.py` (web app) and `migrate_fts.py` (FTS migration).

## Build, Test, and Development Commands
- `pip install -r requirements.txt` installs Python dependencies.
- `python run.py` starts the app on `http://localhost:5004` (host `0.0.0.0`).
- `python migrate_fts.py` rebuilds the `skills_fts` table when schema changes are needed.
- Optional: `SKILLSHUB_DATA_DIR=./data SKILLSHUB_SKILLS_DIR=./skills python run.py` to override data and skills locations.

## Coding Style & Naming Conventions
Use 4-space indentation and follow PEP 8 conventions for Python. Module names are snake_case (for example, `migrate_fts.py`), classes use CamelCase (for example, `Config`), and functions are lower_snake_case. Templates use descriptive names like `skill_detail.html` to match routes; keep new templates consistent with existing naming.

## Testing Guidelines
No automated test suite is configured in this repository, and there is no coverage requirement. If you add tests, place them under a new `tests/` directory and use clear names like `test_routes.py`. Include the test command you used in your PR description.

## Commit & Pull Request Guidelines
The current Git history only contains "Initial commit", so there is no established commit message convention. Use concise, imperative summaries (for example, "Add skill search filter") and keep unrelated changes separate. PRs should include a short summary, testing notes (even if manual), and screenshots for template or UI changes.

## Configuration & Data Notes
Runtime data is stored in `data/` by default and should not be edited manually. You can override paths with `SKILLSHUB_DATA_DIR`, `SKILLSHUB_DB_PATH`, and `SKILLSHUB_SKILLS_DIR`. Set `SECRET_KEY` in non-development environments.
