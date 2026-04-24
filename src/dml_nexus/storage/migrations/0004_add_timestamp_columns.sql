-- name: add_timestamp_columns
-- description: Add timestamp columns to task_executions and workflow_executions for pruning
-- version: 0004

-- Add timestamp column to task_executions for time-based queries and pruning
ALTER TABLE task_executions ADD COLUMN timestamp TEXT;

-- Set default timestamp for existing records (use current time)
UPDATE task_executions SET timestamp = datetime('now') WHERE timestamp IS NULL;

-- Add timestamp column to workflow_executions for time-based queries and pruning
ALTER TABLE workflow_executions ADD COLUMN timestamp TEXT;

-- Set default timestamp for existing records (use current time)
UPDATE workflow_executions SET timestamp = datetime('now') WHERE timestamp IS NULL;

-- Create indexes for timestamp-based queries
CREATE INDEX IF NOT EXISTS idx_task_executions_timestamp ON task_executions(timestamp);
CREATE INDEX IF NOT EXISTS idx_workflow_executions_timestamp ON workflow_executions(timestamp);
