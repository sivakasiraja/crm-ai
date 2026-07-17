"""One-off cleanup script for interactions JSONB fields.

Fixes existing rows where JSONB columns were previously persisted with the
literal string value "null" instead of SQL NULL.

Usage:
  python -m backend.scripts.cleanup_interactions_null_jsonb

Environment:
  Requires DATABASE_URL to be set (same as the app).
"""

from __future__ import annotations

from sqlalchemy import text

from app.database import get_db


def main() -> None:
    target_ids = [4, 6, 7, 8, 9, 10]

    # IMPORTANT: JSONB text comparisons vary depending on whether the DB value
    # is the string "null", or JSON null, etc. We do a diagnostic SELECT first.
    with next(get_db()) as db:
        rows = db.execute(
            text(
                """
                SELECT id,
                       attendees,
                       attendees::text AS attendees_text,
                       topics,
                       topics::text AS topics_text,
                       materials_shared,
                       materials_shared::text AS materials_shared_text
                FROM interactions
                WHERE id = ANY(:ids)
                """
            ),
            {"ids": target_ids},
        ).fetchall()

        print("[cleanup] Before:")
        for r in rows:
            print(dict(r._mapping))

        # Update only the literal JSONB string value "null".
        # For JSONB strings, attendees::text typically equals '"null"'.
        db.execute(
            text(
                """
                UPDATE interactions
                SET attendees = NULL
                WHERE id = ANY(:ids)
                  AND attendees::text = '"null"'
                """
            ),
            {"ids": target_ids},
        )

        db.execute(
            text(
                """
                UPDATE interactions
                SET topics = NULL
                WHERE id = ANY(:ids)
                  AND topics::text = '"null"'
                """
            ),
            {"ids": target_ids},
        )

        db.execute(
            text(
                """
                UPDATE interactions
                SET materials_shared = NULL
                WHERE id = ANY(:ids)
                  AND materials_shared::text = '"null"'
                """
            ),
            {"ids": target_ids},
        )

        db.commit()

        rows_after = db.execute(
            text(
                """
                SELECT id,
                       attendees,
                       attendees::text AS attendees_text,
                       topics,
                       topics::text AS topics_text,
                       materials_shared,
                       materials_shared::text AS materials_shared_text
                FROM interactions
                WHERE id = ANY(:ids)
                ORDER BY id
                """
            )
        ).fetchall()

        print("[cleanup] After:")
        for r in rows_after:
            print(dict(r._mapping))


if __name__ == "__main__":
    main()

