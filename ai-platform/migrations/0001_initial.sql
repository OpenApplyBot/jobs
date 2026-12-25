-- OpenApplyBot public job catalog.
-- Store employer-direct metadata only. Do not store raw scraper payloads or job descriptions.

CREATE TABLE IF NOT EXISTS catalog_state (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  current_snapshot_id TEXT,
  synced_at TEXT
);

INSERT OR IGNORE INTO catalog_state (id, current_snapshot_id, synced_at)
VALUES (1, NULL, NULL);

-- A composite key keeps the currently published snapshot visible while the
-- next snapshot is uploaded. The catalog pointer changes only at finalize time.
CREATE TABLE IF NOT EXISTS jobs (
  job_id TEXT NOT NULL,
  snapshot_id TEXT NOT NULL,
  title TEXT NOT NULL,
  apply_url TEXT NOT NULL,
  company TEXT NOT NULL,
  company_slug TEXT NOT NULL DEFAULT '',
  location TEXT NOT NULL DEFAULT '',
  department TEXT NOT NULL DEFAULT '',
  employment_type TEXT NOT NULL DEFAULT '',
  work_mode TEXT NOT NULL DEFAULT 'Unknown',
  experience_level TEXT NOT NULL DEFAULT 'Unknown',
  skills_json TEXT NOT NULL DEFAULT '[]',
  compensation TEXT NOT NULL DEFAULT '',
  is_internship INTEGER NOT NULL DEFAULT 0 CHECK (is_internship IN (0, 1)),
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  posted_at TEXT NOT NULL DEFAULT '',
  metadata_json TEXT NOT NULL DEFAULT '{}',
  PRIMARY KEY (job_id, snapshot_id)
);

CREATE INDEX IF NOT EXISTS jobs_snapshot_last_seen_idx
  ON jobs(snapshot_id, last_seen DESC, job_id DESC);

CREATE INDEX IF NOT EXISTS jobs_snapshot_location_idx
  ON jobs(snapshot_id, location);

CREATE INDEX IF NOT EXISTS jobs_snapshot_internship_idx
  ON jobs(snapshot_id, is_internship);

CREATE INDEX IF NOT EXISTS jobs_snapshot_work_mode_idx
  ON jobs(snapshot_id, work_mode);

CREATE INDEX IF NOT EXISTS jobs_snapshot_employment_idx
  ON jobs(snapshot_id, employment_type);

CREATE INDEX IF NOT EXISTS jobs_snapshot_level_idx
  ON jobs(snapshot_id, experience_level);

CREATE INDEX IF NOT EXISTS jobs_snapshot_company_idx
  ON jobs(snapshot_id, company);
