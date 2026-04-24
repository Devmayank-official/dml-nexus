-- name: fix_workflow_stats
-- description: Add missing last_run column to workflows table
-- version: 0007

-- Add last_run column to workflows table if it doesn't exist
-- SQLite doesn't support IF NOT EXISTS in ALTER TABLE, but we can safely add it if we know it's missing
ALTER TABLE workflows ADD COLUMN last_run TEXT;
