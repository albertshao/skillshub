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
        db.create_all()
        connection = db.engine.connect()
        connection.execute(
            text(
                "CREATE VIRTUAL TABLE IF NOT EXISTS skills_fts USING fts5(skill_id, skill_name, description, content, tags);"
            )
        )
        connection.commit()
        connection.close()
