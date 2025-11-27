#!/usr/bin/env python3
"""
Test script for Redis authentication persistence
Verifies that user sessions are properly stored and retrieved from Redis
"""
import asyncio
import sys
from pathlib import Path

# Add the app directory to the path
sys.path.insert(0, str(Path(__file__).parent))

from app.config import settings
from app.services.redis_store import redis_store


async def test_redis_connection():
    """Test basic Redis connectivity"""
    print("Testing Redis connection...")
    print(f"Redis Host: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
    print(f"Redis DB: {settings.REDIS_DB}")
    print(f"Session TTL: {settings.REDIS_SESSION_TTL}s")

    try:
        health = redis_store.health_check()
        if health["status"] == "healthy":
            print("✓ Redis connection successful!")
            print(f"  - Redis version: {health.get('redis_version')}")
            print(f"  - Memory used: {health.get('used_memory_human')}")
            print(f"  - Connected clients: {health.get('connected_clients')}")
            return True
        else:
            print(f"✗ Redis connection failed: {health.get('error')}")
            return False
    except Exception as e:
        print(f"✗ Error connecting to Redis: {e}")
        return False


async def test_session_storage():
    """Test session storage and retrieval"""
    print("\nTesting session storage...")

    test_user_id = "test_user_123"
    test_session_data = {
        "access_token": "test_token_abc123",
        "refresh_token": "test_refresh_xyz789",
        "expires_in": 3600,
        "user_info": {
            "name": "Test User",
            "email": "test@example.com"
        }
    }

    try:
        # Store session
        print(f"Storing session for user: {test_user_id}")
        success = redis_store.store_session(
            user_id=test_user_id,
            access_token=test_session_data["access_token"],
            refresh_token=test_session_data["refresh_token"],
            expires_in=test_session_data["expires_in"],
            user_info=test_session_data["user_info"]
        )

        if not success:
            print("✗ Failed to store session")
            return False

        print("✓ Session stored successfully")

        # Check authentication
        print(f"Checking if user is authenticated...")
        is_authenticated = redis_store.is_authenticated(test_user_id)

        if is_authenticated:
            print("✓ User is authenticated")
        else:
            print("✗ User is not authenticated")
            return False

        # Retrieve session
        print(f"Retrieving session...")
        session = redis_store.get_session(test_user_id)

        if session:
            print("✓ Session retrieved successfully")
            print(f"  - Access token: {session.get('access_token')[:20]}...")
            print(f"  - User name: {session.get('user_info', {}).get('name')}")
        else:
            print("✗ Failed to retrieve session")
            return False

        # Clean up
        print(f"Cleaning up test session...")
        redis_store.delete_session(test_user_id)
        print("✓ Test session deleted")

        return True

    except Exception as e:
        print(f"✗ Error during session test: {e}")
        return False


async def test_lark_auth_integration():
    """Test lark_auth service integration with Redis"""
    print("\nTesting lark_auth service integration...")

    try:
        from app.services.lark_auth import lark_auth_service

        test_user_id = "integration_test_user"

        # Test is_user_authenticated (should be False initially)
        print(f"Checking authentication for new user...")
        is_auth = lark_auth_service.is_user_authenticated(test_user_id)

        if not is_auth:
            print("✓ New user correctly identified as not authenticated")
        else:
            print("✗ New user incorrectly identified as authenticated")
            return False

        # Store a session
        print(f"Storing session via lark_auth_service...")
        lark_auth_service.store_user_session(
            user_id=test_user_id,
            access_token="test_integration_token",
            refresh_token="test_integration_refresh",
            expires_in=7200,
            user_info={"name": "Integration Test User"}
        )
        print("✓ Session stored")

        # Check authentication again
        print(f"Checking authentication after storing session...")
        is_auth = lark_auth_service.is_user_authenticated(test_user_id)

        if is_auth:
            print("✓ User correctly identified as authenticated")
        else:
            print("✗ User incorrectly identified as not authenticated")
            return False

        # Get session
        print(f"Retrieving session via lark_auth_service...")
        session = lark_auth_service.get_user_session(test_user_id)

        if session and session.get("access_token") == "test_integration_token":
            print("✓ Session retrieved successfully")
            print(f"  - User: {session.get('user_info', {}).get('name')}")
        else:
            print("✗ Session retrieval failed or incorrect data")
            return False

        # Clean up
        redis_store.delete_session(test_user_id)
        print("✓ Test session cleaned up")

        return True

    except Exception as e:
        print(f"✗ Error during integration test: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests"""
    print("=" * 60)
    print("Clover Bot Authentication & Redis Integration Tests")
    print("=" * 60)

    results = []

    # Test 1: Redis Connection
    result1 = await test_redis_connection()
    results.append(("Redis Connection", result1))

    if not result1:
        print("\n⚠ Redis is not available. Skipping other tests.")
        return False

    # Test 2: Session Storage
    result2 = await test_session_storage()
    results.append(("Session Storage", result2))

    # Test 3: Lark Auth Integration
    result3 = await test_lark_auth_integration()
    results.append(("Lark Auth Integration", result3))

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    for test_name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name}: {status}")

    all_passed = all(result for _, result in results)

    print("\n" + "=" * 60)
    if all_passed:
        print("All tests PASSED! ✓")
        print("\nThe authentication system is ready for production.")
        print("\nNext steps:")
        print("1. Restart the agent-orchestrator service")
        print("2. Test the bot in Lark by sending a message")
        print("3. Verify the welcome card appears")
        print("4. Complete OAuth and verify the success card")
        print("5. Send another message and verify no re-auth is needed")
    else:
        print("Some tests FAILED! ✗")
        print("\nPlease check the errors above and fix any issues.")
        print("\nCommon issues:")
        print("- Redis service not running: sudo systemctl start redis")
        print("- Redis connection settings incorrect in .env")
        print("- Redis permissions issue")
    print("=" * 60)

    return all_passed


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
