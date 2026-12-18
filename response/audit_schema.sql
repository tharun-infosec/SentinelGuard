CREATE TABLE IF NOT EXISTS response_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    request_id TEXT NOT NULL UNIQUE,
    container_id TEXT NOT NULL,
    container_name TEXT NOT NULL,
    network_id TEXT NOT NULL,
    network_name TEXT NOT NULL,

    action TEXT NOT NULL
        CHECK (action IN ('contain', 'restore')),

    operator TEXT NOT NULL
        CHECK (length(trim(operator)) BETWEEN 1 AND 100),

    reason TEXT NOT NULL
        CHECK (length(trim(reason)) BETWEEN 1 AND 2000),

    alert_id TEXT,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN (
                'pending',
                'succeeded',
                'failed',
                'uncertain'
            )
        ),

    result TEXT,

    requested_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    ),

    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_response_container
    ON response_history(container_id);

CREATE INDEX IF NOT EXISTS idx_response_status
    ON response_history(status);

CREATE INDEX IF NOT EXISTS idx_response_requested_at
    ON response_history(requested_at);
