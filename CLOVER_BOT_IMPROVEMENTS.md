# Clover Bot Authentication and Messaging Improvements

## Overview

Fixed two critical issues with the Clover bot:
1. Authentication persistence - sessions were not persisting across requests
2. Message formatting - markdown content wasn't being displayed correctly

## Changes Made

### 1. Authentication Persistence Fix

**Problem**: User sessions were stored in-memory, causing authentication to be lost when:
- Service restarts
- Multiple worker processes running
- Container redeployments

**Solution**: Migrated from in-memory storage to Redis-backed session storage.

#### Files Modified:

**`backend/agent-orchestrator/app/services/lark_auth.py`**
- Removed in-memory `_user_sessions` dictionary
- Updated `is_user_authenticated()` to use `redis_store.is_authenticated()`
- Updated `store_user_session()` to use `redis_store.store_session()`
- Updated `get_user_session()` to use `redis_store.get_session()`
- Updated `refresh_user_token()` to use Redis for session updates

**Key Changes**:
```python
# Before (in-memory)
self._user_sessions[user_id] = {...}

# After (Redis)
from app.services.redis_store import redis_store
redis_store.store_session(user_id, access_token, refresh_token, expires_in, user_info)
```

**Redis Configuration** (`backend/agent-orchestrator/app/config.py`):
- `REDIS_HOST`: 127.0.0.1
- `REDIS_PORT`: 6379
- `REDIS_DB`: 0
- `REDIS_SESSION_TTL`: 86400 (24 hours)

---

### 2. Interactive Card Messages for Authentication

**Problem**: Welcome and success messages were sent as plain text without proper formatting or interactive elements.

**Solution**: Created Lark card builder utility and implemented interactive cards with buttons.

#### Files Created:

**`backend/agent-orchestrator/app/services/lark_card_builder.py`**
- New utility for building Lark interactive message cards
- `LarkCardBuilder` class with fluent API
- Pre-built card templates:
  - `build_welcome_card()` - Authorization welcome with button
  - `build_success_card()` - Authorization success confirmation
  - `build_error_card()` - Error messages

**Features**:
- Markdown text formatting
- Button groups with URLs
- Field groups for key-value pairs
- Dividers and notes
- Header with color templates (blue, green, red, yellow, etc.)

#### Files Modified:

**`backend/agent-orchestrator/app/api/webhooks.py`** (lines 297-316)
- Replaced plain text auth message with interactive card
- Added authorization button that links to OAuth flow
- Displays Clover capabilities upfront (`/help`, `/issue`, `@Clover`, etc.)

**Before**:
```python
message_text = f"""👋 Welcome to Project Clover!
...
🔐 **Click here to authorize**: {auth_url}
..."""

await lark_client.send_text_message(...)
```

**After**:
```python
from app.services.lark_card_builder import build_welcome_card
card_content = build_welcome_card(auth_url)
await lark_client.send_card_message(
    receive_id=chat_id,
    card_content=card_content,
    receive_id_type="chat_id"
)
```

**`backend/agent-orchestrator/app/api/oauth.py`** (lines 306-334)
- Updated success message to use interactive card
- Displays user's name and Clover capabilities
- Better onboarding experience

---

### 3. Proper Markdown Formatting for Agent Responses

**Problem**: Agent responses with markdown formatting (bold, italic, code blocks, lists) were sent as plain text and not rendered correctly in Lark.

**Solution**: Updated message sending to use Lark's "post" message type with "md" tag for proper markdown rendering.

#### Files Modified:

**`backend/agent-orchestrator/app/services/lark_client.py`** (lines 123-194)
- Enhanced `send_markdown_message()` to use "md" tag
- Supports full Lark markdown syntax:
  - **bold**, *italic*, ~~strikethrough~~, ~underline~
  - [hyperlinks](url)
  - @mentions: `<at user_id="xxx">name</at>`
  - Code blocks: ` ```language ... ``` `
  - Ordered/unordered lists
  - Quotes with `>`

**Before** (plain text rendering):
```python
payload = {
    "msg_type": "post",
    "content": json.dumps({
        "zh_cn": {
            "title": "",
            "content": [[{"tag": "text", "text": content}]]
        }
    })
}
```

**After** (markdown rendering):
```python
payload = {
    "msg_type": "post",
    "content": json.dumps({
        "zh_cn": {
            "title": title,
            "content": [[{
                "tag": "md",  # ← Key change
                "text": content
            }]]
        }
    })
}
```

**`backend/agent-orchestrator/app/services/nodes/response_builder.py`**
- Line 100: Changed `send_text_message()` → `send_markdown_message()`
- Line 425: Updated help messages to use markdown
- Line 448: Updated error messages to use markdown
- All agent responses now properly render markdown formatting

