from pathlib import Path
import re
from datetime import date
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
import yaml

from sqlalchemy import desc, func, text

from .db import db
from .indexer import (
    index_skills,
    parse_skill_dir,
    refresh_github_metadata,
    upsert_skill,
)
from .models import Skill

bp = Blueprint("main", __name__)
LABEL_FILTERS = {
    "script-backed": "Script-Backed",
    "mcp-integrated": "MCP-Integrated",
}


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _detect_sdlc_phase(text: str) -> str | None:
    phase_keywords = [
        ("Planning", ["plan", "planning", "roadmap", "discovery"]),
        ("Requirements", ["requirement", "requirements", "spec", "specification"]),
        ("Design", ["design", "architecture", "ux", "ui"]),
        ("Development", ["development", "develop", "implementation", "build", "code"]),
        ("Testing", ["test", "testing", "qa", "quality assurance", "validation"]),
        ("Deployment", ["deploy", "deployment", "release", "rollout", "ci/cd"]),
        ("Maintenance", ["maintenance", "monitor", "support", "operate", "operations"]),
    ]
    for phase, keywords in phase_keywords:
        if _contains_any(text, keywords):
            return phase
    return None


def skill_labels(skill: Skill) -> list[dict[str, str]]:
    searchable = " ".join(
        str(value or "").lower()
        for value in (
            skill.skill_id,
            skill.skill_name,
            skill.description,
            skill.tags,
            skill.inputs,
            skill.outputs,
        )
    )

    labels: list[dict[str, str]] = []

    if _contains_any(searchable, ["script", "shell", "bash", "powershell", "cli"]):
        labels.append({"text": "Script-Backed", "kind": "feature"})

    if _contains_any(searchable, ["mcp", "model context protocol"]):
        labels.append({"text": "MCP-Integrated", "kind": "integration"})

    sdlc_phase = _detect_sdlc_phase(searchable)
    if sdlc_phase:
        labels.append({"text": f"SDLC {sdlc_phase}", "kind": "phase"})

    labels.append(
        {"text": "Internal", "kind": "scope-internal"}
        if skill.is_internal
        else {"text": "External", "kind": "scope-external"}
    )

    return labels


def _skill_has_label(skill: Skill, label_key: str) -> bool:
    label_text = LABEL_FILTERS.get(label_key)
    if not label_text:
        return False
    return any(label["text"] == label_text for label in skill_labels(skill))


def catalog_url(
    page: int | None = None,
    per_page: int | None = None,
    label: str = "",
    category: str = "",
) -> str:
    params: dict[str, str | int] = {}
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page
    if label:
        params["label"] = label
    if category:
        params["category"] = category
    return url_for("main.catalog", **params)


def _normalize_skill_id(raw_value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", raw_value.lower()).strip("_")
    return normalized


def _parse_tags(raw_value: str) -> list[str]:
    return [tag.strip() for tag in raw_value.split(",") if tag.strip()]


@bp.app_context_processor
def inject_skill_helpers():
    return {"skill_labels": skill_labels, "catalog_url": catalog_url}


@bp.route("/")
def catalog():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 16, type=int)
    active_label = request.args.get("label", "", type=str).strip().lower()
    active_category = request.args.get("category", "", type=str).strip()
    if active_label not in LABEL_FILTERS:
        active_label = ""
    per_page = max(1, min(per_page, 100))

    all_skills = Skill.query.order_by(
        desc(func.coalesce(Skill.github_stars, 0)),
        Skill.skill_name,
    ).all()

    label_filtered_skills = (
        [skill for skill in all_skills if _skill_has_label(skill, active_label)]
        if active_label
        else all_skills
    )

    label_filters = [
        {
            "key": key,
            "name": name,            
            "count": sum(1 for skill in label_filtered_skills if _skill_has_label(skill, key)),
        }
        for key, name in LABEL_FILTERS.items()
    ]

    available_categories = {skill.category for skill in label_filtered_skills}
    if active_category and active_category not in available_categories:
        active_category = ""

    filtered_skills = (
        [skill for skill in label_filtered_skills if skill.category == active_category]
        if active_category
        else label_filtered_skills
    )

    total = len(filtered_skills)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    skills = filtered_skills[start_index:end_index]

    internal_count = sum(1 for skill in filtered_skills if skill.is_internal)
    external_count = total - internal_count
    recent_count = sum(
        1
        for skill in filtered_skills
        if skill.last_updated is not None and skill.last_updated != ""
    )
    category_counts = dict(
        (
            (
                category,
                sum(1 for skill in label_filtered_skills if skill.category == category),
            )
            for category in {skill.category for skill in label_filtered_skills}
        )
    )
    top_categories = sorted(
        category_counts.items(), key=lambda item: item[1], reverse=True
    )
    start = (page - 1) * per_page + 1 if total else 0
    end = min(page * per_page, total)
    stats = {
        "total": total,
        "internal": internal_count,
        "external": external_count,
        "downloads": recent_count,
    }
    return render_template(
        "catalog.html",
        skills=skills,
        stats=stats,
        top_categories=top_categories,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        label_filters=label_filters,
        active_label=active_label,
        active_category=active_category,
        start=start,
        end=end,
    )


