# User Invitation Feature - Setup Guide

This guide explains how to configure and use the user invitation feature in Project Clover Admin Console.

## Overview

The invitation feature allows administrators to invite new users to the admin console via email. The system:
- Generates a unique invitation token (12-hour expiration)
- Creates a secure default password
- Sends an email with login credentials and invitation link
- **Email appears to come from the inviting admin** (personalized sender)
- Uses centralized SMTP credentials for actual sending
- Requires password change on first login

## Prerequisites

1. PostgreSQL database with admin-api schema
2. SMTP server access (Gmail, Outlook, or custom SMTP)
3. Admin API running (backend)
4. Admin Console running (frontend)

## Setup Instructions

### 1. Install Dependencies

```bash
cd backend/admin-api
pip install -r requirements.txt
```

The required package `fastapi-mail>=1.4.1` is now included in requirements.txt.

### 2. Run Database Migration

Apply the migration to add the `requires_password_change` column:

```bash
# Connect to your PostgreSQL database
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover

# Run the migration
\i migrations/add_requires_password_change.sql

# Verify the column was added
\d users
```

### 3. Configure Email Service

Update your `.env` file with SMTP settings:

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your SMTP settings
nano .env
```

#### Gmail Configuration

If using Gmail, you need to create an App Password:

1. Enable 2-Factor Authentication on your Google account
2. Go to: https://myaccount.google.com/apppasswords
3. Generate a new app password for "Mail"
4. Use these settings in `.env`:

```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-16-char-app-password
MAIL_FROM=your-email@gmail.com
MAIL_FROM_NAME=Project Clover Admin
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
MAIL_USE_credentials=true
MAIL_VALIDATE_CERTS=true

INVITATION_TOKEN_EXPIRE_HOURS=12
FRONTEND_URL=http://localhost:5173
```

#### Outlook/Office 365 Configuration

```env
MAIL_SERVER=smtp.office365.com
MAIL_PORT=587
MAIL_USERNAME=your-email@outlook.com
MAIL_PASSWORD=your-password
MAIL_FROM=your-email@outlook.com
MAIL_FROM_NAME=Project Clover Admin
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
MAIL_USE_CREDENTIALS=true
MAIL_VALIDATE_CERTS=true
```

#### Custom SMTP Server

```env
MAIL_SERVER=smtp.yourserver.com
MAIL_PORT=587
MAIL_USERNAME=your-username
MAIL_PASSWORD=your-password
MAIL_FROM=noreply@yourserver.com
MAIL_FROM_NAME=Project Clover Admin
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
MAIL_USE_CREDENTIALS=true
MAIL_VALIDATE_CERTS=true
```

### 4. Restart the Admin API

```bash
# If running with uvicorn
uvicorn app.main:app --reload --port 8002

# If running as a service
sudo systemctl restart clover-admin-api
```

## Usage

### Inviting a User

1. Log in to the Admin Console as an admin
2. Navigate to **User Management** page
3. Click **Invite User** button
4. Fill in the form:
   - Email address (required)
   - Full name (optional)
   - Role (admin, developer, or fc)
5. Click **Send Invitation**

The system will:
- Create a pending user account
- Generate a secure default password
- Send an email **from your email address** with:
  - Your name and email as the sender
  - Login credentials (email + default password)
  - Invitation link (expires in 12 hours)
  - Instructions

**Note:** The email will show as coming from you (the logged-in admin), making it more personal and trustworthy. Recipients can reply directly to you if they have questions.

### Accepting an Invitation

The invited user receives an email that appears to come from you (the inviting admin) with:
1. Your name and email as the sender
2. Their login email
3. A temporary password
4. An invitation link

They should:
1. Click the invitation link in the email
2. The link activates their account
3. Login with email + temporary password
4. Change password on first login (enforced by the system)

### Password Change Flow

When a user logs in with `requires_password_change = true`:
1. User logs in successfully
2. The response includes `requires_password_change: true`
3. Frontend should redirect to password change page
4. User must set a new password before accessing the system

## API Endpoints

### POST /api/v1/users/invite

Invite a new user (admin only).

**Request:**
```json
{
  "email": "newuser@example.com",
  "full_name": "John Doe",
  "role": "admin"
}
```

**Response:**
```json
{
  "message": "Invitation sent to newuser@example.com",
  "success": true
}
```

### POST /api/v1/auth/accept-invitation

Accept an invitation and activate account.

**Query Parameters:**
- `token`: Invitation token from email

**Response:**
```json
{
  "message": "Invitation accepted successfully. You can now login with your credentials.",
  "success": true
}
```

### POST /api/v1/auth/change-password

Change password and clear `requires_password_change` flag.

**Request:**
```json
{
  "current_password": "TempPassword123!",
  "new_password": "NewSecurePassword456!"
}
```

**Response:**
```json
{
  "message": "Password changed successfully",
  "success": true
}
```

## Troubleshooting

### Email Not Sending

**Problem:** Invitation created but email not received

**Solutions:**
1. Check SMTP settings in `.env`
2. Verify credentials are correct
3. Check server logs for error messages:
   ```bash
   # If email fails, the token is logged to console
   tail -f /var/log/clover/admin-api.log
   ```
4. Test SMTP connection:
   ```python
   import smtplib
   server = smtplib.SMTP('smtp.gmail.com', 587)
   server.starttls()
   server.login('your-email@gmail.com', 'your-app-password')
   server.quit()
   ```

### Invitation Token Expired

**Problem:** User clicks link but token expired

**Solutions:**
1. Admin can resend invitation
2. Increase `INVITATION_TOKEN_EXPIRE_HOURS` in config (not recommended > 24 hours)
3. Admin can manually activate user and reset password

### Password Requirements

New passwords must meet these criteria:
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one digit

This is enforced in the `ResetPasswordRequest` and `ChangePasswordRequest` schemas.

## Security Considerations

1. **SMTP Credentials**: Store SMTP password securely, use environment variables
2. **App Passwords**: For Gmail/Outlook, use app-specific passwords, not account password
3. **Token Expiration**: 12-hour default is reasonable; don't set too long
4. **Default Password**: Auto-generated with high entropy (uppercase, lowercase, digits, special chars)
5. **Forced Password Change**: Users must change password on first login
6. **Email Transport**: Uses STARTTLS for encrypted communication
7. **Sender Spoofing Protection**: Emails use admin's address as sender but are sent via your authenticated SMTP server (legitimate "on behalf of" sending)

## Email Template Customization

To customize the invitation email:

1. Edit `backend/admin-api/app/email_service.py`
2. Modify the `html_body` and `text_body` in `send_invitation_email()`
3. Restart the API service

## Testing

### Manual Test Flow

1. Create a test email account
2. Configure SMTP in `.env`
3. Invite yourself as admin
4. Check email inbox
5. Click invitation link
6. Login with credentials from email
7. Change password
8. Verify access to admin console

### Automated Testing

```bash
cd backend/admin-api
pytest tests/test_user_invitation.py -v
```

## Database Schema

The `users` table now includes:

```sql
-- New column
requires_password_change BOOLEAN NOT NULL DEFAULT FALSE;

-- Existing columns used for invitations
reset_token VARCHAR(255);
reset_token_expires TIMESTAMP;
status VARCHAR(20); -- 'pending', 'active', 'inactive'
```

## Support

For issues or questions:
1. Check server logs
2. Verify SMTP configuration
3. Review this documentation
4. Contact system administrator

## Related Documentation

- `docs/[SRS]ProjectClover.md` - System requirements
- `backend/admin-api/README.md` - Admin API documentation
- `frontend/admin-console/README.md` - Frontend documentation
