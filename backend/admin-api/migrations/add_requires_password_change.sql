-- Migration: Add requires_password_change column to users table
-- Date: 2025-11-17
-- Description: Adds a flag to track whether users need to change their password on next login

-- Add requires_password_change column
ALTER TABLE users
ADD COLUMN IF NOT EXISTS requires_password_change BOOLEAN NOT NULL DEFAULT FALSE;

-- Add comment
COMMENT ON COLUMN users.requires_password_change IS 'Flag indicating if user must change password on next login (e.g., after invitation)';

-- Update existing pending users to require password change
UPDATE users
SET requires_password_change = TRUE
WHERE status = 'pending' AND password_hash IS NOT NULL;
