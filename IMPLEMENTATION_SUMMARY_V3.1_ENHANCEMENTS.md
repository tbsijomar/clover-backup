# Implementation Summary: v3.1 Enhancements

**Version:** 3.1.0
**Date:** November 22, 2025
**Author:** Claude Code

## Overview

This document outlines the comprehensive enhancements implemented for Project Clover v3.1, including:
1. Dual invitation system (Admin vs Regular users with Lark integration)
2. Document scoping and admin ownership
3. ChromaDB metadata cleanup (removed module and version)
4. Lark P2P chat auto-account creation

---

## 1. Dual Invitation System

### 1.1 Admin User Invitations

**Flow:**
1. Admin creates invitation via frontend/API
2. System generates temporary password (e.g., `River-Mountain-Sky-42!`)
3. Email sent with:
   - Frontend URL link
   - Temporary password
   - Solution type assignment
4. Invitee clicks link, creates account
5. Forced password change on first login

**Email Template Features:**
- Branded Project Clover design
- Clear credentials section
- 7-day expiration warning
- Direct link to admin console

**Database Changes:**
- Added `temp_password_hash` to `user_invitations` table
- Password stored securely as bcrypt hash

### 1.2 Regular User Invitations (FC/Developer)

**Flow:**
1. Admin creates invitation via frontend/API
2. System does NOT generate password (Lark-only authentication)
3. Email sent with:
   - Lark bot installation link
   - Solution type assignment
   - Step-by-step setup instructions
4. User clicks link to open Lark bot
5. **P2P Chat Create Event** triggers auto-account creation
6. Welcome message confirms activation

**Lark Integration:**
- Event type: `p2p_chat_create`
- Auto-account creation on first bot message
- No password required (Lark OAuth)
- Seamless onboarding experience

**Email Template Features:**
- Lark bot installation instructions
- Solution and role information
- Clear onboarding steps
- No password/login complexity

### 1.3 Key Implementation Files

**Backend - Admin API:**
- `app/routes/invitations.py`
  - `generate_temporary_password()` - Creates secure temp passwords
  - Modified `create_invitation()` - Dual flow based on user role
  - Modified `accept_invitation()` - Admin-only endpoint

- `app/email_service.py`
  - Dual email templates (admin vs regular)
  - Dynamic content based on `user_role` parameter
  - Lark bot URL configuration

- `app/models.py`
  - Added `temp_password_hash` to `UserInvitation`
  - Added `invited_by` and `solution_type` to `User`

- `migrations/add_user_invitations_table.sql`
  - Complete database schema with all enhancements

**Backend - Agent Orchestrator:**
- `app/api/webhooks.py`
  - `handle_p2p_chat_create()` - Auto-account creation handler
  - Retrieves user email from Lark API
  - Calls admin-api to check/create account
  - Sends welcome message on success

- `app/routes/users_lark_integration.py` (New)
  - `GET /api/users/check-invitation` - Check pending invitations
  - `POST /api/users/auto-create-from-lark` - Auto-create accounts

---

## 2. Document Scoping & Admin Ownership

### 2.1 Directory Structure

```
/home/clover_docs/
├── {admin_uid_1}/
│   ├── documents/
│   │   ├── SAP_Config.pdf
│   │   └── HR_Manual.docx
│   └── images/
│       ├── sap_config_page1.png
│       └── hr_diagram.png
├── {admin_uid_2}/
│   ├── documents/
│   └── images/
└── ...
```

