import os
from pathlib import Path


class Config:
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = Path(os.environ.get("SKILLSHUB_DATA_DIR", BASE_DIR / "data"))
    DB_PATH = Path(os.environ.get("SKILLSHUB_DB_PATH", DATA_DIR / "skillshub.db"))
    SKILLS_DIR = Path(os.environ.get("SKILLSHUB_SKILLS_DIR", BASE_DIR / "skills"))
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DB_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
