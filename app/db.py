from pathlib import Path

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text


db = SQLAlchemy()


def init_db(app):
    data_dir = Path(app.config["DATA_DIR"])
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = Path(app.config["DB_PATH"])
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    with app.app_context():
        from . import models

        db.create_all()
        connection = db.engine.connect()
        _ensure_skill_columns(connection)
        connection.execute(
            text(
                "CREATE VIRTUAL TABLE IF NOT EXISTS skills_fts USING fts5(skill_id, skill_name, description, content, tags, examples, github_url);"
            )
        )
        connection.commit()
        connection.close()


def _ensure_skill_columns(connection) -> None:
    columns = {
        "github_stars": "github_stars INTEGER",
        "github_forks": "github_forks INTEGER",
        "github_updated_at": "github_updated_at TEXT",
        "github_last_sync": "github_last_sync TEXT",
    }
    existing = {
        row._mapping["name"]
        for row in connection.execute(text("PRAGMA table_info(skills)")).fetchall()
    }
    for column, definition in columns.items():
        if column not in existing:
            connection.execute(text(f"ALTER TABLE skills ADD COLUMN {definition}"))
