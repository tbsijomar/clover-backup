#!/usr/bin/env python3
"""
Clear Test Data Script

This script clears Redis sessions and PostgreSQL data to enable fresh testing
of the Clover Agent in Lark messaging platform.

Usage:
    python clear_test_data.py [options]

Options:
    --redis-only      Clear only Redis data
    --db-only         Clear only PostgreSQL data
    --user USER_ID    Clear data for specific user only
    --dry-run         Show what would be deleted without actually deleting
    -y, --yes         Skip confirmation prompt
"""

import asyncio
import argparse
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.redis_store import redis_store
from app.services.redis_conversation_service import redis_conversation_service
from app.database import get_db_context
from app.models import UserProfile, UserSession, Conversation, Message
from sqlalchemy import delete


class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def clear_redis_data(user_id: str = None, dry_run: bool = False):
    """Clear Redis session data"""
    print(f"\n{Colors.HEADER}{'[DRY RUN] ' if dry_run else ''}Clearing Redis Data{Colors.ENDC}")
    print("=" * 60)
    
    try:
        redis_client = redis_store.redis_client
        
        if user_id:
            # Clear specific user data
            print(f"{Colors.OKCYAN}Targeting user: {user_id}{Colors.ENDC}")
            
            # Find all keys for this user
            patterns = [
                f"conversation:*:{user_id}:*",
                f"conversation:*:*:{user_id}",
                f"profiling:*:{user_id}:*",
                f"profiling:*:*:{user_id}",
                f"lock:*:{user_id}:*",
                f"lock:*:*:{user_id}",
                f"clover:session:{user_id}",
                f"clover:*:{user_id}",
            ]
            
            total_deleted = 0
            for pattern in patterns:
                keys = []
                for key in redis_client.scan_iter(match=pattern):
                    keys.append(key)
                
                if keys:
                    print(f"  Found {len(keys)} keys matching '{pattern}'")
                    if not dry_run:
                        deleted = redis_client.delete(*keys)
                        total_deleted += deleted
                        print(f"  {Colors.OKGREEN}✓ Deleted {deleted} keys{Colors.ENDC}")
                    else:
                        print(f"  {Colors.WARNING}[DRY RUN] Would delete {len(keys)} keys{Colors.ENDC}")
                        for key in keys[:5]:  # Show first 5 keys
                            print(f"    - {key}")
                        if len(keys) > 5:
                            print(f"    ... and {len(keys) - 5} more")
            
            if not dry_run and total_deleted > 0:
                print(f"\n{Colors.OKGREEN}✓ Total deleted: {total_deleted} keys{Colors.ENDC}")
            elif total_deleted == 0:
                print(f"\n{Colors.WARNING}No Redis keys found for user {user_id}{Colors.ENDC}")
        else:
            # Clear all conversation and profiling data
            patterns = [
                "conversation:*",
                "profiling:*",
                "lock:*",
                "clover:session:*",
            ]
            
            total_deleted = 0
            for pattern in patterns:
                keys = []
                for key in redis_client.scan_iter(match=pattern):
                    keys.append(key)
                
                if keys:
                    print(f"  Found {len(keys)} keys matching '{pattern}'")
                    if not dry_run:
                        deleted = redis_client.delete(*keys)
                        total_deleted += deleted
                        print(f"  {Colors.OKGREEN}✓ Deleted {deleted} keys{Colors.ENDC}")
                    else:
                        print(f"  {Colors.WARNING}[DRY RUN] Would delete {len(keys)} keys{Colors.ENDC}")
                        # Show sample keys
                        for key in keys[:3]:
                            print(f"    - {key}")
                        if len(keys) > 3:
                            print(f"    ... and {len(keys) - 3} more")
            
            if not dry_run and total_deleted > 0:
                print(f"\n{Colors.OKGREEN}✓ Total deleted: {total_deleted} keys{Colors.ENDC}")
            elif total_deleted == 0:
                print(f"\n{Colors.WARNING}No Redis keys found matching patterns{Colors.ENDC}")
        
        return True
    except Exception as e:
        print(f"{Colors.FAIL}✗ Error clearing Redis data: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
        return False


def clear_postgresql_data(user_id: str = None, dry_run: bool = False):
    """Clear PostgreSQL conversation and profile data"""
    print(f"\n{Colors.HEADER}{'[DRY RUN] ' if dry_run else ''}Clearing PostgreSQL Data{Colors.ENDC}")
    print("=" * 60)
    
    try:
        with get_db_context() as db:
            if user_id:
                # Clear specific user data
                print(f"{Colors.OKCYAN}Targeting user: {user_id}{Colors.ENDC}")
                
                # Count records before deletion
                from sqlalchemy import select, func
                
                # First, get the user_session for this user_id
                session_result = db.execute(
                    select(UserSession.id).where(UserSession.user_id == user_id)
                )
                session_ids = [row[0] for row in session_result]
                
                if not session_ids:
                    print(f"{Colors.WARNING}No user sessions found for user {user_id}{Colors.ENDC}")
                    return True
                
                print(f"  Found {len(session_ids)} user session(s) for user {user_id}")
                
                # Count user profiles
                profile_count = db.execute(
                    select(func.count()).select_from(UserProfile).where(UserProfile.user_session_id.in_(session_ids))
                ).scalar()
                
                # Count conversations for these sessions
                conversation_result = db.execute(
                    select(Conversation.id).where(Conversation.user_session_id.in_(session_ids))
                )
                conversation_ids = [row[0] for row in conversation_result]
                conversation_count = len(conversation_ids)
                
                # Count messages for these conversations
                message_count = 0
                if conversation_ids:
                    message_count = db.execute(
                        select(func.count()).select_from(Message).where(Message.conversation_id.in_(conversation_ids))
                    ).scalar()
                
                print(f"  User Profiles: {profile_count}")
                print(f"  User Sessions: {len(session_ids)}")
                print(f"  Conversations: {conversation_count}")
                print(f"  Messages: {message_count}")
                
                if not dry_run:
                    # Delete in order to respect foreign key constraints
                    # 1. Delete messages first (references conversations)
                    if conversation_ids:
                        result = db.execute(
                            delete(Message).where(Message.conversation_id.in_(conversation_ids))
                        )
                        print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} messages{Colors.ENDC}")
                    
                    # 2. Delete conversations
                    if session_ids:
                        result = db.execute(
                            delete(Conversation).where(Conversation.user_session_id.in_(session_ids))
                        )
                        print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} conversations{Colors.ENDC}")
                    
                    # 3. Delete user profiles
                    if session_ids:
                        result = db.execute(
                            delete(UserProfile).where(UserProfile.user_session_id.in_(session_ids))
                        )
                        print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} user profiles{Colors.ENDC}")
                    
                    # 4. Delete user sessions
                    result = db.execute(
                        delete(UserSession).where(UserSession.user_id == user_id)
                    )
                    print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} user sessions{Colors.ENDC}")
                    
                    db.commit()
                    print(f"\n{Colors.OKGREEN}✓ Database cleared for user {user_id}{Colors.ENDC}")
                else:
                    print(f"\n{Colors.WARNING}[DRY RUN] Would delete all data for user {user_id}{Colors.ENDC}")
            else:
                # Clear all data
                from sqlalchemy import select, func
                
                profile_count = db.execute(select(func.count()).select_from(UserProfile)).scalar()
                session_count = db.execute(select(func.count()).select_from(UserSession)).scalar()
                conversation_count = db.execute(select(func.count()).select_from(Conversation)).scalar()
                message_count = db.execute(select(func.count()).select_from(Message)).scalar()
                
                print(f"  User Profiles: {profile_count}")
                print(f"  User Sessions: {session_count}")
                print(f"  Conversations: {conversation_count}")
                print(f"  Messages: {message_count}")
                
                if not dry_run:
                    # Delete all in order
                    # 1. Delete messages first
                    result = db.execute(delete(Message))
                    print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} messages{Colors.ENDC}")
                    
                    # 2. Delete conversations
                    result = db.execute(delete(Conversation))
                    print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} conversations{Colors.ENDC}")
                    
                    # 3. Delete user sessions
                    result = db.execute(delete(UserSession))
                    print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} user sessions{Colors.ENDC}")
                    
                    # 4. Delete user profiles
                    result = db.execute(delete(UserProfile))
                    print(f"  {Colors.OKGREEN}✓ Deleted {result.rowcount} user profiles{Colors.ENDC}")
                    
                    db.commit()
                    print(f"\n{Colors.OKGREEN}✓ All conversation data cleared from database{Colors.ENDC}")
                else:
                    print(f"\n{Colors.WARNING}[DRY RUN] Would delete all conversation data{Colors.ENDC}")
        
        return True
    except Exception as e:
        print(f"{Colors.FAIL}✗ Error clearing PostgreSQL data: {e}{Colors.ENDC}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Clear Redis sessions and PostgreSQL data for fresh testing"
    )
    parser.add_argument(
        "--redis-only",
        action="store_true",
        help="Clear only Redis data"
    )
    parser.add_argument(
        "--db-only",
        action="store_true",
        help="Clear only PostgreSQL data"
    )
    parser.add_argument(
        "--user",
        type=str,
        help="Clear data for specific user ID only"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting"
    )
    parser.add_argument(
        "-y", "--yes",
        action="store_true",
        help="Skip confirmation prompt"
    )
    
    args = parser.parse_args()
    
    # Print header
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*60}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}  Clover Agent - Clear Test Data{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'='*60}{Colors.ENDC}")
    
    if args.dry_run:
        print(f"{Colors.WARNING}\n⚠️  DRY RUN MODE - No data will be deleted{Colors.ENDC}")
    
    # Determine what to clear
    clear_redis = not args.db_only
    clear_db = not args.redis_only
    
    # Show what will be cleared
    print(f"\n{Colors.BOLD}Scope:{Colors.ENDC}")
    if args.user:
        print(f"  Target: {Colors.OKCYAN}User {args.user} only{Colors.ENDC}")
    else:
        print(f"  Target: {Colors.WARNING}ALL USERS{Colors.ENDC}")
    
    print(f"\n{Colors.BOLD}Actions:{Colors.ENDC}")
    if clear_redis:
        print(f"  • Clear Redis sessions and profiling data")
    if clear_db:
        print(f"  • Clear PostgreSQL profiles, sessions, and conversations")
    
    # Confirmation
    if not args.yes and not args.dry_run:
        print(f"\n{Colors.WARNING}⚠️  WARNING: This action cannot be undone!{Colors.ENDC}")
        response = input(f"\n{Colors.BOLD}Continue? (yes/no): {Colors.ENDC}").strip().lower()
        if response not in ['yes', 'y']:
            print(f"\n{Colors.WARNING}Cancelled by user{Colors.ENDC}")
            return
    
    # Execute clearing operations
    success = True
    
    if clear_redis:
        # Run synchronous Redis operation
        success = clear_redis_data(user_id=args.user, dry_run=args.dry_run) and success
    
    if clear_db:
        # Run synchronous DB operation
        success = clear_postgresql_data(user_id=args.user, dry_run=args.dry_run) and success
    
    # Final summary
    print(f"\n{Colors.BOLD}{'='*60}{Colors.ENDC}")
    if success:
        if args.dry_run:
            print(f"{Colors.OKBLUE}✓ Dry run completed - no data was deleted{Colors.ENDC}")
        else:
            print(f"{Colors.OKGREEN}✓ Test data cleared successfully!{Colors.ENDC}")
            print(f"\n{Colors.OKCYAN}You can now test the Clover Agent with fresh interactions.{Colors.ENDC}")
    else:
        print(f"{Colors.FAIL}✗ Some operations failed - check errors above{Colors.ENDC}")
    print(f"{Colors.BOLD}{'='*60}{Colors.ENDC}\n")
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
