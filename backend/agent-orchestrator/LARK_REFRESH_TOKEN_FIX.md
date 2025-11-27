# Lark Refresh Token Fix

## Problem
The `lark_refresh_token` column in the `user_sessions` table was empty after user authorization via the Lark messaging platform. This meant users would need to re-authenticate manually when their access token expired.

## Root Cause
According to the [Lark OAuth 2.0 documentation](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/authentication-management/access-token/refresh-user-access-token), to receive a `refresh_token`:

1. The `offline_access` permission must be enabled in the Lark Developer Console
2. The `scope` parameter must include `offline_access` when:
   - Initiating authorization (Get Authorization Code)
   - Exchanging code for token (Get User Access Token)
   - Refreshing the token (Refresh User Access Token)

## Solution Applied

### 1. Added `scope` Parameter to Token Exchange
**File**: `app/services/lark_auth.py`

Modified the `exchange_code_for_token()` method to include the `scope` parameter with `offline_access`:

```python
payload = {
    "grant_type": "authorization_code",
    "client_id": self.app_id,
    "client_secret": self.app_secret,
    "code": code,
    "redirect_uri": self.redirect_uri,
    "scope": settings.LARK_OAUTH_SCOPES  # Must include offline_access to get refresh_token
}
```

### 2. Enhanced Logging for Debugging
Added comprehensive logging to track token flow:
- Log what tokens are received from Lark API
- Log when refresh_token is missing
- Log when tokens are stored in Redis and database
- Verify database storage with confirmation logs

### 3. Added `scope` Parameter to Token Refresh
Modified the `refresh_user_token()` method to include the `scope` parameter when refreshing:

```python
payload = {
    "grant_type": "refresh_token",
    "client_id": self.app_id,
    "client_secret": self.app_secret,
    "refresh_token": refresh_token,
    "scope": settings.LARK_OAUTH_SCOPES  # Include offline_access to get new refresh_token
}
```

### 4. Database Fallback for Refresh Token
Enhanced `refresh_user_token()` to fall back to database if refresh_token is not in Redis:

```python
if not session or not session.get("refresh_token"):
    logger.warning(f"Cannot refresh token for user {user_id}: no refresh_token in Redis session")
    # Try to get from database as fallback
    try:
        with get_db_context() as db:
            db_session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
            if db_session and db_session.lark_refresh_token:
                logger.info(f"Found refresh_token in database for user {user_id}, using it")
                refresh_token = db_session.lark_refresh_token
            else:
                logger.error(f"No refresh_token found in database either for user {user_id}")
                return False
    except Exception as e:
        logger.error(f"Error fetching refresh_token from database: {e}")
        return False
else:
    refresh_token = session["refresh_token"]
```

### 5. Database Persistence for Refreshed Tokens
When refreshing tokens, now also updates the database to keep it in sync with Redis:

```python
# Also update in database for persistence
try:
    with get_db_context() as db:
        db_session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
        if db_session:
            db_session.lark_access_token = new_access_token
            if new_refresh_token:
                db_session.lark_refresh_token = new_refresh_token
            db_session.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            db.commit()
            logger.info(f"Updated refreshed tokens in database for user {user_id}")
except Exception as e:
    logger.error(f"Error updating refreshed tokens in database: {e}")
```

## Configuration Verification

Ensure the following is configured in `app/config.py`:

```python
LARK_OAUTH_SCOPES: str = "contact:user.id:readonly,im:message,im:message.group_at_msg:readonly,im:message.p2p_msg:readonly,im:message:send_as_bot,offline_access"
```

The `offline_access` scope is already included in the configuration.

## Lark Developer Console Configuration

**Important**: Ensure in the Lark Developer Console:

1. Navigate to **Permissions & Scopes** module
2. Enable the `offline_access` permission
3. Navigate to **Security Settings** module  
4. Enable the switch for "Refresh user_access_token"
5. **Publish the application** for changes to take effect

## Testing

To verify the fix works:

1. Clear existing user sessions from database:
   ```sql
   DELETE FROM user_sessions WHERE user_id = 'test_user_id';
   ```

2. Have a user send `/start` to the bot and complete OAuth authorization

3. Check the database to verify refresh_token is stored:
   ```sql
   SELECT user_id, lark_access_token IS NOT NULL as has_access_token, 
          lark_refresh_token IS NOT NULL as has_refresh_token, 
          token_expires_at 
   FROM user_sessions 
   WHERE user_id = 'test_user_id';
   ```

4. Check the logs for these messages:
   - "Token response contains: access_token=True, refresh_token=True"
   - "Stored session for user {user_id} in Redis (refresh_token=present)"
   - "Database verification - lark_refresh_token stored: True"

5. If refresh_token is still missing, check logs for:
   - "No refresh_token returned in token exchange response"
   - This indicates the Lark Developer Console configuration may not be correct

## Expected Behavior

After this fix:
- New authorizations will receive and store the refresh_token
- When access_token expires, the system will automatically refresh it using refresh_token
- Users will NOT need to re-authenticate manually
- Both Redis and database will maintain synchronized token state

## Automatic Token Refresh

The system should implement automatic token refresh before expiration. Consider adding a background task or middleware that:
1. Checks if access_token is near expiration (e.g., < 10 minutes remaining)
2. Automatically calls `lark_auth_service.refresh_user_token(user_id)`
3. Updates both Redis and database with new tokens

## Monitoring

Monitor logs for:
- "No refresh_token returned in token exchange response" - indicates configuration issue
- "WARNING: refresh_token is None/empty" - user will need re-authentication
- "Refreshed token for user {user_id}" - successful automatic refresh
