from pathlib import Path
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from sqlalchemy import desc, func

from .db import db
from .indexer import index_skills, refresh_github_metadata
from .models import Skill

bp = Blueprint("main", __name__)


@bp.route("/")
def catalog():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 16, type=int)
    per_page = max(1, min(per_page, 100))

    base_query = Skill.query.order_by(
        desc(func.coalesce(Skill.github_stars, 0)),
        Skill.skill_name,
    )
    total = Skill.query.count()
    skills = (
        base_query.offset((page - 1) * per_page).limit(per_page).all()
        if total
        else []
    )
    internal_count = Skill.query.filter(Skill.is_internal.is_(True)).count()
    external_count = total - internal_count
    recent_count = (
        Skill.query.filter(
            Skill.last_updated.isnot(None),
            Skill.last_updated != "",
        ).count()
    )
    category_counts = dict(
        db.session.query(Skill.category, func.count(Skill.id))
        .group_by(Skill.category)
        .all()
    )
    top_categories = sorted(
        category_counts.items(), key=lambda item: item[1], reverse=True
    )
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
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
            "SELECT skills.* FROM skills_fts JOIN skills ON skills_fts.rowid = skills.id "
            "WHERE skills_fts MATCH :query ORDER BY rank",
            {"query": query},
        )
        skills = [Skill(**dict(row._mapping)) for row in rows.fetchall()]
    return render_template("search.html", skills=skills, query=query)


@bp.route("/submit", methods=["GET", "POST"])
def submit_skill():
    if request.method == "POST":
        # For now, just flash a message. In real implementation, handle form submission.
        flash(
            "Skill submission is under development. Please submit via GitHub PR.",
            "info",
        )
        return redirect(url_for("main.catalog"))
    return render_template("submit_skill.html")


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
