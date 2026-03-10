-- name: audit_retention_policy
-- description: Add audit log retention policy tracking and enforcement
-- version: 0006

-- Audit log files tracking table
-- Tracks all audit log files for retention management
CREATE TABLE IF NOT EXISTS audit_log_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT NOT NULL UNIQUE,
    file_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    rotated_at TEXT,
    deleted_at TEXT,
    status TEXT NOT NULL DEFAULT 'active',  -- active, archived, deleted
    checksum TEXT  -- SHA-256 for integrity verification
);

-- Retention policy configuration table
CREATE TABLE IF NOT EXISTS retention_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_name TEXT NOT NULL UNIQUE,
    description TEXT,
    max_files INTEGER NOT NULL DEFAULT 10,
    max_size_mb INTEGER NOT NULL DEFAULT 10,
    retention_days INTEGER NOT NULL DEFAULT 90,
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Insert default retention policy for audit logs
INSERT OR IGNORE INTO retention_policies (
    policy_name, description, max_files, max_size_mb, retention_days,
    created_at, updated_at
) VALUES (
    'audit_logs',
    'Audit log retention policy: 10 files, 10MB each, 90 days retention',
    10,
    10,
    90,
    datetime('now'),
    datetime('now')
);

-- Audit log access tracking (for compliance)
CREATE TABLE IF NOT EXISTS audit_log_access (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    log_file_id INTEGER,
    accessed_at TEXT NOT NULL,
    accessed_by TEXT,
    access_reason TEXT,
    FOREIGN KEY (log_file_id) REFERENCES audit_log_files(id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_audit_log_files_status ON audit_log_files(status);
CREATE INDEX IF NOT EXISTS idx_audit_log_files_created_at ON audit_log_files(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_log_access_log_file_id ON audit_log_access(log_file_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_access_accessed_at ON audit_log_access(accessed_at);

