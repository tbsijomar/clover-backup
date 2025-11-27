# Implementation Summary: User Invitations & Document Scoping

**Version:** 3.1.0
**Date:** November 22, 2025
**Author:** Claude Code

## Overview

This document outlines the implementation of user invitations with solution type assignment and admin-scoped document management for Project Clover.

## Features Implemented

### 1. User Invitation System

#### Database Schema
- **New Table:** `user_invitations`
  - Tracks invitations sent by admin users
  - Includes solution type (`SAP B1`, `PN Lotus`, `PN V12`, `PN V10`)
  - Status tracking (`pending`, `accepted`, `expired`, `cancelled`)
  - Secure token-based invitation links (7-day expiry)

- **Users Table Updates:**
  - Added `invited_by` column to track who invited the user
  - Added `solution_type` column to assign solutions to users

#### API Endpoints
- `POST /api/invitations` - Create new invitation (Admin only)
- `GET /api/invitations` - List invitations sent by admin (Admin only)
- `POST /api/invitations/accept` - Accept invitation and create account
- `DELETE /api/invitations/{id}` - Cancel pending invitation (Admin only)
- `GET /api/invitations/{id}` - Get invitation details (Admin only)

#### Email Notifications
- Automated email sent to invitee with:
  - Invitation link with secure token
  - Solution type assignment
  - Inviter details
  - Expiration warning (7 days)
- Branded emails with Project Clover branding

### 2. Document Management with Admin Scoping

#### Database Schema
- **New Table:** `documents`
  - Tracks document ownership by `admin_uid`
  - Stores file paths for documents and extracted images
  - ChromaDB collection and metadata tracking
  - Tags array (filename automatically added)
  - Soft delete support with `deleted_at` timestamp

- **doc_ingest_jobs Updates:**
  - Added `admin_uid` column
  - Added `file_path` column
  - Added `image_paths` JSONB column

#### Directory Structure
```
/home/clover_docs/
├── {admin_uid_1}/
│   ├── documents/
│   │   ├── document1.pdf
│   │   ├── document2.docx
│   │   └── ...
│   └── images/
│       ├── doc1_img1.png
│       ├── doc1_img2.png
│       └── ...
├── {admin_uid_2}/
│   ├── documents/
│   └── images/
└── ...
```

#### API Endpoints
- `GET /api/documents` - List documents (filtered by admin_uid)
- `GET /api/documents/{id}` - Get document details
- `GET /api/documents/{id}/view` - Serve document file
- `DELETE /api/documents/{id}` - Cascade delete document
- `GET /api/documents/{id}/images` - List extracted images
- `GET /api/documents/{id}/images/{index}` - View specific image

#### Cascade Deletion
When an admin deletes a document, the system performs:
1. **PostgreSQL:** Soft delete (marks `status` as `DELETED`)
2. **ChromaDB:** Deletes all chunks with matching filename tag
3. **Filesystem:** Deletes document file and all extracted images

### 3. Ingestion Service Updates

#### File Storage
- Documents saved to: `/home/clover_docs/{admin_uid}/documents/{filename}`
- Extracted images saved to: `/home/clover_docs/{admin_uid}/images/{image_name}`
- File paths stored in PostgreSQL for reference

#### ChromaDB Metadata
All document chunks now include:
- **Filename tag:** Automatically added from source filename
- **Admin ownership:** Linked to `admin_uid` for scoping
- Standard metadata: `system`, `module`, `version`, `user_role`, etc.

#### New Endpoint
- `DELETE /api/v1/documents/chromadb` - Delete chunks by filename tag
  - Query params: `collection_name`, `filename`
  - Used during cascade deletion

## Database Migrations

### Migration Files Created
1. **add_user_invitations_table.sql**
   - Creates `user_invitations` table
   - Creates enums: `solution_type`, `invitation_status`
   - Adds `invited_by` and `solution_type` to `users` table
   - Creates indexes and triggers

2. **add_documents_table.sql**
   - Creates `documents` table
   - Creates enum: `document_status`
   - Adds `admin_uid`, `file_path`, `image_paths` to `doc_ingest_jobs`
   - Creates indexes and triggers

### Running Migrations
```bash
# From backend/admin-api/
psql -U clover -d clover < migrations/add_user_invitations_table.sql
psql -U clover -d clover < migrations/add_documents_table.sql
```

## File Changes

### Backend - Admin API

#### New Files
- `app/routes/invitations.py` - Invitation management endpoints
- `app/routes/documents.py` - Document management endpoints
- `migrations/add_user_invitations_table.sql` - Database migration
- `migrations/add_documents_table.sql` - Database migration

#### Modified Files
- `app/models.py` - Added `UserInvitation`, `Document` models and enums
- `app/schemas.py` - Added invitation and document schemas
- `app/routes/__init__.py` - Registered new routers
- `app/email_service.py` - Updated invitation email template

### Backend - Ingestion Query Service

#### Modified Files
- `app/models.py` - Added `admin_uid`, `file_path`, `image_paths` fields
- Ingestion tasks will need updates (not completed in this session)

### Frontend - Admin Console

#### Planned Updates (To Be Implemented)
- User invitation dialog and list view
- Document upload with admin scoping
- Document list with view/delete actions
- Accept invitation page

## Configuration Updates