---

## Welcome Card Features

The new welcome card displays:

**Header**: "Welcome to Project Clover!" (Blue theme)

**Content**:
- Brief introduction
- What Clover can do:
  - Ask questions about documentation
  - Search for information
  - Find code in repositories
  - Generate tests automatically
  - Track issues
- Quick commands:
  - `/help` - Show all commands
  - `/issue <id>` - Get issue details
  - `@Clover <question>` - Ask anything
- Authorization button (primary action)

---

## Success Card Features

The success card displays:

**Header**: "Authorization Successful!" (Green theme)

**Content**:
- Personalized welcome with user's name
- What Clover can help with
- Try these commands section
- Mention functionality reminder

---

## Testing

### Prerequisites
1. Redis service is running (`systemctl status redis`)
2. Agent orchestrator service is running
3. Lark bot is configured with proper app ID and secret

### Test Cases

#### 1. Authentication Persistence
1. Send a message to Clover bot (unauthenticated)
2. Click the authorization button in the welcome card
3. Complete OAuth flow
4. **Expected**: Success card appears in Lark chat
5. Send another message to Clover bot
6. **Expected**: Bot processes message without asking for auth again
7. Restart the agent-orchestrator service
8. Send another message
9. **Expected**: Bot still remembers authentication (Redis persistence)

#### 2. Welcome Card Display
1. Start a new chat with Clover bot (fresh user)
2. Send any message
3. **Expected**: Interactive card appears with:
   - Blue header "Welcome to Project Clover!"
   - Capabilities list
   - Quick commands
   - Authorization button

#### 3. Markdown Rendering
1. Authenticate with Clover bot
2. Ask a question that returns formatted content (e.g., "How do I configure GL mapping?")
3. **Expected**: Response displays with proper formatting:
   - **Bold text** renders as bold
   - *Italic text* renders as italic
   - Code blocks are properly formatted
   - Lists are properly indented
   - Links are clickable

#### 4. Error Handling
1. Trigger an error (e.g., invalid query)
2. **Expected**: Error message displays with markdown formatting

---

## Configuration Requirements

### Environment Variables

Ensure these are set in `backend/agent-orchestrator/.env`:

```bash
# Lark Configuration
LARK_APP_ID=<your-app-id>
LARK_APP_SECRET=<your-app-secret>
LARK_DOMAIN=https://open.larksuite.com
LARK_OAUTH_REDIRECT_URI=http://103.93.220.133:8020/oauth/callback

# Redis Configuration
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
REDIS_SESSION_TTL=86400  # 24 hours
```

### Service Dependencies

1. **Redis**: Must be running for session persistence
   ```bash
   systemctl start redis
   systemctl enable redis  # Auto-start on boot
   ```

2. **Agent Orchestrator**: Must have access to Redis
   ```bash
   cd backend/agent-orchestrator
   python -m pip install redis  # Ensure redis-py is installed
   ```

---

## Deployment Checklist

- [ ] Redis service is running and accessible
- [ ] Environment variables are configured
- [ ] Agent orchestrator service has been restarted
- [ ] Test authentication flow end-to-end
- [ ] Verify welcome card displays correctly
- [ ] Verify success card displays after OAuth
- [ ] Verify markdown rendering in agent responses
- [ ] Verify authentication persists across service restarts

---

## Rollback Plan

If issues occur, revert these files:
1. `backend/agent-orchestrator/app/services/lark_auth.py`
2. `backend/agent-orchestrator/app/api/webhooks.py`
3. `backend/agent-orchestrator/app/api/oauth.py`
4. `backend/agent-orchestrator/app/services/lark_client.py`
5. `backend/agent-orchestrator/app/services/nodes/response_builder.py`

Remove new file:
- `backend/agent-orchestrator/app/services/lark_card_builder.py`

Restart the service to apply rollback.

---

## Future Enhancements

1. **Session Management UI**: Add admin dashboard to view active sessions
2. **Session Analytics**: Track authentication patterns and session duration
3. **Card Templates**: Create more interactive cards for different scenarios
4. **Rich Notifications**: Use cards for important system notifications
5. **Interactive Buttons**: Add callback actions to cards (e.g., "Run Test", "View Details")

---

## References

- [Lark Message Content Guide](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/create)
- [Lark Interactive Cards](https://open.larksuite.com/document/ukTMukTMukTM/ugTNwUjL4UDM14CO1ATN)
- [Lark Markdown Syntax](https://open.larksuite.com/document/ukTMukTMukTM/uMDMxEjLzATMx4yMwETM)
- [Redis Session Storage](docs/chromadb_patterns.md)

---

## Author

Claude Code (AI Assistant)
Date: 2025-11-11
Version: 1.0
