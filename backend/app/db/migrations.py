"""
Additive, reversible schema migration utilities for Phase 30 chat attribution persistence.

Preserves all existing rows and supports isolated upgrade/rollback verification
without dropping tables or altering historical records.
"""

from __future__ import annotations

from sqlalchemy import Engine, text


def upgrade_chat_messages_attribution(engine: Engine) -> None:
    """Add nullable `mode` and `attribution_json` columns to `chat_messages` if absent."""
    with engine.connect() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(chat_messages)")).fetchall()]
        if not cols:
            return
        if "verification_json" not in cols:
            conn.execute(text("ALTER TABLE chat_messages ADD COLUMN verification_json TEXT DEFAULT ''"))
        if "mode" not in cols:
            conn.execute(text("ALTER TABLE chat_messages ADD COLUMN mode VARCHAR(32) DEFAULT 'legacy'"))
        if "attribution_json" not in cols:
            conn.execute(text("ALTER TABLE chat_messages ADD COLUMN attribution_json TEXT DEFAULT ''"))
        conn.commit()


def downgrade_chat_messages_attribution(engine: Engine) -> None:
    """Remove Phase 30 `mode` and `attribution_json` columns if present (SQLite >= 3.35)."""
    with engine.connect() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(chat_messages)")).fetchall()]
        if "attribution_json" in cols:
            conn.execute(text("ALTER TABLE chat_messages DROP COLUMN attribution_json"))
        if "mode" in cols:
            conn.execute(text("ALTER TABLE chat_messages DROP COLUMN mode"))
        conn.commit()
