from datetime import datetime

from .db import db


class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.String(255), unique=True, nullable=False)
    skill_name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(255), nullable=False)
    tags = db.Column(db.String(512))
    status = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text)
    inputs = db.Column(db.Text)
    outputs = db.Column(db.Text)
    owner_team = db.Column(db.String(255))
    version = db.Column(db.String(64))
    last_updated = db.Column(db.String(32))
    repo = db.Column(db.String(255))
    path = db.Column(db.String(512))
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
