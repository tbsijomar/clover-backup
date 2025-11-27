-- Migration: Add user_invitations table
-- Description: Creates table to manage user invitations with solution types
-- Created: 2025-11-22

-- Create solution_type enum
CREATE TYPE solution_type AS ENUM ('SAP B1', 'PN Lotus', 'PN V12', 'PN V10');

-- Create invitation_status enum
CREATE TYPE invitation_status AS ENUM ('pending', 'accepted', 'expired', 'cancelled');

-- Create user_invitations table
CREATE TABLE IF NOT EXISTS user_invitations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    inviter_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    invitee_email VARCHAR(255) NOT NULL,
    invitee_name VARCHAR(255),
    solution_type solution_type NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'fc',
    status invitation_status NOT NULL DEFAULT 'pending',
    invitation_token VARCHAR(255) NOT NULL UNIQUE,
    temp_password_hash VARCHAR(255),  -- For admin users only
    expires_at TIMESTAMP NOT NULL,
    accepted_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_active_invitation UNIQUE (invitee_email, status)
);

-- Create indexes
CREATE INDEX idx_user_invitations_inviter ON user_invitations(inviter_id);
CREATE INDEX idx_user_invitations_email ON user_invitations(invitee_email);
CREATE INDEX idx_user_invitations_status ON user_invitations(status);
CREATE INDEX idx_user_invitations_token ON user_invitations(invitation_token);
CREATE INDEX idx_user_invitations_expires ON user_invitations(expires_at);

-- Add invited_by column to users table
ALTER TABLE users ADD COLUMN IF NOT EXISTS invited_by UUID REFERENCES users(id) ON DELETE SET NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS solution_type solution_type;

-- Create index for invited_by
CREATE INDEX IF NOT EXISTS idx_users_invited_by ON users(invited_by);

-- Add trigger to update updated_at
CREATE OR REPLACE FUNCTION update_user_invitations_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_user_invitations_updated_at
    BEFORE UPDATE ON user_invitations
    FOR EACH ROW
    EXECUTE FUNCTION update_user_invitations_updated_at();

COMMENT ON TABLE user_invitations IS 'Stores user invitation records with solution type assignments';
COMMENT ON COLUMN user_invitations.inviter_id IS 'Admin user who sent the invitation';
COMMENT ON COLUMN user_invitations.solution_type IS 'Solution the invitee will have access to (SAP B1, PN Lotus, PN V12, PN V10)';
COMMENT ON COLUMN user_invitations.invitation_token IS 'Unique token for accepting invitation';
COMMENT ON COLUMN users.invited_by IS 'Admin user who invited this user';
COMMENT ON COLUMN users.solution_type IS 'Solution assigned to user (SAP B1, PN Lotus, PN V12, PN V10)';
