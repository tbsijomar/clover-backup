"""
Test script to verify refresh token functionality
This script will test if a user's access token can be refreshed
"""
import sys
import os
import asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.lark_auth import lark_auth_service
from app.database import get_db_context
from app.models import UserSession


async def test_refresh_token(user_id: str):
    """Test refreshing a user's access token"""
    
    print("=" * 80)
    print(f"TESTING TOKEN REFRESH FOR USER: {user_id}")
    print("=" * 80)
    print()
    
    # First, check if user has a refresh token
    with get_db_context() as db:
        session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
        
        if not session:
            print(f"❌ No session found for user {user_id}")
            print("   User needs to authorize first by sending /start to the bot")
            return
        
        print(f"Current Session Status:")
        print(f"   Has Access Token: {bool(session.lark_access_token)}")
        print(f"   Has Refresh Token: {bool(session.lark_refresh_token)}")
        
        if session.token_expires_at:
            from datetime import datetime
            now = datetime.utcnow()
            if session.token_expires_at > now:
                time_left = session.token_expires_at - now
                hours = time_left.total_seconds() / 3600
                print(f"   Token Expires In: {hours:.1f} hours")
            else:
                print(f"   Token Expired: {session.token_expires_at}")
        
        print()
        
        if not session.lark_refresh_token:
            print("❌ Cannot test refresh: No refresh token stored")
            print()
            print("⚠️  ACTION REQUIRED:")
            print("   1. Ensure 'offline_access' scope is enabled in Lark Developer Console")
            print("   2. Have user re-authorize by sending /start to the bot")
            return
    
    # Test the refresh
    print("🔄 Attempting to refresh access token...")
    print()
    
    success = await lark_auth_service.refresh_user_token(user_id)
    
    print()
    if success:
        print("✅ Token refresh SUCCESSFUL!")
        print()
        
        # Check updated tokens
        with get_db_context() as db:
            session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
            
            print("Updated Session Status:")
            print(f"   Has Access Token: {bool(session.lark_access_token)}")
            print(f"   Has Refresh Token: {bool(session.lark_refresh_token)}")
            
            if session.token_expires_at:
                from datetime import datetime
                now = datetime.utcnow()
                if session.token_expires_at > now:
                    time_left = session.token_expires_at - now
                    hours = time_left.total_seconds() / 3600
                    print(f"   Token Expires In: {hours:.1f} hours")
            
            print()
            print("✅ Automatic token refresh is working correctly!")
            print("   Users will not need to re-authenticate when tokens expire.")
    else:
        print("❌ Token refresh FAILED!")
        print()
        print("⚠️  Possible causes:")
        print("   1. Refresh token is invalid or expired (> 365 days old)")
        print("   2. Lark API configuration issue")
        print("   3. Network connectivity issue")
        print()
        print("Check the application logs for more details.")
        print("User will need to re-authorize by sending /start to the bot.")
    
    print()


async def list_users_for_testing():
    """List all users with sessions"""
    
    print("=" * 80)
    print("AVAILABLE USERS FOR TESTING")
    print("=" * 80)
    print()
    
    with get_db_context() as db:
        sessions = db.query(UserSession).all()
        
        if not sessions:
            print("❌ No user sessions found in database")
            print("   Have a user authorize by sending /start to the bot first")
            return
        
        for i, session in enumerate(sessions, 1):
            has_refresh = "✅" if session.lark_refresh_token else "❌"
            print(f"{i}. {has_refresh} {session.user_id} ({session.user_role})")
        
        print()
        print(f"Found {len(sessions)} user(s)")
        print()
        print("To test refresh for a user, run:")
        print("   python verify_refresh_tokens.py <user_id>")
    
    print()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        user_id = sys.argv[1]
        asyncio.run(test_refresh_token(user_id))
    else:
        print()
        print("Usage: python test_token_refresh.py <user_id>")
        print()
        print("To see available users, run:")
        print("   python verify_refresh_tokens.py")
        print()
        asyncio.run(list_users_for_testing())
