"""Add provenance, assessment coverage, finding metadata, guideline versioning,
and capability/retention columns.

Revision ID: 0002_provenance_coverage_retention
Revises: 0001_baseline
Create Date: 2026-12-31
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_provenance_coverage_retention"
down_revision: Union[str, None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("analyses", recreate="always") as batch:
        batch.alter_column("score", existing_type=sa.Integer(), nullable=True)
        batch.add_column(sa.Column("requested_provider", sa.String(), nullable=True))
        batch.add_column(sa.Column("actual_provider", sa.String(), nullable=True))
        batch.add_column(sa.Column("model_name", sa.String(), nullable=True))
        batch.add_column(
            sa.Column("fallback_flag", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch.add_column(sa.Column("fallback_reason", sa.String(), nullable=True))
        batch.add_column(
            sa.Column("analysis_status", sa.String(), nullable=False, server_default="completed")
        )
        batch.add_column(sa.Column("provider_latency_ms", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("token_usage_json", sa.Text(), nullable=True))
        batch.add_column(sa.Column("coverage_percent", sa.Float(), nullable=True))
        batch.add_column(
            sa.Column("assessed_checks", sa.Integer(), nullable=False, server_default="0")
        )
        batch.add_column(
            sa.Column("total_checks", sa.Integer(), nullable=False, server_default="12")
        )
        batch.add_column(sa.Column("checks_json", sa.Text(), nullable=True))
        batch.add_column(sa.Column("capability_token_hash", sa.String(), nullable=True))
        batch.add_column(sa.Column("expires_at", sa.DateTime(), nullable=True))
        batch.create_index("ix_analyses_capability_token_hash", ["capability_token_hash"])
        batch.create_index("ix_analyses_expires_at", ["expires_at"])

    with op.batch_alter_table("barriers", recreate="always") as batch:
        batch.add_column(sa.Column("finding_id", sa.String(), nullable=True))
        batch.add_column(sa.Column("check_id", sa.String(), nullable=True))
        batch.add_column(sa.Column("location", sa.String(), nullable=True))
        batch.add_column(sa.Column("detection_method", sa.String(), nullable=True))
        batch.add_column(sa.Column("evidence_strength", sa.String(), nullable=True))
        batch.add_column(
            sa.Column("assessment_status", sa.String(), nullable=False, server_default="inferred")
        )
        batch.add_column(sa.Column("guideline_references_json", sa.Text(), nullable=True))

    with op.batch_alter_table("guidelines", recreate="always") as batch:
        batch.add_column(sa.Column("key", sa.String(), nullable=True))
        batch.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        batch.add_column(
            sa.Column(
                "guidance_type", sa.String(), nullable=False, server_default="samanta_guidance"
            )
        )
        batch.create_unique_constraint("uq_guidelines_key", ["key"])


def downgrade() -> None:
    with op.batch_alter_table("guidelines", recreate="always") as batch:
        batch.drop_constraint("uq_guidelines_key", type_="unique")
        batch.drop_column("guidance_type")
        batch.drop_column("version")
        batch.drop_column("key")

    with op.batch_alter_table("barriers", recreate="always") as batch:
        batch.drop_column("guideline_references_json")
        batch.drop_column("assessment_status")
        batch.drop_column("evidence_strength")
        batch.drop_column("detection_method")
        batch.drop_column("location")
        batch.drop_column("check_id")
        batch.drop_column("finding_id")

    with op.batch_alter_table("analyses", recreate="always") as batch:
        batch.drop_index("ix_analyses_expires_at")
        batch.drop_index("ix_analyses_capability_token_hash")
        batch.drop_column("expires_at")
        batch.drop_column("capability_token_hash")
        batch.drop_column("checks_json")
        batch.drop_column("total_checks")
        batch.drop_column("assessed_checks")
        batch.drop_column("coverage_percent")
        batch.drop_column("token_usage_json")
        batch.drop_column("provider_latency_ms")
        batch.drop_column("analysis_status")
        batch.drop_column("fallback_reason")
        batch.drop_column("fallback_flag")
        batch.drop_column("model_name")
        batch.drop_column("actual_provider")
        batch.drop_column("requested_provider")
        batch.alter_column("score", existing_type=sa.Integer(), nullable=False)
