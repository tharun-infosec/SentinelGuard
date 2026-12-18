
-- SentinelGuard investigation audit history

CREATE TABLE IF NOT EXISTS investigation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    fingerprint TEXT NOT NULL,

    previous_status TEXT NOT NULL
        CHECK (
            previous_status IN (
                'new',
                'investigating',
                'resolved',
                'false_positive'
            )
        ),

    new_status TEXT NOT NULL
        CHECK (
            new_status IN (
                'new',
                'investigating',
                'resolved',
                'false_positive'
            )
        ),

    analyst TEXT NOT NULL
        CHECK (length(trim(analyst)) BETWEEN 1 AND 100),

    notes TEXT NOT NULL
        CHECK (length(trim(notes)) BETWEEN 1 AND 2000),

    changed_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    ),

    CHECK (previous_status <> new_status),

    FOREIGN KEY (fingerprint)
        REFERENCES alerts(fingerprint)
        ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_investigation_fingerprint
    ON investigation_history(fingerprint, id);
