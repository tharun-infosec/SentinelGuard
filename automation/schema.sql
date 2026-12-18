-- SentinelGuard database schema
-- Schema version: 1

CREATE TABLE IF NOT EXISTS alerts (
    fingerprint TEXT PRIMARY KEY NOT NULL,

    alert_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    manager_name TEXT NOT NULL,

    rule_id TEXT NOT NULL,
    rule_level INTEGER NOT NULL
        CHECK (rule_level BETWEEN 0 AND 16),

    description TEXT NOT NULL,

    agent_id TEXT NOT NULL,
    agent_name TEXT NOT NULL,

    source_ip TEXT,
    destination_ip TEXT,

    decoder TEXT NOT NULL,
    location TEXT NOT NULL,

    groups_json TEXT NOT NULL
        CHECK (json_valid(groups_json)),

    mitre_ids_json TEXT NOT NULL
        CHECK (json_valid(mitre_ids_json)),

    signature_id TEXT,

    category TEXT NOT NULL,
    event_type TEXT NOT NULL,

    priority TEXT NOT NULL
        CHECK (priority IN ('P1', 'P2', 'P3', 'P4')),

    severity TEXT NOT NULL
        CHECK (
            (priority = 'P1' AND severity = 'critical')
            OR (priority = 'P2' AND severity = 'high')
            OR (priority = 'P3' AND severity = 'medium')
            OR (priority = 'P4' AND severity = 'low')
        ),

    reason TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    policy_version TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'new'
        CHECK (
            status IN (
                'new',
                'investigating',
                'resolved',
                'false_positive'
            )
        ),

    ingested_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    )
);

CREATE INDEX IF NOT EXISTS idx_alerts_timestamp
    ON alerts(timestamp);

CREATE INDEX IF NOT EXISTS idx_alerts_priority
    ON alerts(priority);

CREATE INDEX IF NOT EXISTS idx_alerts_category
    ON alerts(category);

CREATE INDEX IF NOT EXISTS idx_alerts_status
    ON alerts(status);

CREATE INDEX IF NOT EXISTS idx_alerts_agent
    ON alerts(agent_id);

CREATE INDEX IF NOT EXISTS idx_alerts_rule
    ON alerts(rule_id);

CREATE INDEX IF NOT EXISTS idx_alerts_source_ip
    ON alerts(source_ip);
