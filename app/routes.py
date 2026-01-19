from pathlib import Path

from flask import Blueprint, current_app, redirect, render_template, request, url_for
from sqlalchemy import text

from .db import db
from .indexer import index_skills
from .models import Skill

bp = Blueprint("main", __name__)


@bp.route("/")
def catalog():
    skills = Skill.query.order_by(Skill.skill_name).all()
    return render_template("catalog.html", skills=skills)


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


@bp.route("/admin/sync", methods=["POST"])
def admin_sync():
    base_dir = Path(current_app.config["SKILLS_DIR"])
    index_skills(base_dir)
    return redirect(url_for("main.catalog"))


@bp.route("/admin/health")
def admin_health():
    total = Skill.query.count()
    return {
        "skills": total,
    }