@bp.route("/skills/<skill_id>")
def skill_detail(skill_id):
    skill = Skill.query.filter_by(skill_id=skill_id).first_or_404()
    return render_template("skill_detail.html", skill=skill)


@bp.route("/categories/<category>")
def category_view(category):
    skills = Skill.query.filter_by(category=category).order_by(Skill.skill_name).all()
    return render_template("category.html", skills=skills, category=category)


@bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    skills = []
    if query:
        rows = db.session.execute(
            text(
                "SELECT skills.* FROM skills_fts JOIN skills ON skills_fts.rowid = skills.id "
                "WHERE skills_fts MATCH :query ORDER BY rank"
            ),
            {"query": query},
        )
        skills = [Skill(**dict(row._mapping)) for row in rows.fetchall()]
    return render_template("search.html", skills=skills, query=query)


@bp.route("/submit", methods=["GET", "POST"])
def submit_skill():
    form_data = {
        "skill_name": "",
        "skill_id": "",
        "category": "Technology",
        "status": "Production",
        "description": "",
        "tags": "",
        "owner_team": "Skills Lab",
        "github_url": "",
        "version": "1.0.0",
        "last_updated": date.today().isoformat(),
        "is_internal": True,
        "readme": "",
    }
    error_message = ""

    if request.method == "POST":
        form_data = {
            "skill_name": request.form.get("skill_name", "").strip(),
            "skill_id": request.form.get("skill_id", "").strip(),
            "category": request.form.get("category", "").strip() or "Technology",
            "status": request.form.get("status", "").strip() or "Production",
            "description": request.form.get("description", "").strip(),
            "tags": request.form.get("tags", "").strip(),
            "owner_team": request.form.get("owner_team", "").strip() or "Skills Lab",
            "github_url": request.form.get("github_url", "").strip(),
            "version": request.form.get("version", "").strip() or "1.0.0",
            "last_updated": request.form.get("last_updated", "").strip()
            or date.today().isoformat(),
            "is_internal": request.form.get("is_internal") == "on",
            "readme": request.form.get("readme", "").strip(),
        }

        normalized_skill_id = _normalize_skill_id(
            form_data["skill_id"] or form_data["skill_name"]
        )
        if not normalized_skill_id:
            error_message = "Skill ID is required."
        elif not form_data["skill_name"]:
            error_message = "Skill Name is required."
        elif not form_data["description"]:
            error_message = "Description is required."
        else:
            base_dir = Path(current_app.config["SKILLS_DIR"])
            skill_dir = base_dir / normalized_skill_id.replace("_", "-")
            skill_yaml = skill_dir / "skill.yaml"
            readme_file = skill_dir / "README.md"

            if skill_dir.exists():
                error_message = (
                    f'Skill folder "{skill_dir.name}" already exists. '
                    "Use a different Skill ID."
                )
            else:
                skill_dir.mkdir(parents=True, exist_ok=False)
                tags = _parse_tags(form_data["tags"])
                skill_payload = {
                    "skill_name": form_data["skill_name"],
                    "skill_id": normalized_skill_id,
                    "category": form_data["category"],
                    "status": form_data["status"],
                    "description": form_data["description"],
                    "inputs": ["Task request"],
                    "outputs": ["Completed output"],
                    "tags": tags,
                    "owner": {"team": form_data["owner_team"]},
                    "repo": {
                        "url": form_data["github_url"],
                        "internal": form_data["is_internal"],
                    },
                    "version": form_data["version"],
                    "last_updated": form_data["last_updated"],
                }
                skill_yaml.write_text(
                    yaml.safe_dump(
                        skill_payload, sort_keys=False, allow_unicode=True
                    ),
                    encoding="utf-8",
                )
                readme_content = (
                    form_data["readme"]
                    or f"# {form_data['skill_name']}\n\n{form_data['description']}\n"
                )
                readme_file.write_text(readme_content.strip() + "\n", encoding="utf-8")

                record = parse_skill_dir(skill_dir)
                if record is None:
                    error_message = (
                        "Skill was created on disk but could not be indexed. "
                        "Please check skill.yaml and README.md."
                    )
                else:
                    upsert_skill(record)
                    flash("Skill added successfully.", "success")
                    return redirect(
                        url_for("main.skill_detail", skill_id=normalized_skill_id)
                    )

    return render_template(
        "submit_skill.html",
        form_data=form_data,
        error_message=error_message,
    )


@bp.route("/admin/sync", methods=["POST"])
def admin_sync():
    base_dir = Path(current_app.config["SKILLS_DIR"])
    skills = index_skills(base_dir)
    refresh_github_metadata(skills)
    flash("Skills synced successfully.", "success")
    return redirect(url_for("main.catalog"))


@bp.route("/admin/health")
def admin_health():
    total = Skill.query.count()
    return {
        "skills": total,
    }
