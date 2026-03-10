-- name: metrics_table
-- description: Add metrics table for time-series performance data
-- version: 0003

-- Metrics table for time-series data
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    name TEXT NOT NULL,
    value REAL NOT NULL,
    tags TEXT DEFAULT '{}',
    metadata TEXT DEFAULT '{}'
);

-- Create indexes for metrics queries
CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(name);
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_name_ts ON metrics(name, timestamp);
