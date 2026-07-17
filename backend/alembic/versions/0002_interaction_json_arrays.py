from __future__ import annotations

import ast
import json
from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _try_parse_list_text(value: str) -> list[str] | None:
    """Parse legacy Text that may contain either:
    - Python literal list: "['a', 'b']" (use ast.literal_eval)
    - JSON list: "["a", "b"]"

    Returns list[str] or None if parsing fails.
    """

    if value is None:
        return None

    s = value.strip()
    if not s:
        return None

    # Attempt JSON first
    try:
        parsed = json.loads(s)
        if isinstance(parsed, list):
            out: list[str] = []
            for item in parsed:
                if item is None:
                    continue
                out.append(str(item).strip())
            return [x for x in out if x]
    except Exception:
        pass

    # Attempt python literal
    try:
        parsed = ast.literal_eval(s)
        if isinstance(parsed, list):
            out = [str(x).strip() for x in parsed if x is not None and str(x).strip()]
            return out
    except Exception:
        return None

    return None


def _legacy_to_json_array_for_attendees_topics(value: str | None) -> list[str] | None:
    if value is None:
        return None

    s = value.strip()
    if not s:
        return None

    # If it's already a list-literal or JSON array, parse it.
    parsed = _try_parse_list_text(s)
    if parsed is not None:
        return parsed

    # Fallback: if it's a non-list string, wrap into single element array.
    return [s]


def _legacy_to_json_array_for_materials_shared(value: str | None) -> list[str] | None:
    if value is None:
        return None

    s = value.strip()
    if not s:
        return None

    # If it's list-literal, parse it.
    parsed = _try_parse_list_text(s)
    if parsed is not None:
        return parsed

    # Else legacy materials_shared was a scalar like "Product X brochure".
    return [s]


def upgrade() -> None:
    bind = op.get_bind()

    # Backfill rows first (while columns are still Text)
    # Collect ids where fallback/wrapping happened.
    fallback_row_ids: list[int] = []

    # Fetch existing values
    result = bind.execute(
        sa.text(
            "SELECT id, attendees, topics, materials_shared FROM interactions"
        )
    ).fetchall()

    for row in result:
        interaction_id = row[0]
        attendees = row[1]
        topics = row[2]
        materials_shared = row[3]

        # Convert per-column
        new_attendees = _legacy_to_json_array_for_attendees_topics(attendees)
        new_topics = _legacy_to_json_array_for_attendees_topics(topics)
        new_materials_shared = _legacy_to_json_array_for_materials_shared(materials_shared)

        # Mark fallback when legacy value is non-null but could not be parsed as a list.
        # (If new_* wraps a scalar string into a single-element array.)
        def _is_wrapped(original: str | None, parsed_list: list[str] | None) -> bool:
            if original is None:
                return False
            s = original.strip()
            if not s:
                return False
            if parsed_list is None:
                return False

            # If original looks like a list-literal/JSON array, don't mark fallback.
            lowered = s.lower()
            if s.startswith('[') and s.endswith(']'):
                return False
            return True

        if _is_wrapped(attendees, new_attendees):
            fallback_row_ids.append(interaction_id)
        if _is_wrapped(topics, new_topics):
            fallback_row_ids.append(interaction_id)
        if _is_wrapped(materials_shared, new_materials_shared):
            fallback_row_ids.append(interaction_id)

        # Store JSON strings temporarily in Text columns
        bind.execute(
            sa.text(
                "UPDATE interactions SET attendees=:a, topics=:t, materials_shared=:m WHERE id=:id"
            ),
            {
                "id": interaction_id,
                "a": json.dumps(new_attendees) if new_attendees is not None else None,
                "t": json.dumps(new_topics) if new_topics is not None else None,
                "m": json.dumps(new_materials_shared) if new_materials_shared is not None else None,
            },
        )

    # Change column types to JSONB (Postgres)
    # Using batch_alter_table for compatibility.
    with op.batch_alter_table("interactions") as batch_op:
        batch_op.alter_column("attendees",
                               existing_type=sa.Text(),
                               type_=sa.dialects.postgresql.JSONB(),
                               existing_nullable=True)
        batch_op.alter_column("topics",
                               existing_type=sa.Text(),
                               type_=sa.dialects.postgresql.JSONB(),
                               existing_nullable=True)
        batch_op.alter_column("materials_shared",
                               existing_type=sa.Text(),
                               type_=sa.dialects.postgresql.JSONB(),
                               existing_nullable=True)

    # Helpful log via a dummy table row? We can't persist logs without schema changes.
    # Instead, print to alembic stdout.
    fallback_row_ids_unique = sorted(set(fallback_row_ids))
    print(f"[0002] Rows needing fallback wrapping/parsing for arrays: {fallback_row_ids_unique}")


def downgrade() -> None:
    # Downgrade back to Text columns.
    with op.batch_alter_table("interactions") as batch_op:
        batch_op.alter_column("attendees",
                               existing_type=sa.dialects.postgresql.JSONB(),
                               type_=sa.Text(),
                               existing_nullable=True)
        batch_op.alter_column("topics",
                               existing_type=sa.dialects.postgresql.JSONB(),
                               type_=sa.Text(),
                               existing_nullable=True)
        batch_op.alter_column("materials_shared",
                               existing_type=sa.dialects.postgresql.JSONB(),
                               type_=sa.Text(),
                               existing_nullable=True)

