"""
Script to verify that refresh tokens are being stored properly in the database
Run this after a user completes OAuth authorization
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.database import get_db_context
from app.models import UserSession
from datetime import datetime


def verify_refresh_tokens():
    """Check all user sessions for refresh token storage"""
    
    print("=" * 80)
    print("LARK REFRESH TOKEN VERIFICATION")
    print("=" * 80)
    print()
    
    with get_db_context() as db:
        sessions = db.query(UserSession).all()
        
        if not sessions:
            print("❌ No user sessions found in database")
            return
        
        print(f"Found {len(sessions)} user session(s):\n")
        
        has_refresh_token_count = 0
        missing_refresh_token_count = 0
        
        for session in sessions:
            has_refresh = bool(session.lark_refresh_token)
            has_access = bool(session.lark_access_token)
            
            # Status emoji
            status = "✅" if has_refresh else "❌"
            
            print(f"{status} User ID: {session.user_id}")
            print(f"   User Role: {session.user_role}")
            print(f"   Has Access Token: {has_access}")
            print(f"   Has Refresh Token: {has_refresh}")
            
            if session.token_expires_at:
                now = datetime.utcnow()
                if session.token_expires_at > now:
                    time_left = session.token_expires_at - now
                    hours = time_left.total_seconds() / 3600
                    print(f"   Token Expires In: {hours:.1f} hours")
                else:
                    print(f"   Token Expired: {session.token_expires_at}")
            else:
                print(f"   Token Expires At: Not set")
            
            print(f"   Last Active: {session.last_active_at}")
            print(f"   Created: {session.created_at}")
            
            if has_refresh:
                has_refresh_token_count += 1
            else:
                missing_refresh_token_count += 1
                print(f"   ⚠️  WARNING: User will need to re-authenticate when access token expires!")
            
            print()
        
        # Summary
        print("=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"✅ Sessions with refresh token: {has_refresh_token_count}")
        print(f"❌ Sessions missing refresh token: {missing_refresh_token_count}")
        print()
        
        if missing_refresh_token_count > 0:
            print("⚠️  ACTION REQUIRED:")
            print("   1. Verify 'offline_access' is enabled in Lark Developer Console")
            print("   2. Verify 'Refresh user_access_token' is enabled in Security Settings")
            print("   3. Publish the application in Lark Developer Console")
            print("   4. Have affected users re-authorize by sending /start to the bot")
            print()


def check_specific_user(user_id: str):
    """Check refresh token for a specific user"""
    
    print("=" * 80)
    print(f"CHECKING USER: {user_id}")
    print("=" * 80)
    print()
    
    with get_db_context() as db:
        session = db.query(UserSession).filter(UserSession.user_id == user_id).first()
        
        if not session:
            print(f"❌ No session found for user {user_id}")
            return
        
        print(f"Session ID: {session.id}")
        print(f"User Role: {session.user_role}")
        print()
        
        # Check access token
        if session.lark_access_token:
            print("✅ Access Token: Present")
            print(f"   Length: {len(session.lark_access_token)} characters")
        else:
            print("❌ Access Token: Missing")
        
        # Check refresh token
        if session.lark_refresh_token:
            print("✅ Refresh Token: Present")
            print(f"   Length: {len(session.lark_refresh_token)} characters")
        else:
            print("❌ Refresh Token: Missing")
            print()
            print("⚠️  This user will need to re-authenticate when access token expires!")
        
        # Check expiration
        print()
        if session.token_expires_at:
            now = datetime.utcnow()
            if session.token_expires_at > now:
                time_left = session.token_expires_at - now
                hours = time_left.total_seconds() / 3600
                minutes = (time_left.total_seconds() % 3600) / 60
                print(f"Token Expires At: {session.token_expires_at} UTC")
                print(f"Time Remaining: {int(hours)}h {int(minutes)}m")
            else:
                print(f"❌ Token Expired At: {session.token_expires_at} UTC")
        else:
            print("⚠️  Token Expiration: Not set")
        
        # User metadata
        print()
        print("User Metadata:")
        if session.user_metadata:
            for key, value in session.user_metadata.items():
                if key not in ['avatar_url', 'avatar_thumb', 'avatar_middle', 'avatar_big']:
                    print(f"   {key}: {value}")
        else:
            print("   No metadata")
        
        print()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        user_id = sys.argv[1]
        check_specific_user(user_id)
    else:
        verify_refresh_tokens()
