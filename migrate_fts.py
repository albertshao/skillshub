#!/usr/bin/env python3
"""
Migration script to recreate the skills_fts table with the github_url column.
"""
import os
import sqlite3
from pathlib import Path

def migrate_fts():
    """Drop and recreate the FTS table with the new schema."""
    # Determine database path
    base_dir = Path(__file__).resolve().parent
    data_dir = Path(os.environ.get("SKILLSHUB_DATA_DIR", base_dir / "data"))
    db_path = Path(os.environ.get("SKILLSHUB_DB_PATH", data_dir / "skillshub.db"))

    if not db_path.exists():
        print(f"Database not found at {db_path}")
        return

    print(f"Migrating database at {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Drop the existing FTS table
        print("Dropping existing skills_fts table...")
        cursor.execute("DROP TABLE IF EXISTS skills_fts;")

        # Recreate with the new schema including github_url
        print("Creating new skills_fts table with github_url column...")
        cursor.execute(
            "CREATE VIRTUAL TABLE skills_fts USING fts5(skill_id, skill_name, description, content, tags, examples, github_url);"
        )

        # Repopulate the FTS table from existing skills
        print("Repopulating FTS table from existing skills...")
        cursor.execute(
            """
            INSERT INTO skills_fts(rowid, skill_id, skill_name, description, content, tags, examples, github_url)
            SELECT id, skill_id, skill_name, description, content, tags, examples, COALESCE(github_url, '')
            FROM skills;
            """
        )

        conn.commit()
        print("Migration completed successfully!")
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_fts()