### 2.2 Document Table Schema

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    admin_uid UUID REFERENCES users(id),  -- Owner admin
    filename VARCHAR(500),                -- Internal filename
    original_filename VARCHAR(500),        -- User-uploaded name
    file_path TEXT,                       -- Full path on filesystem
    file_size_bytes BIGINT,
    file_format VARCHAR(50),
    mime_type VARCHAR(100),

    -- Image extraction
    images_extracted INTEGER DEFAULT 0,
    image_paths TEXT[],                   -- Array of image paths

    -- ChromaDB tracking
    chromadb_collection VARCHAR(255),
    chromadb_doc_count INTEGER,

    -- Tags and metadata
    tags TEXT[] DEFAULT '{}',             -- Filename auto-added
    metadata JSONB DEFAULT '{}',

    -- Status
    status document_status DEFAULT 'uploading',
    error_message TEXT,

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    deleted_at TIMESTAMP
);
```

### 2.3 Cascade Deletion

**Three-tier deletion process:**

1. **PostgreSQL** - Soft delete
   - Status → `DELETED`
   - Set `deleted_at` timestamp
   - Preserves audit trail

2. **ChromaDB** - By filename tag
   - Query: `metadata.filename == "{filename}"`
   - Deletes all matching chunks
   - Returns deletion count

3. **Filesystem** - Physical deletion
   - Delete document file
   - Delete all extracted images
   - Clean up empty directories

**API Endpoint:**
```
DELETE /api/documents/{document_id}
```

**Response:**
```json
{
  "document_id": "uuid",
  "filename": "SAP_Config.pdf",
  "deleted_from_postgres": true,
  "deleted_from_chromadb": true,
  "deleted_from_filesystem": true,
  "message": "Document deleted successfully"
}
```

### 2.4 Document Viewing

**Static file serving:**
```
GET /api/documents/{document_id}/view
GET /api/documents/{document_id}/images/{index}
```

Uses FastAPI `FileResponse` to serve files from admin-specific directories with proper MIME types.

---

## 3. ChromaDB Metadata Cleanup

### 3.1 Removed Fields

**Before:**
```python
class ChunkMetadata(BaseModel):
    source_filename: str
    source_uri: str
    system: SystemType
    module: ModuleType      # ❌ REMOVED
    version: str            # ❌ REMOVED
    topics: List[str]
    ...
```

**After:**
```python
class ChunkMetadata(BaseModel):
    source_filename: str
    source_uri: str
    system: SystemType
    topics: List[str]
    filename: Optional[str]  # ✅ ADDED for deletion
    ...
```

### 3.2 Rationale

- Module and version were already removed from frontend upload flow
- Simplified metadata structure
- Added `filename` field specifically for targeted deletion
- Maintains backward compatibility with existing chunks

### 3.3 Impact

**Ingestion Service:**
- Updated `app/schemas.py` to remove enums and fields
- Simplified metadata extraction logic
- Frontend already aligned (no changes needed)

**Query Service:**
- No changes needed (fields were optional)
- Existing queries continue to work

---

## 4. Lark P2P Chat Auto-Account Creation

### 4.1 Event Flow Diagram

```
1. User receives invitation email
   └─> "Click here to install Lark bot"

2. User clicks link → Opens Lark
   └─> First message to bot

3. Lark fires p2p_chat_create event
   └─> Webhook to agent-orchestrator

4. Agent-orchestrator extracts user email
   └─> Calls GET /api/users/check-invitation

5. Admin-API checks for pending invitation
   └─> Returns invitation details

6. Agent-orchestrator creates account
   └─> Calls POST /api/users/auto-create-from-lark

7. Admin-API creates user record
   └─> Links Lark user_id
   └─> Marks invitation as accepted

8. Welcome message sent to user
   └─> Account ready to use!
