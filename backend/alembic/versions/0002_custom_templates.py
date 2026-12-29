"""Add custom_templates table for uploaded resume template formats.

Revision ID: 0002_custom_templates
Revises: 0001_initial_schema
Create Date: 2026-12-28
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0002_custom_templates"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "custom_templates",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=False),
        sa.Column("source_type", sa.String(length=16), nullable=False),
        sa.Column("section_order_json", sa.Text(), nullable=False),
        sa.Column("section_labels_json", sa.Text(), nullable=False),
        sa.Column("header_alignment", sa.String(length=16), nullable=False),
        sa.Column("font_family", sa.String(length=16), nullable=False),
        sa.Column("accent_color", sa.String(length=16), nullable=False),
        sa.Column("detected_headings_json", sa.Text(), nullable=False),
        sa.Column("raw_preview_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("resumes") as batch_op:
        batch_op.alter_column(
            "template",
            existing_type=sa.String(length=50),
            type_=sa.String(length=80),
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("resumes") as batch_op:
        batch_op.alter_column(
            "template",
            existing_type=sa.String(length=80),
            type_=sa.String(length=50),
            existing_nullable=False,
        )
    op.drop_table("custom_templates")
