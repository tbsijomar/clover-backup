# Testing Guide: Lark Refresh Token Fix

## Prerequisites

1. **Configure Lark Developer Console** (CRITICAL):
   - Navigate to **Permissions & Scopes** → Enable `offline_access` permission
   - Navigate to **Security Settings** → Enable "Refresh user_access_token"  
   - **Publish the application** (changes only take effect after publishing)

2. **Verify Configuration**:
   ```bash
   cd /home/clover_admin/clover_app/backend/agent-orchestrator
   grep LARK_OAUTH_SCOPES app/config.py
   ```
   Should include: `offline_access`

## Step 1: Clear Existing Sessions (Optional)

To test with a fresh authorization:

```bash
cd /home/clover_admin/clover_app/backend/agent-orchestrator
python
```

```python
from app.database import get_db_context
from app.models import UserSession

with get_db_context() as db:
    # Delete specific user
    db.query(UserSession).filter(UserSession.user_id == 'your_test_user_id').delete()
    # Or delete all sessions for clean test
    # db.query(UserSession).delete()
    db.commit()
    print("Sessions cleared")
```

## Step 2: Test User Authorization

1. **In Lark**, send `/start` to the bot
2. **Click the authorization link** and approve permissions
3. **Complete OAuth flow** - you should see success page

## Step 3: Verify Refresh Token Storage

Run the verification script:

```bash
cd /home/clover_admin/clover_app/backend/agent-orchestrator

# Check all users
python verify_refresh_tokens.py

# Check specific user
python verify_refresh_tokens.py <user_id>
```

### Expected Output (Success):
```
================================================================================
LARK REFRESH TOKEN VERIFICATION
================================================================================

Found 1 user session(s):

✅ User ID: ou_xxxxxxxxxxxxx
   User Role: fc
   Has Access Token: True
   Has Refresh Token: True
   Token Expires In: 2.0 hours
   Last Active: 2025-11-17 12:34:56
   Created: 2025-11-17 12:34:56

================================================================================
SUMMARY
================================================================================
✅ Sessions with refresh token: 1
❌ Sessions missing refresh token: 0
```

### Expected Output (Failure):
```
❌ User ID: ou_xxxxxxxxxxxxx
   User Role: fc
   Has Access Token: True
   Has Refresh Token: False
   ⚠️  WARNING: User will need to re-authenticate when access token expires!
```

## Step 4: Check Application Logs

Monitor the agent-orchestrator logs for these messages:

```bash
# View logs
journalctl -u clover-agent-orchestrator -f

# Or if using Docker
docker logs -f clover-agent-orchestrator
```

### Expected Log Messages (Success):
```
Successfully exchanged code for token
Token response contains: access_token=True, refresh_token=True, expires_in=7200, scope=...
Storing session for user ou_xxxxxxxxxxxxx
Tokens received: access_token=True, refresh_token=True, expires_in=7200
Stored session for user ou_xxxxxxxxxxxxx in Redis (refresh_token=present)
Updated tokens and user_metadata in database for user ou_xxxxxxxxxxxxx
Database verification - lark_refresh_token stored: True
```

### Warning Log Messages (Configuration Issue):
```
No refresh_token returned in token exchange response. Ensure 'offline_access' scope is enabled and user granted it.
WARNING: refresh_token is None/empty for user ou_xxxxxxxxxxxxx. User will need to re-authenticate when access_token expires.
```

## Step 5: Test Token Refresh

Test if the refresh functionality works:

```bash
cd /home/clover_admin/clover_app/backend/agent-orchestrator
python test_token_refresh.py <user_id>
```

### Expected Output (Success):
```
================================================================================
TESTING TOKEN REFRESH FOR USER: ou_xxxxxxxxxxxxx
================================================================================

Current Session Status:
   Has Access Token: True
   Has Refresh Token: True
   Token Expires In: 1.8 hours

🔄 Attempting to refresh access token...

✅ Token refresh SUCCESSFUL!

Updated Session Status:
   Has Access Token: True
   Has Refresh Token: True
   Token Expires In: 2.0 hours

✅ Automatic token refresh is working correctly!
   Users will not need to re-authenticate when tokens expire.
```

## Troubleshooting

### Issue: No refresh_token in response

**Check:**
1. Lark Developer Console → Permissions & Scopes → `offline_access` is enabled
2. Lark Developer Console → Security Settings → "Refresh user_access_token" is enabled
3. Application is **published** (very important!)
4. User completed re-authorization after configuration changes

**Solution:**
1. Enable the settings in Lark Developer Console
2. Publish the application
3. Have user send `/start` again and re-authorize

### Issue: refresh_token in database but refresh fails

**Possible Causes:**
1. Token is > 365 days old (Lark expires refresh tokens after 1 year)
2. User revoked app permissions
3. Network/API issues

**Solution:**
1. Have user re-authorize by sending `/start`
2. Check application logs for specific error messages

### Issue: Tokens not persisting to database

**Check:**
1. Database connection is working
2. Check application logs for database errors
3. Verify `user_sessions` table has `lark_refresh_token` column

**Solution:**
```sql
-- Check table structure
\d user_sessions

-- Should include:
-- lark_access_token | text
-- lark_refresh_token | text
-- token_expires_at | timestamp without time zone
```

## Continuous Monitoring

Add these queries to your monitoring:

```sql
-- Count users with/without refresh tokens
SELECT 
    COUNT(*) FILTER (WHERE lark_refresh_token IS NOT NULL) as with_refresh,
    COUNT(*) FILTER (WHERE lark_refresh_token IS NULL) as without_refresh,
    COUNT(*) as total
FROM user_sessions;

-- Find users with expired tokens and no refresh token
SELECT user_id, token_expires_at
FROM user_sessions
WHERE token_expires_at < NOW()
  AND lark_refresh_token IS NULL;
```

## Success Criteria

✅ New user authorizations store refresh_token in database  
✅ Logs show "refresh_token=True" in token exchange  
✅ Token refresh test passes successfully  
✅ Database verification script shows refresh tokens present  
✅ No "WARNING: refresh_token is None/empty" in logs  

## Next Steps

Consider implementing:
1. **Automatic token refresh before expiration** (e.g., when < 10 minutes remaining)
2. **Background job** to refresh tokens for all users periodically
3. **Monitoring alert** when users missing refresh_token > threshold
4. **User notification** when re-authorization is required