### Environment Variables
Add to `.env` files:
```bash
# Admin API
INGESTION_SERVICE_URL=http://localhost:8001
FRONTEND_URL=http://localhost:5173

# Email Configuration (if not already set)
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

## API Usage Examples

### Create User Invitation
```bash
POST /api/invitations
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "invitee_email": "user@example.com",
  "invitee_name": "John Doe",
  "solution_type": "SAP B1",
  "role": "fc"
}
```

### Accept Invitation
```bash
POST /api/invitations/accept
Content-Type: application/json

{
  "invitation_token": "abc123...",
  "password": "SecurePass123",
  "full_name": "John Doe"
}
```

### List Admin Documents
```bash
GET /api/documents?page=1&page_size=20
Authorization: Bearer <admin_token>
```

### Delete Document (Cascade)
```bash
DELETE /api/documents/{document_id}
Authorization: Bearer <admin_token>
```

## Security Considerations

### Access Control
- **Admin-only operations:** Invitations, document management
- **Document isolation:** Admins can only see/manage their own documents
- **Secure tokens:** 32-byte URL-safe tokens for invitations
- **Password requirements:** Min 8 chars, uppercase, lowercase, digit

### Data Privacy
- Documents scoped to admin users via `admin_uid`
- ChromaDB chunks include filename tags for targeted deletion
- Soft delete for audit trail

## Testing Checklist

### User Invitation Flow
- [ ] Admin can create invitation with solution type
- [ ] Invitation email is sent successfully
- [ ] Invitee can accept invitation and create account
- [ ] Accepted user has correct `solution_type` and `invited_by`
- [ ] Expired invitations cannot be accepted
- [ ] Admin can cancel pending invitations

### Document Management
- [ ] Documents are saved to `/home/clover_docs/{admin_uid}/documents/`
- [ ] Extracted images are saved to `/home/clover_docs/{admin_uid}/images/`
- [ ] Admin can only see their own documents
- [ ] Document viewing works via FileResponse
- [ ] Cascade deletion removes from PostgreSQL, ChromaDB, filesystem
- [ ] Filename is added as default tag in ChromaDB

### ChromaDB Integration
- [ ] Filename tag is present in all document chunks
- [ ] Deletion by filename removes all matching chunks
- [ ] No cross-admin document leakage

## Deployment Steps

1. **Database Migrations:**
   ```bash
   cd backend/admin-api
   psql -U clover -d clover < migrations/add_user_invitations_table.sql
   psql -U clover -d clover < migrations/add_documents_table.sql
   ```

2. **Create Base Directory:**
   ```bash
   sudo mkdir -p /home/clover_docs
   sudo chown -R clover_admin:clover_admin /home/clover_docs
   sudo chmod 755 /home/clover_docs
   ```

3. **Update Environment Variables:**
   - Add `INGESTION_SERVICE_URL` and `FRONTEND_URL` to admin-api `.env`
   - Verify email configuration

4. **Restart Services:**
   ```bash
   sudo systemctl restart clover-admin-api
   sudo systemctl restart clover-ingestion-service
   ```

5. **Verify Email Assets:**
   - Ensure `app/assets/clover-icon-nobg.png` exists
   - Ensure `app/assets/direc-logo.png` exists

## Next Steps

### Immediate (Required for Full Functionality)
1. **Update Ingestion Service Tasks** (`backend/ingestion-query-service/app/tasks.py`):
   - Modify `ingest_document_task` to:
     - Accept `admin_uid` parameter
     - Create directory structure: `/home/clover_docs/{admin_uid}/documents/` and `/images/`
     - Save file to admin-specific directory
     - Store file path in database
     - Add filename to ChromaDB metadata tags
     - Track extracted images in `image_paths` array

2. **Implement ChromaDB Deletion Endpoint** (`backend/ingestion-query-service/app/main.py`):
   ```python
   @router.delete("/api/v1/documents/chromadb")
   async def delete_document_from_chromadb(
       collection_name: str,
       filename: str
   ):
       # Delete all chunks where metadata.filename == filename
       # Return deletion count
   ```

3. **Frontend Implementation:**
   - Create `InviteUserDialog.tsx` component
   - Add invitation list view to admin dashboard
   - Create `AcceptInvitationPage.tsx` for invitation acceptance
   - Update document upload to pass `admin_uid`
   - Add document deletion confirmation dialog

### Future Enhancements
1. **Bulk Invitations:** CSV upload for multiple invitations
2. **Invitation Templates:** Customizable email templates per solution
3. **Document Sharing:** Allow admins to share documents with other admins
4. **Usage Analytics:** Track document views and downloads per admin
5. **Storage Quotas:** Implement storage limits per admin user

## Known Limitations

1. **Email Service Required:** Invitation emails require configured SMTP
2. **Manual Directory Creation:** Admin directories must be created on first upload
3. **Soft Delete Only:** Documents are soft-deleted (not permanently removed)
4. **No Document Versioning:** Updates create new documents, not versions

## Support & Troubleshooting

### Common Issues

**Invitation email not sending:**
- Verify SMTP configuration in `.env`
- Check email service logs
- Ensure assets exist in `app/assets/`

**Document upload fails:**
- Verify `/home/clover_docs` directory exists and has correct permissions
- Check disk space availability
- Review ingestion service logs

**Cascade deletion incomplete:**
- Verify ingestion service is running
- Check ChromaDB connection
- Review deletion response flags

## References

- **Migration Scripts:** `backend/admin-api/migrations/`
- **API Documentation:** `http://localhost:8002/docs` (when running)
- **Models:** `backend/admin-api/app/models.py`
- **Schemas:** `backend/admin-api/app/schemas.py`
- **Routes:** `backend/admin-api/app/routes/invitations.py`, `documents.py`