```

### 4.2 Key Implementation Details

**Event Type:** `p2p_chat_create`

**Event Payload:**
```json
{
  "event": {
    "chat_id": "oc_26b66a5eb603162b849f91bcd8815b20",
    "operator": {
      "open_id": "ou_2d2c0399b53d06fd195bb393cd1e38f2",
      "user_id": "gfa21d92"
    },
    "user": {
      "name": "John Doe",
      "open_id": "ou_7dede290d6a27698b969a7fd70ca53da",
      "user_id": "gfa21d92"
    },
    "type": "p2p_chat_create"
  }
}
```

**Handler Logic:**
1. Extract `open_id` and `user_id`
2. Call Lark API to get user email
3. Check admin-api for pending invitation
4. If found, auto-create user account
5. Link `lark_user_id` to user record
6. Send personalized welcome message

**No Password Required:**
- Regular users authenticate via Lark OAuth only
- `password_hash` field is `NULL` in database
- Pure Lark-based authentication flow

### 4.3 Configuration

**Environment Variables:**
```bash
# Admin API
ADMIN_API_URL=http://localhost:8002

# Lark Bot
LARK_BOT_URL=https://applink.feishu.cn/client/chat/open?openId=YOUR_BOT_ID

# Lark Webhook (already configured)
LARK_APP_ID=cli_xxx
LARK_APP_SECRET=xxx
LARK_WEBHOOK_VERIFICATION_TOKEN=xxx
LARK_WEBHOOK_ENCRYPT_KEY=xxx
```

### 4.4 Lark Event Subscription

**Required event in Lark Developer Console:**
- Event type: `p2p_chat_create`
- Permission: None required
- Description: "User and bot's conversation is created for the first time"

**Why `p2p_chat_create` instead of `app_first_enabled`:**
- `app_first_enabled` (event type: `app_open`) is **only available for marketplace apps**
- Self-built applications **cannot** subscribe to `app_first_enabled`
- `p2p_chat_create` is the correct event for self-built apps to handle first-time user interactions
- This event triggers when a user first messages the bot, which is the ideal time for auto-account creation

**Webhook URL:**
```
https://your-domain.com/api/webhooks/lark/events
```

---

## 5. Database Migrations

### 5.1 Required Migrations

**Run in order:**

```bash
# 1. User invitations table
psql -U clover -d clover < backend/admin-api/migrations/add_user_invitations_table.sql

# 2. Documents table
psql -U clover -d clover < backend/admin-api/migrations/add_documents_table.sql
```

### 5.2 Migration Contents

**add_user_invitations_table.sql:**
- Creates `solution_type` enum
- Creates `invitation_status` enum
- Creates `user_invitations` table
- Adds `temp_password_hash` column
- Adds `invited_by` and `solution_type` to `users`
- Creates indexes and triggers

**add_documents_table.sql:**
- Creates `document_status` enum
- Creates `documents` table
- Adds file path tracking
- Adds image extraction tracking
- Adds `admin_uid` to `doc_ingest_jobs`

---

## 6. API Endpoints Summary

### 6.1 Invitations

```
POST   /api/invitations              Create invitation
GET    /api/invitations              List invitations (admin)
GET    /api/invitations/{id}         Get invitation details
POST   /api/invitations/accept       Accept invitation (admin only)
DELETE /api/invitations/{id}         Cancel invitation
```

### 6.2 Documents

```
GET    /api/documents                    List documents (filtered by admin)
GET    /api/documents/{id}               Get document details
GET    /api/documents/{id}/view          Serve document file
DELETE /api/documents/{id}               Cascade delete document
GET    /api/documents/{id}/images        List extracted images
GET    /api/documents/{id}/images/{idx}  View specific image
```

### 6.3 Lark Integration

```
GET    /api/users/check-invitation       Check pending invitation by email
POST   /api/users/auto-create-from-lark  Auto-create user from Lark data
```

### 6.4 Webhooks

```
POST   /api/webhooks/lark/events         Lark event webhook
GET    /api/webhooks/lark/health         Webhook health check
```

---

## 7. Testing Checklist

### 7.1 Admin Invitation Flow

- [ ] Admin can create invitation with temp password
- [ ] Email received with frontend URL and credentials
- [ ] Invitee can access frontend with temp password
- [ ] Forced password change on first login works
- [ ] User has correct `solution_type` and `invited_by`
- [ ] Expired invitations cannot be used

### 7.2 Regular User Invitation Flow

- [ ] Admin can create invitation for FC/Developer
- [ ] Email received with Lark bot link
- [ ] Clicking link opens Lark bot
- [ ] First message triggers `p2p_chat_create` event
- [ ] Account auto-created in database
- [ ] Welcome message received in Lark
- [ ] User can immediately start using bot
- [ ] No password required

### 7.3 Document Management

- [ ] Documents saved to `/home/clover_docs/{admin_uid}/documents/`
- [ ] Images saved to `/home/clover_docs/{admin_uid}/images/`
- [ ] Admin can only see their own documents
- [ ] Document viewing works (FileResponse)
- [ ] Cascade deletion removes from all 3 locations
- [ ] Filename added as tag in ChromaDB

### 7.4 ChromaDB Integration

- [ ] No module/version in new document chunks
- [ ] Filename tag present in metadata
- [ ] Deletion by filename works correctly
- [ ] No cross-admin document leakage

---

## 8. Deployment Steps

### 8.1 Pre-Deployment

```bash
# 1. Create base directory
sudo mkdir -p /home/clover_docs
sudo chown -R clover_admin:clover_admin /home/clover_docs
sudo chmod 755 /home/clover_docs

