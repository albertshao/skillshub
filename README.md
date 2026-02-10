# Skills Marketplace

Skills Marketplace is a lightweight Flask application for cataloging and browsing Claude skills. It indexes local skill folders into a searchable SQLite database and surfaces key metadata (category, internal/external, GitHub source, and stars) in a clean web UI.

## Features
- Local skill indexing from `skills/` (YAML + README + examples).
- Full-text search with SQLite FTS.
- Category browsing with internal/external labels.
- GitHub metadata refresh (stars/forks/updated time) on sync.

## Project Structure
- `app/`: Flask app, routes, templates, and database models.
- `skills/`: Skill definitions (each folder contains `skill.yaml` + `README.md`).
- `data/`: Runtime SQLite database (`skillshub.db`).
- `run.py`: Development entrypoint.
- `migrate_fts.py`: FTS schema migration helper.

## Requirements
- Python 3.10+
- Dependencies in `requirements.txt`

## Setup & Run
```bash
pip install -r requirements.txt
python run.py
```
The app runs at `http://localhost:5004`.

## Syncing Skills
Use the **Sync Skills** button in the UI to:
1) Index or update local skills from `skills/`.
2) Refresh GitHub metadata (stars, forks, updated time) for skills with `github_url`.

## Configuration
Set environment variables to customize paths and GitHub refresh:
- `SKILLSHUB_DATA_DIR`: data directory (default `./data`)
- `SKILLSHUB_DB_PATH`: SQLite file path (default `./data/skillshub.db`)
- `SKILLSHUB_SKILLS_DIR`: skills directory (default `./skills`)
- `GITHUB_TOKEN`: optional token for higher GitHub API limits
- `GITHUB_REFRESH_HOURS`: refresh interval (default `6`)

## Notes
- The app writes to the local SQLite database under `data/`.
- New skills must include a `skill.yaml` and `README.md` to be indexed.
