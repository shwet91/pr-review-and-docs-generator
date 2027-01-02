"""Link GitHub identities and repository installations."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("account_id", sa.String()))
    op.create_unique_constraint("uq_users_account_id", "users", ["account_id"])
    op.add_column("project_members", sa.Column("installation_id", sa.BigInteger()))
    op.create_table(
        "github_states",
        sa.Column("state", sa.String(), primary_key=True),
        sa.Column("account_id", sa.String(), nullable=False),
        sa.Column("expires", sa.BigInteger(), nullable=False),
    )


def downgrade():
    op.drop_table("github_states")
    op.drop_column("project_members", "installation_id")
    op.drop_constraint("uq_users_account_id", "users", type_="unique")
    op.drop_column("users", "account_id")
