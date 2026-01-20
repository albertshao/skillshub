from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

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
    examples: str
    is_internal: bool
    github_url: str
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
    example = skill_dir / "examples" / "example.md"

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
    examples = _read_text(example)

    # Determine if internal or external based on repo info or default
    repo_info = data.get("repo", {})
    github_url = repo_info.get("url", "") if isinstance(repo_info, dict) else ""
    is_internal = (
        repo_info.get("internal", True) if isinstance(repo_info, dict) else True
    )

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
        examples=examples,
        is_internal=is_internal,
        github_url=github_url,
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
    skill.examples = record.examples
    skill.is_internal = record.is_internal
    skill.github_url = record.github_url

    db.session.commit()
    _update_fts(skill)

    return skill


def _update_fts(skill: Skill) -> None:
    db.session.execute(
        text(
            "INSERT OR REPLACE INTO skills_fts(rowid, skill_id, skill_name, description, content, tags, examples, github_url) "
            "VALUES ((SELECT id FROM skills WHERE skill_id = :skill_id), :skill_id, :skill_name, :description, :content, :tags, :examples, :github_url)"
        ),
        {
            "skill_id": skill.skill_id,
            "skill_name": skill.skill_name,
            "description": skill.description,
            "content": skill.content,
            "tags": skill.tags,
            "examples": skill.examples,
            "github_url": skill.github_url,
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


def refresh_github_metadata(skills: List[Skill]) -> None:
    repo_map = {}
    for skill in skills:
        repo = _extract_github_repo(skill.github_url or "")
        if not repo:
            continue
        repo_map.setdefault(repo, []).append(skill)

    if not repo_map:
        return

    token = os.environ.get("GITHUB_TOKEN")
    refresh_hours = int(os.environ.get("GITHUB_REFRESH_HOURS", "6"))
    now = datetime.utcnow()

    for repo, repo_skills in repo_map.items():
        if not _repo_needs_refresh(repo_skills, now, refresh_hours):
            continue

        info = _fetch_github_repo_info(repo, token)
        if not info:
            continue

        for skill in repo_skills:
            skill.github_stars = info.get("stars")
            skill.github_forks = info.get("forks")
            skill.github_updated_at = info.get("updated_at")
            skill.github_last_sync = now.isoformat()
        db.session.commit()


def _repo_needs_refresh(skills: List[Skill], now: datetime, refresh_hours: int) -> bool:
    threshold = now - timedelta(hours=refresh_hours)
    for skill in skills:
        last_sync = skill.github_last_sync
        if not last_sync:
            return True
        try:
            last_sync_dt = datetime.fromisoformat(last_sync)
        except ValueError:
            return True
        if last_sync_dt < threshold:
            return True
    return False


def _extract_github_repo(url: str) -> Optional[str]:
    if not url:
        return None
    parsed = urlparse(url)
    if parsed.netloc not in {"github.com", "www.github.com"}:
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        return None
    repo = parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    return f"{parts[0]}/{repo}"


def _fetch_github_repo_info(repo: str, token: Optional[str]) -> Optional[dict]:
    api_url = f"https://api.github.com/repos/{repo}"
    headers = {"User-Agent": "skillshub"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(api_url, headers=headers)
    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError):
        return None

    return {
        "stars": data.get("stargazers_count"),
        "forks": data.get("forks_count"),
        "updated_at": data.get("updated_at"),
    }
