-- name: workflow_versioning_and_history
-- description: Add workflow versioning and enhanced execution history tracking
-- version: 0005

-- Workflow versions table (tracks workflow definition changes)
CREATE TABLE IF NOT EXISTS workflow_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow_id INTEGER NOT NULL,
    version TEXT NOT NULL,
    description TEXT DEFAULT '',
    content TEXT NOT NULL DEFAULT '{}',
    variables TEXT DEFAULT '{}',
    env TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    created_by TEXT DEFAULT 'system',
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);

-- Add version column to workflows table
ALTER TABLE workflows ADD COLUMN version TEXT DEFAULT '1.0.0';

-- Enhanced workflow executions table with more details
CREATE TABLE IF NOT EXISTS workflow_executions_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow_id INTEGER NOT NULL,
    workflow_name TEXT NOT NULL,
    workflow_version TEXT DEFAULT '1.0.0',
    status TEXT NOT NULL DEFAULT 'pending',
    trigger TEXT DEFAULT 'manual',
    triggered_by TEXT DEFAULT 'system',
    started_at TEXT,
    completed_at TEXT,
    duration_ms REAL DEFAULT 0,
    error TEXT,
    steps_total INTEGER DEFAULT 0,
    steps_completed INTEGER DEFAULT 0,
    steps_failed INTEGER DEFAULT 0,
    steps_skipped INTEGER DEFAULT 0,
    global_timeout INTEGER,
    parallel_limit INTEGER DEFAULT 3,
    metadata TEXT DEFAULT '{}',
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);

-- Step execution details table
CREATE TABLE IF NOT EXISTS workflow_step_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER NOT NULL,
    step_name TEXT NOT NULL,
    step_command TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    exit_code INTEGER,
    output TEXT,
    error TEXT,
    started_at TEXT,
    completed_at TEXT,
    duration_ms REAL DEFAULT 0,
    retries INTEGER DEFAULT 0,
    condition TEXT,
    skipped_reason TEXT,
    metadata TEXT DEFAULT '{}',
    FOREIGN KEY (execution_id) REFERENCES workflow_executions_enhanced(id) ON DELETE CASCADE
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_workflow_versions_workflow_id ON workflow_versions(workflow_id);
CREATE INDEX IF NOT EXISTS idx_workflow_versions_created_at ON workflow_versions(created_at);
CREATE INDEX IF NOT EXISTS idx_workflow_executions_enhanced_workflow_id ON workflow_executions_enhanced(workflow_id);
CREATE INDEX IF NOT EXISTS idx_workflow_executions_enhanced_status ON workflow_executions_enhanced(status);
CREATE INDEX IF NOT EXISTS idx_workflow_executions_enhanced_started_at ON workflow_executions_enhanced(started_at);
CREATE INDEX IF NOT EXISTS idx_workflow_step_executions_execution_id ON workflow_step_executions(execution_id);
CREATE INDEX IF NOT EXISTS idx_workflow_step_executions_step_name ON workflow_step_executions(step_name);

-- Migrate existing workflow_executions data
INSERT OR IGNORE INTO workflow_executions_enhanced (
    id, workflow_id, workflow_name, status, started_at, completed_at,
    duration_ms, error, metadata
)
SELECT 
    id, workflow_id, workflow_name, status, started_at, completed_at,
    duration_ms, error, metadata
FROM workflow_executions;

-- Add execution history to workflows table
ALTER TABLE workflows ADD COLUMN last_execution_id INTEGER;
ALTER TABLE workflows ADD COLUMN total_executions INTEGER DEFAULT 0;
ALTER TABLE workflows ADD COLUMN successful_executions INTEGER DEFAULT 0;
ALTER TABLE workflows ADD COLUMN failed_executions INTEGER DEFAULT 0;

-- Update workflows table version
UPDATE workflows SET version = '1.0.0' WHERE version IS NULL;
