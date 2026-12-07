-- Additive migration. Never run during a scraper refresh or static build.
CREATE TABLE IF NOT EXISTS waitlist (
 email TEXT PRIMARY KEY NOT NULL,
 interests TEXT NOT NULL,
 consent_version TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
