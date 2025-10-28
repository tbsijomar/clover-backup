"""
Pytest configuration and fixtures for authentication tests.

This module provides fixtures for:
- Database setup/teardown with test isolation
- FastAPI test client
- Test user creation and management
- Authentication token generation
- Automatic CSV test results updater
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from typing import Generator, Dict
from uuid import uuid4

from app.main import app
from app.database import Base, get_db
from app.models import User, UserRole, UserStatus
from app.auth import hash_password, create_access_token, create_refresh_token

# Import CSV updater plugin
pytest_plugins = ['tests.csv_updater']


# ==================== Database Fixtures ====================

@pytest.fixture(scope="function")
def test_db() -> Generator[Session, None, None]:
    """
    Create a clean test database for each test function.
    Uses in-memory SQLite for fast, isolated tests.
    """
    # Create in-memory SQLite database
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db: Session) -> TestClient:
    """
    Create a FastAPI test client with test database override.
    """
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


# ==================== User Fixtures ====================

@pytest.fixture(scope="function")
def test_user_data() -> Dict[str, str]:
    """
    Standard test user data.
    """
    return {
        "email": "testuser@example.com",
        "password": "TestPass123",
        "full_name": "Test User",
        "role": UserRole.FC,
        "status": UserStatus.ACTIVE,
    }


@pytest.fixture(scope="function")
def admin_user_data() -> Dict[str, str]:
    """
    Admin user data for testing admin-specific functionality.
    """
    return {
        "email": input("Enter admin email for tests: "),
        "password": input("Enter admin password for tests: "),
        "full_name": "Admin User",
        "role": UserRole.ADMIN,
        "status": UserStatus.ACTIVE,
        "id": str(uuid4())
    }


@pytest.fixture(scope="function")
def inactive_user_data() -> Dict[str, str]:
    """
    Inactive user data for testing status checks.
    """
    return {
        "email": "inactive@example.com",
        "password": "InactivePass123",
        "full_name": "Inactive User",
        "role": UserRole.FC,
        "status": UserStatus.INACTIVE,
    }


@pytest.fixture(scope="function")
def pending_user_data() -> Dict[str, str]:
    """
    Pending user data for testing status checks.
    """
    return {
        "email": "pending@example.com",
        "password": "PendingPass123",
        "full_name": "Pending User",
        "role": UserRole.FC,
        "status": UserStatus.PENDING,
    }


@pytest.fixture(scope="function")
def test_user(test_db: Session, test_user_data: Dict) -> User:
    """
    Create and return a standard test user in the database.
    """
    user = User(
        email=test_user_data["email"],
        password_hash=hash_password(test_user_data["password"]),
        full_name=test_user_data["full_name"],
        role=test_user_data["role"],
        status=test_user_data["status"],
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def admin_user(test_db: Session, admin_user_data: Dict) -> User:
    """
    Create and return an admin user in the database.
    """
    user = User(
        email=admin_user_data["email"],
        password_hash=hash_password(admin_user_data["password"]),
        full_name=admin_user_data["full_name"],
        role=admin_user_data["role"],
        status=admin_user_data["status"],
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def inactive_user(test_db: Session, inactive_user_data: Dict) -> User:
    """
    Create and return an inactive user in the database.
    """
    user = User(
        email=inactive_user_data["email"],
        password_hash=hash_password(inactive_user_data["password"]),
        full_name=inactive_user_data["full_name"],
        role=inactive_user_data["role"],
        status=inactive_user_data["status"],
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def pending_user(test_db: Session, pending_user_data: Dict) -> User:
    """
    Create and return a pending user in the database.
    """
    user = User(
        email=pending_user_data["email"],
        password_hash=hash_password(pending_user_data["password"]),
        full_name=pending_user_data["full_name"],
        role=pending_user_data["role"],
        status=pending_user_data["status"],
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def user_without_password(test_db: Session) -> User:
    """
    Create a user without password hash (Lark-only user).
    """
    user = User(
        email="larkuser@example.com",
        password_hash=None,
        full_name="Lark User",
        role=UserRole.FC,
        status=UserStatus.ACTIVE,
        lark_user_id="lark_123456",
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


# ==================== Token Fixtures ====================

@pytest.fixture(scope="function")
def test_access_token(test_user: User) -> str:
    """
    Generate a valid access token for test user.
    """
    return create_access_token(
        data={"sub": test_user.email, "role": test_user.role.value},
        expires_delta=timedelta(minutes=30)
    )


@pytest.fixture(scope="function")
def test_refresh_token(test_user: User) -> str:
    """
    Generate a valid refresh token for test user.
    """
    return create_refresh_token(
        data={"sub": test_user.email},
        expires_delta=timedelta(days=7)
    )


@pytest.fixture(scope="function")
def admin_access_token(admin_user: User) -> str:
    """
    Generate a valid access token for admin user.
    """
    return create_access_token(
        data={"sub": admin_user.email, "role": admin_user.role.value},
        expires_delta=timedelta(minutes=30)
    )


@pytest.fixture(scope="function")
def expired_access_token(test_user: User) -> str:
    """
    Generate an expired access token for testing.
    """
    return create_access_token(
        data={"sub": test_user.email, "role": test_user.role.value},
        expires_delta=timedelta(minutes=-30)  # Expired 30 minutes ago
    )


@pytest.fixture(scope="function")
def expired_refresh_token(test_user: User) -> str:
    """
    Generate an expired refresh token for testing.
    """
    return create_refresh_token(
        data={"sub": test_user.email},
        expires_delta=timedelta(days=-1)  # Expired 1 day ago
    )


# ==================== Helper Fixtures ====================

@pytest.fixture(scope="function")
def auth_headers(test_access_token: str) -> Dict[str, str]:
    """
    Generate authorization headers with bearer token.
    """
    return {"Authorization": f"Bearer {test_access_token}"}


@pytest.fixture(scope="function")
def admin_auth_headers(admin_access_token: str) -> Dict[str, str]:
    """
    Generate authorization headers with admin bearer token.
    """
    return {"Authorization": f"Bearer {admin_access_token}"}


# ==================== Test Data Fixtures ====================

@pytest.fixture(scope="function")
def valid_password() -> str:
    """Valid password meeting all requirements."""
    return "ValidPass123"


@pytest.fixture(scope="function")
def weak_passwords() -> Dict[str, str]:
    """Dictionary of weak passwords for testing validation."""
    return {
        "too_short": "Pass1",
        "no_uppercase": "password123",
        "no_lowercase": "PASSWORD123",
        "no_digit": "Password",
        "no_special": "Password123",
    }


@pytest.fixture(scope="function")
def invalid_emails() -> list:
    """List of invalid email formats for testing."""
    return [
        "notanemail",
        "@example.com",
        "user@",
        "user @example.com",
        "user@example",
    ]


@pytest.fixture(scope="function")
def valid_emails() -> list:
    """List of valid email formats for testing."""
    return [
        "user@example.com",
        "user.name@example.com",
        "user+tag@example.co.uk",
        "user123@subdomain.example.com",
    ]
