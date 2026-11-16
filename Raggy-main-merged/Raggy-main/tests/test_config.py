from app.core.config import Settings


def test_supabase_url_is_rewritten_for_psycopg():
    s = Settings(DATABASE_URL="postgresql://u:p@host:5432/db")
    assert s.DATABASE_URL.startswith("postgresql+psycopg://")
    s = Settings(DATABASE_URL="postgres://u:p@host:5432/db")
    assert s.DATABASE_URL.startswith("postgresql+psycopg://")