# 2. Backup database
pg_dump -U clover clover > clover_backup_$(date +%Y%m%d).sql

# 3. Run migrations
cd backend/admin-api
psql -U clover -d clover < migrations/add_user_invitations_table.sql
psql -U clover -d clover < migrations/add_documents_table.sql
```

### 8.2 Configuration Updates

**backend/admin-api/.env:**
```bash
ADMIN_API_URL=http://localhost:8002
INGESTION_SERVICE_URL=http://localhost:8001
FRONTEND_URL=http://localhost:5173
LARK_BOT_URL=https://applink.feishu.cn/client/chat/open?openId=YOUR_BOT_ID

# Email configuration (if not already set)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_FROM=noreply@projectclover.com
MAIL_FROM_NAME=Project Clover
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
MAIL_USE_CREDENTIALS=true
MAIL_VALIDATE_CERTS=true
```

**backend/agent-orchestrator/.env:**
```bash
ADMIN_API_URL=http://localhost:8002
```

### 8.3 Lark Configuration

1. **Enable P2P Chat Create Event:**
   - Go to Lark Developer Console
   - Navigate to Event Subscriptions
   - Add event: `p2p_chat_create`
   - Save and publish

2. **Verify Webhook URL:**
   - URL: `https://your-domain.com/api/webhooks/lark/events`
   - Test event delivery
   - Check logs for successful processing

### 8.4 Service Restart

```bash
# Restart all services
sudo systemctl restart clover-admin-api
sudo systemctl restart clover-agent-orchestrator
sudo systemctl restart clover-ingestion-service

# Verify status
sudo systemctl status clover-*

# Check logs
sudo journalctl -u clover-admin-api -f
sudo journalctl -u clover-agent-orchestrator -f
```

---

## 9. Security Considerations

### 9.1 Password Security

- **Admin temp passwords:**
  - 23+ characters with mixed case, digits, special chars
  - Stored as bcrypt hash
  - Single-use only
  - 7-day expiration

- **Regular users:**
  - No passwords (Lark OAuth only)
  - Cannot login to admin console
  - Lark-based authentication exclusively

### 9.2 Document Isolation

- **Strict admin scoping:** Documents filtered by `admin_uid`
- **No cross-admin access:** Database-level filtering prevents leaks
- **Filesystem isolation:** Each admin has separate directory
- **ChromaDB tags:** Filename tags enable precise deletion

### 9.3 Invitation Security

- **Secure tokens:** 32-byte URL-safe random tokens
- **Email verification:** Auto-create requires email match
- **Expiration:** 7-day hard limit
- **One-time use:** Status changes prevent reuse

---

## 10. Troubleshooting

