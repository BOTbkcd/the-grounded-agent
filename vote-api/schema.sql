CREATE TABLE IF NOT EXISTS page_settings (
  page_id TEXT PRIMARY KEY,
  helpful_offset INTEGER NOT NULL DEFAULT 0
    CHECK (helpful_offset BETWEEN -1000000 AND 1000000)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS page_feedback (
  page_id TEXT NOT NULL,
  voter_hash TEXT NOT NULL,
  choice TEXT NOT NULL CHECK (choice IN ('helpful', 'not_helpful')),
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (page_id, voter_hash)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS page_feedback_by_choice
  ON page_feedback (page_id, choice);
