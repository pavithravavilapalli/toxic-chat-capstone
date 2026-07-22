-- schema.sql — annotated DDL for the `users` and `messages` tables.
-- This mirrors what SQLAlchemy creates automatically from backend/app/models.py
-- on first run. Kept here as documentation for the Phase 1 design review.

CREATE TABLE users (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  username       TEXT UNIQUE NOT NULL,
  warning_count  INTEGER NOT NULL DEFAULT 0,
  is_banned      BOOLEAN NOT NULL DEFAULT 0,
  created_at     DATETIME NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE messages (
  id                 INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id            INTEGER NOT NULL REFERENCES users(id),
  message_text       TEXT NOT NULL,
  is_toxic           BOOLEAN NOT NULL,
  toxicity_category  TEXT,                 -- 'toxic' / 'none' (binary model);
                                            -- extend to insult/threat/obscene/
                                            -- identity_hate if you train multi-label
  confidence_score   REAL NOT NULL,        -- model's probability for the predicted class
  created_at         DATETIME NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_messages_user_id  ON messages(user_id);
CREATE INDEX idx_messages_is_toxic ON messages(is_toxic);
CREATE INDEX idx_messages_created  ON messages(created_at);

-- Design notes:
-- - warning_count and is_banned live on `users`, not derived at query time,
--   because moderation decisions (ban a user) need to be fast and consistent
--   even as the messages table grows into the millions.
-- - toxicity_category is nullable/free-text rather than a CHECK-constrained
--   enum, since it's expected to grow (binary -> multi-label) without a
--   migration once you train a richer model.
