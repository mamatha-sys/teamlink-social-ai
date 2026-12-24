"""Foundation schema: identity, brands, content, publishing, cost, audit."""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SQL = Path(__file__).parent.parent / "sql" / "0001_foundation.sql"


def upgrade() -> None:
    # The raw driver connection accepts a script with many statements. It is the same
    # connection, so everything still runs in Alembic's transaction.
    driver = op.get_bind().connection.driver_connection
    assert driver is not None
    driver.execute(SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise NotImplementedError("Restore a backup instead of downgrading the first migration.")