### 10.1 Common Issues

**Invitation email not sending:**
- Verify SMTP configuration in `.env`
- Check email service logs
- Ensure assets exist: `app/assets/clover-icon-nobg.png`, `direc-logo.png`

**P2P chat event not triggering:**
- Verify event subscription in Lark Console
- Check webhook URL is accessible
- Review webhook signature verification
- Check agent-orchestrator logs

**Document upload fails:**
- Verify `/home/clover_docs` directory exists
- Check permissions: `755` for directories
- Review disk space availability
- Check ingestion service logs

**Cascade deletion incomplete:**
- Verify ingestion service is running
- Check ChromaDB connection
- Review deletion response flags
- Check filesystem permissions

### 10.2 Debug Commands

```bash
# Check Lark webhook health
curl http://localhost:8000/api/webhooks/lark/health

# Check pending invitations
psql -U clover -d clover -c "SELECT * FROM user_invitations WHERE status = 'pending';"

# Check documents by admin
psql -U clover -d clover -c "SELECT id, admin_uid, filename, status FROM documents;"

# Verify directory structure
ls -la /home/clover_docs/

# Test email service
python -m app.email_service  # If test script exists
```

---

## 11. Future Enhancements

### 11.1 Planned Features

1. **Bulk Invitations:**
   - CSV upload for multiple invitations
   - Template selection per solution type
   - Progress tracking

2. **Document Sharing:**
   - Share documents between admins
   - Permission levels (view/edit)
   - Shared collections

3. **Analytics:**
   - Document view tracking
   - User engagement metrics
   - Storage usage per admin

4. **Advanced Lark Integration:**
   - Group chat support
   - Rich interactive cards
   - File uploads via Lark

### 11.2 Known Limitations

1. **Email dependency:** Invitations require configured SMTP
2. **Manual directory creation:** Admin dirs created on first upload
3. **Soft delete only:** Documents not permanently removed
4. **No versioning:** Document updates create new records

---

## 12. Version History

**v3.1.0** (November 22, 2025)
- Dual invitation system (Admin/Regular)
- Lark P2P chat auto-account creation
- Document admin scoping
- ChromaDB metadata cleanup
- Cascade deletion implementation

**v3.0.0** (November 7, 2025)
- Deep-agent supervisor pipeline
- Memory-driven context system
- Admin console integration

**v2.2.0** (November 3, 2025)
- Ingestion service POC
- Hybrid query system

---

## 13. Support & Contact

**Documentation:**
- Main README: `/README.md`
- ChromaDB Patterns: `/docs/chromadb_patterns.md`
- LangGraph Patterns: `/docs/langgraph_patterns.md`

**API Documentation:**
- Admin API: `http://localhost:8002/docs`
- Ingestion Service: `http://localhost:8001/docs`
- Agent Orchestrator: `http://localhost:8000/docs`

**Logs:**
- Admin API: `/var/log/clover/admin-api.log`
- Agent Orchestrator: `/var/log/clover/agent-orchestrator.log`
- Ingestion Service: `/var/log/clover/ingestion-service.log`

---

## Appendix A: File Changes Summary

### New Files
```
backend/admin-api/
├── migrations/add_user_invitations_table.sql
├── migrations/add_documents_table.sql
├── app/routes/invitations.py
├── app/routes/documents.py
└── app/routes/users_lark_integration.py

/IMPLEMENTATION_SUMMARY_V3.1_ENHANCEMENTS.md
```

### Modified Files
```
backend/admin-api/
├── app/models.py
├── app/schemas.py
├── app/routes/__init__.py
└── app/email_service.py

backend/agent-orchestrator/
└── app/api/webhooks.py

backend/ingestion-query-service/
├── app/schemas.py
└── app/models.py
```

### Total Changes
- **New files:** 6
- **Modified files:** 7
- **Lines added:** ~2,500
- **Lines removed:** ~50
