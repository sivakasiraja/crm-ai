from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from datetime import datetime, timezone


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "hcps",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("specialty", sa.String(length=255), nullable=True),
        sa.Column("hospital", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "interactions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("hcp_id", sa.Integer(), nullable=False),
        sa.Column("interaction_type", sa.String(length=50), nullable=False),
        sa.Column("date", sa.String(length=20), nullable=True),
        sa.Column("time", sa.String(length=20), nullable=True),
        sa.Column("attendees", sa.Text(), nullable=True),
        sa.Column("topics", sa.Text(), nullable=True),
        sa.Column("sentiment", sa.String(length=20), nullable=True),
        sa.Column("outcome", sa.Text(), nullable=True),
        sa.Column("followup", sa.Text(), nullable=True),
        sa.Column("materials_shared", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["hcp_id"], ["hcps.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "materials",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("interaction_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.ForeignKeyConstraint(["interaction_id"], ["interactions.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "samples",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("interaction_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["interaction_id"], ["interactions.id"], ondelete="CASCADE"),
    )

    op.create_table(
        "followup_suggestions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("interaction_id", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.ForeignKeyConstraint(["interaction_id"], ["interactions.id"], ondelete="CASCADE"),
    )

    # Seed data (initial examples) - materials/samples are not globally stored,
    # so we seed only HCPs and use placeholder insert targets later after interactions exist.
    hcp_rows = [
        {"name": "Dr. Ananya Rao", "specialty": "Oncology", "hospital": "City Cancer Center", "city": "Mumbai"},
        {"name": "Dr. Vikram Mehta", "specialty": "Cardiology", "hospital": "Metro Heart Institute", "city": "Delhi"},
        {"name": "Dr. Sana Qureshi", "specialty": "Neurology", "hospital": "NeuroCare Hospital", "city": "Bengaluru"},
        {"name": "Dr. Rohan Iyer", "specialty": "Endocrinology", "hospital": "Glucose Health Clinic", "city": "Chennai"},
        {"name": "Dr. Priya Nair", "specialty": "Infectious Diseases", "hospital": "Apex Infectious Unit", "city": "Hyderabad"},
    ]

    op.bulk_insert(
        sa.table(
            "hcps",
            sa.column("name", sa.String()),
            sa.column("specialty", sa.String()),
            sa.column("hospital", sa.String()),
            sa.column("city", sa.String()),
            sa.column("created_at", sa.DateTime()),
        ),
        [
            {
                **row,
                "created_at": datetime.now(timezone.utc),
            }

            for row in hcp_rows
        ],
    )


def downgrade() -> None:
    op.drop_table("followup_suggestions")
    op.drop_table("samples")
    op.drop_table("materials")
    op.drop_table("interactions")
    op.drop_table("hcps")

