"""Change chunks.embedding to 768 dimensions to match nomic-embed-text

The initial schema created the column as vector(1536), which matches OpenAI's
text-embedding-3-small. The active embedding model is nomic-embed-text
(Ollama), which produces 768-dimension vectors, so every chunk insert failed
with a dimension mismatch.

Revision ID: 0003
Revises: 0002
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop the old column and re-add with the correct dimension. Existing
    # embeddings cannot be resized, and chunk embeddings are regenerated on
    # document upload, so data loss here is acceptable.
    op.execute("ALTER TABLE chunks DROP COLUMN IF EXISTS embedding")
    op.execute("ALTER TABLE chunks ADD COLUMN embedding vector(768)")


def downgrade() -> None:
    op.execute("ALTER TABLE chunks DROP COLUMN IF EXISTS embedding")
    op.execute("ALTER TABLE chunks ADD COLUMN embedding vector(1536)")
