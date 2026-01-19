from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import yaml
from sqlalchemy import text

from .db import db
from .models import Skill


VALID_STATUSES = {"Draft", "Experimental", "Pilot", "Production", "Deprecated"}


@dataclass
class SkillRecord:
    skill_id: str
    skill_name: str
    category: str
    status: str
    description: str
    inputs: str
    outputs: str
    owner_team: str
    version: str
    last_updated: str
    tags: str
    content: str
    path: str


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _normalize_tags(tags: Optional[List[str]]) -> str:
    if not tags:
        return ""
    return ", ".join(tags)


def _validate_status(status: str) -> str:
    if status not in VALID_STATUSES:
        return "Draft"
    return status


def parse_skill_dir(skill_dir: Path) -> Optional[SkillRecord]:
    skill_yaml = skill_dir / "skill.yaml"
    readme = skill_dir / "README.md"

    if not skill_yaml.exists() or not readme.exists():
        return None

    data = yaml.safe_load(skill_yaml.read_text(encoding="utf-8")) or {}
    skill_id = data.get("skill_id") or skill_dir.name
    skill_name = data.get("skill_name") or skill_id.replace("_", " ").title()
    category = data.get("category") or "Uncategorized"
    status = _validate_status(data.get("status") or "Draft")
    description = data.get("description") or ""
    inputs = ", ".join(data.get("inputs") or [])
    outputs = ", ".join(data.get("outputs") or [])
    owner = data.get("owner") or {}
    owner_team = owner.get("team", "")
    version = data.get("version") or ""
    last_updated = str(data.get("last_updated") or "")
    tags = _normalize_tags(data.get("tags"))
    content = readme.read_text(encoding="utf-8")

    return SkillRecord(
        skill_id=skill_id,
        skill_name=skill_name,
        category=category,
        status=status,
        description=description,
        inputs=inputs,
        outputs=outputs,
        owner_team=owner_team,
        version=version,
        last_updated=last_updated,
        tags=tags,
        content=content,
        path=str(skill_dir),
    )


def discover_skill_dirs(base_dir: Path) -> List[Path]:
    if not base_dir.exists():
        return []
    return [
        p for p in base_dir.rglob("*") if p.is_dir() and (p / "skill.yaml").exists()
    ]


def upsert_skill(record: SkillRecord) -> Skill:
    skill = Skill.query.filter_by(skill_id=record.skill_id).first()
    if skill is None:
        skill = Skill()
        db.session.add(skill)

    skill.skill_id = record.skill_id
    skill.skill_name = record.skill_name
    skill.category = record.category
    skill.status = record.status
    skill.description = record.description
    skill.inputs = record.inputs
    skill.outputs = record.outputs
    skill.owner_team = record.owner_team
    skill.version = record.version
    skill.last_updated = record.last_updated
    skill.tags = record.tags
    skill.path = record.path
    skill.content = record.content

    db.session.commit()
    _update_fts(skill)

    return skill


def _update_fts(skill: Skill) -> None:
    db.session.execute(
        text(
            "INSERT OR REPLACE INTO skills_fts(rowid, skill_id, skill_name, description, content, tags) "
            "VALUES ((SELECT id FROM skills WHERE skill_id = :skill_id), :skill_id, :skill_name, :description, :content, :tags)"
        ),
        {
            "skill_id": skill.skill_id,
            "skill_name": skill.skill_name,
            "description": skill.description,
            "content": skill.content,
            "tags": skill.tags,
        },
    )
    db.session.commit()


def index_skills(base_dir: Path) -> List[Skill]:
    skills = []
    for skill_dir in discover_skill_dirs(base_dir):
        record = parse_skill_dir(skill_dir)
        if record is None:
            continue
        skills.append(upsert_skill(record))
    return skills
