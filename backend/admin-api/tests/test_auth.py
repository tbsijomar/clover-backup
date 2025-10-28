"""
Comprehensive test suite for authentication routes.

Test Coverage:
- POST /auth/login - User authentication
- POST /auth/refresh - Token refresh
- POST /auth/forgot-password - Password reset request
- POST /auth/reset-password - Password reset completion
- POST /auth/change-password - Password change for authenticated users
- GET /auth/me - Current user information
- POST /auth/logout - User logout

Each test includes:
- Test case ID in format CL-AUTHAPI-XXX
- Clear test scenario description
- Appropriate assertions
- Edge case coverage
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models import User, UserStatus, UserRole
from app.auth import create_password_reset_token, hash_password


# ==================== LOGIN TESTS ====================

class TestLogin:
    """Test suite for POST /auth/login endpoint"""
    
    def test_CL_AUTHAPI_001_successful_login_with_valid_credentials(
        self, client: TestClient, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-001: Successful login with valid credentials
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
                "remember_me": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert "user" in data
        
        # Verify user data
        assert data["user"]["email"] == test_user_data["email"]
        assert data["user"]["role"] == test_user_data["role"].value
        assert data["user"]["status"] == test_user_data["status"].value
    
    def test_CL_AUTHAPI_002_successful_login_with_remember_me(
        self, client: TestClient, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-002: Successful login with remember_me flag
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
                "remember_me": True
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    def test_CL_AUTHAPI_003_login_fails_with_invalid_email(
        self, client: TestClient, test_user: User
    ):
        """
        CL-AUTHAPI-003: Login fails with non-existent email
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "SomePassword123",
                "remember_me": False
            }
        )
        
        assert response.status_code == 401
        assert "detail" in response.json()
        assert "Incorrect email or password" in response.json()["detail"]
    
    def test_CL_AUTHAPI_004_login_fails_with_invalid_password(
        self, client: TestClient, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-004: Login fails with incorrect password
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": "WrongPassword123",
                "remember_me": False
            }
        )
        
        assert response.status_code == 401
        assert "Incorrect email or password" in response.json()["detail"]
    
    def test_CL_AUTHAPI_005_login_fails_with_inactive_user(
        self, client: TestClient, inactive_user: User, inactive_user_data: dict
    ):
        """
        CL-AUTHAPI-005: Login fails for inactive user account
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": inactive_user_data["email"],
                "password": inactive_user_data["password"],
                "remember_me": False
            }
        )
        
        assert response.status_code == 403
        assert "inactive" in response.json()["detail"].lower()
    
    def test_CL_AUTHAPI_006_login_fails_with_pending_user(
        self, client: TestClient, pending_user: User, pending_user_data: dict
    ):
        """
        CL-AUTHAPI-006: Login fails for pending user account
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": pending_user_data["email"],
                "password": pending_user_data["password"],
                "remember_me": False
            }
        )
        
        assert response.status_code == 403
        assert "pending" in response.json()["detail"].lower()
    
    def test_CL_AUTHAPI_007_login_fails_with_user_without_password(
        self, client: TestClient, user_without_password: User
    ):
        """
        CL-AUTHAPI-007: Login fails for Lark-only user (no password)
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": user_without_password.email,
                "password": "AnyPassword123",
                "remember_me": False
            }
        )
        
        assert response.status_code == 401
        assert "Incorrect email or password" in response.json()["detail"]
    
    def test_CL_AUTHAPI_008_login_fails_with_invalid_email_format(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-008: Login fails with invalid email format
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "not-an-email",
                "password": "Password123",
                "remember_me": False
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_CL_AUTHAPI_009_login_fails_with_short_password(
        self, client: TestClient, test_user_data: dict
    ):
        """
        CL-AUTHAPI-009: Login fails with password shorter than 6 characters
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": "Short",
                "remember_me": False
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_CL_AUTHAPI_010_login_fails_with_missing_email(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-010: Login fails with missing email field
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "password": "Password123",
                "remember_me": False
            }
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_011_login_fails_with_missing_password(
        self, client: TestClient, test_user_data: dict
    ):
        """
        CL-AUTHAPI-011: Login fails with missing password field
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "remember_me": False
            }
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_012_login_with_admin_role(
        self, client: TestClient, admin_user: User, admin_user_data: dict
    ):
        """
        CL-AUTHAPI-012: Successful login with admin role
        """
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": admin_user_data["email"],
                "password": admin_user_data["password"],
                "remember_me": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["user"]["role"] == "admin"
        assert data["user"]["email"] == admin_user_data["email"]


# ==================== REFRESH TOKEN TESTS ====================

class TestRefreshToken:
    """Test suite for POST /auth/refresh endpoint"""
    
    def test_CL_AUTHAPI_013_successful_token_refresh(
        self, client: TestClient, test_user: User, test_refresh_token: str
    ):
        """
        CL-AUTHAPI-013: Successfully refresh access token with valid refresh token
        """
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": test_refresh_token}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert data["access_token"] != test_refresh_token
    
    def test_CL_AUTHAPI_014_refresh_fails_with_expired_token(
        self, client: TestClient, test_user: User, expired_refresh_token: str
    ):
        """
        CL-AUTHAPI-014: Token refresh fails with expired refresh token
        """
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": expired_refresh_token}
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_015_refresh_fails_with_invalid_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-015: Token refresh fails with invalid token format
        """
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.here"}
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_016_refresh_fails_with_access_token(
        self, client: TestClient, test_access_token: str
    ):
        """
        CL-AUTHAPI-016: Token refresh fails when using access token instead of refresh token
        """
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": test_access_token}
        )
        
        assert response.status_code == 401
        assert "Invalid token type" in response.json()["detail"]
    
    def test_CL_AUTHAPI_017_refresh_fails_with_missing_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-017: Token refresh fails with missing refresh_token field
        """
        response = client.post(
            "/api/v1/auth/refresh",
            json={}
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_018_refresh_fails_with_inactive_user(
        self, client: TestClient, test_db: Session, test_user: User, test_refresh_token: str
    ):
        """
        CL-AUTHAPI-018: Token refresh fails when user becomes inactive
        """
        # Deactivate user
        test_user.status = UserStatus.INACTIVE
        test_db.commit()
        
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": test_refresh_token}
        )
        
        assert response.status_code == 403
        assert "inactive" in response.json()["detail"].lower()
    
    def test_CL_AUTHAPI_019_refresh_fails_with_deleted_user(
        self, client: TestClient, test_db: Session, test_user: User, test_refresh_token: str
    ):
        """
        CL-AUTHAPI-019: Token refresh fails when user is deleted
        """
        # Delete user
        test_db.delete(test_user)
        test_db.commit()
        
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": test_refresh_token}
        )
        
        assert response.status_code == 401
        assert "User not found" in response.json()["detail"]


# ==================== FORGOT PASSWORD TESTS ====================

class TestForgotPassword:
    """Test suite for POST /auth/forgot-password endpoint"""
    
    def test_CL_AUTHAPI_020_forgot_password_with_valid_email(
        self, client: TestClient, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-020: Successfully request password reset for existing user
        """
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": test_user_data["email"]}
        )
        
        assert response.status_code == 200
        assert "message" in response.json()
        assert "password reset" in response.json()["message"].lower()
    
    def test_CL_AUTHAPI_021_forgot_password_with_nonexistent_email(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-021: Password reset request with non-existent email (security: same response)
        """
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nonexistent@example.com"}
        )
        
        # Should return success (don't reveal if email exists)
        assert response.status_code == 200
        assert "message" in response.json()
    
    def test_CL_AUTHAPI_022_forgot_password_with_invalid_email_format(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-022: Password reset fails with invalid email format
        """
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "not-an-email"}
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_023_forgot_password_with_missing_email(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-023: Password reset fails with missing email field
        """
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={}
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_024_forgot_password_stores_reset_token(
        self, client: TestClient, test_db: Session, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-024: Password reset request stores token in database
        """
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": test_user_data["email"]}
        )
        
        assert response.status_code == 200
        
        # Refresh user from database
        test_db.refresh(test_user)
        
        # Verify reset token was stored
        assert test_user.reset_token is not None
        assert len(test_user.reset_token) > 0


# ==================== RESET PASSWORD TESTS ====================

class TestResetPassword:
    """Test suite for POST /auth/reset-password endpoint"""
    
    def test_CL_AUTHAPI_025_successful_password_reset(
        self, client: TestClient, test_db: Session, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-025: Successfully reset password with valid token
        """
        # Generate reset token
        reset_token = create_password_reset_token(test_user.email)
        test_user.reset_token = reset_token
        test_db.commit()
        
        new_password = "NewPassword123"
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": new_password
            }
        )
        
        assert response.status_code == 200
        assert "success" in response.json()["message"].lower()
        
        # Verify password was changed
        test_db.refresh(test_user)
        assert test_user.reset_token is None
        
        # Verify can login with new password
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": new_password,
                "remember_me": False
            }
        )
        assert login_response.status_code == 200
    
    def test_CL_AUTHAPI_026_reset_password_fails_with_invalid_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-026: Password reset fails with invalid token
        """
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": "invalid.token.here",
                "new_password": "NewPassword123"
            }
        )
        
        assert response.status_code == 400
        assert "Invalid or expired" in response.json()["detail"]
    
    def test_CL_AUTHAPI_027_reset_password_fails_with_expired_token(
        self, client: TestClient, test_db: Session, test_user: User
    ):
        """
        CL-AUTHAPI-027: Password reset fails with expired token
        """
        # Create expired token (31 minutes ago, default expiry is 30 minutes)
        from app.auth import create_password_reset_token
        from jose import jwt
        from app.config import settings
        
        expired_payload = {
            "sub": test_user.email,
            "type": "reset",
            "exp": datetime.utcnow() - timedelta(minutes=31)
        }
        expired_token = jwt.encode(
            expired_payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": expired_token,
                "new_password": "NewPassword123"
            }
        )
        
        assert response.status_code == 400
    
    def test_CL_AUTHAPI_028_reset_password_fails_with_weak_password_no_uppercase(
        self, client: TestClient, test_db: Session, test_user: User
    ):
        """
        CL-AUTHAPI-028: Password reset fails with weak password (no uppercase)
        """
        reset_token = create_password_reset_token(test_user.email)
        test_user.reset_token = reset_token
        test_db.commit()
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": "password123"
            }
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_029_reset_password_fails_with_weak_password_no_lowercase(
        self, client: TestClient, test_db: Session, test_user: User
    ):
        """
        CL-AUTHAPI-029: Password reset fails with weak password (no lowercase)
        """
        reset_token = create_password_reset_token(test_user.email)
        test_user.reset_token = reset_token
        test_db.commit()
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": "PASSWORD123"
            }
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_030_reset_password_fails_with_weak_password_no_digit(
        self, client: TestClient, test_db: Session, test_user: User
    ):
        """
        CL-AUTHAPI-030: Password reset fails with weak password (no digit)
        """
        reset_token = create_password_reset_token(test_user.email)
        test_user.reset_token = reset_token
        test_db.commit()
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": "PasswordOnly"
            }
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_031_reset_password_fails_with_short_password(
        self, client: TestClient, test_db: Session, test_user: User
    ):
        """
        CL-AUTHAPI-031: Password reset fails with password shorter than 8 characters
        """
        reset_token = create_password_reset_token(test_user.email)
        test_user.reset_token = reset_token
        test_db.commit()
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": "Pass12"
            }
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_032_reset_password_fails_with_mismatched_token(
        self, client: TestClient, test_db: Session, test_user: User
    ):
        """
        CL-AUTHAPI-032: Password reset fails when token doesn't match stored token
        """
        # Store one token
        stored_token = create_password_reset_token(test_user.email)
        test_user.reset_token = stored_token
        test_db.commit()
        
        # Use different token
        different_token = create_password_reset_token(test_user.email)
        
        response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": different_token,
                "new_password": "NewPassword123"
            }
        )
        
        assert response.status_code == 400
        assert "Invalid reset token" in response.json()["detail"]


# ==================== CHANGE PASSWORD TESTS ====================

class TestChangePassword:
    """Test suite for POST /auth/change-password endpoint"""
    
    def test_CL_AUTHAPI_033_successful_password_change(
        self, client: TestClient, test_user: User, test_user_data: dict, auth_headers: dict
    ):
        """
        CL-AUTHAPI-033: Successfully change password for authenticated user
        """
        new_password = "NewPassword123"
        
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": test_user_data["password"],
                "new_password": new_password
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert "success" in response.json()["message"].lower()
        
        # Verify can login with new password
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": new_password,
                "remember_me": False
            }
        )
        assert login_response.status_code == 200
    
    def test_CL_AUTHAPI_034_change_password_fails_with_wrong_current_password(
        self, client: TestClient, auth_headers: dict
    ):
        """
        CL-AUTHAPI-034: Password change fails with incorrect current password
        """
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "WrongPassword123",
                "new_password": "NewPassword123"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 401
        assert "Incorrect current password" in response.json()["detail"]
    
    def test_CL_AUTHAPI_035_change_password_fails_without_authentication(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-035: Password change fails without authentication token
        """
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "CurrentPass123",
                "new_password": "NewPassword123"
            }
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_036_change_password_fails_with_weak_new_password(
        self, client: TestClient, test_user_data: dict, auth_headers: dict
    ):
        """
        CL-AUTHAPI-036: Password change fails with weak new password
        """
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": test_user_data["password"],
                "new_password": "weak"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 422
    
    def test_CL_AUTHAPI_037_change_password_fails_with_expired_token(
        self, client: TestClient, test_user_data: dict, expired_access_token: str
    ):
        """
        CL-AUTHAPI-037: Password change fails with expired access token
        """
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": test_user_data["password"],
                "new_password": "NewPassword123"
            },
            headers={"Authorization": f"Bearer {expired_access_token}"}
        )
        
        assert response.status_code == 401


# ==================== GET CURRENT USER TESTS ====================

class TestGetCurrentUser:
    """Test suite for GET /auth/me endpoint"""
    
    def test_CL_AUTHAPI_038_get_current_user_with_valid_token(
        self, client: TestClient, test_user: User, test_user_data: dict, auth_headers: dict
    ):
        """
        CL-AUTHAPI-038: Successfully retrieve current user information
        """
        response = client.get(
            "/api/v1/auth/me",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == test_user_data["email"]
        assert data["full_name"] == test_user_data["full_name"]
        assert data["role"] == test_user_data["role"].value
        assert data["status"] == test_user_data["status"].value
    
    def test_CL_AUTHAPI_039_get_current_user_fails_without_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-039: Get current user fails without authentication token
        """
        response = client.get("/api/v1/auth/me")
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_040_get_current_user_fails_with_invalid_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-040: Get current user fails with invalid token
        """
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_041_get_current_user_fails_with_expired_token(
        self, client: TestClient, expired_access_token: str
    ):
        """
        CL-AUTHAPI-041: Get current user fails with expired token
        """
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {expired_access_token}"}
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_042_get_current_user_with_admin_role(
        self, client: TestClient, admin_user: User, admin_user_data: dict, admin_auth_headers: dict
    ):
        """
        CL-AUTHAPI-042: Successfully retrieve admin user information
        """
        response = client.get(
            "/api/v1/auth/me",
            headers=admin_auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "admin"
        assert data["email"] == admin_user_data["email"]


# ==================== LOGOUT TESTS ====================

class TestLogout:
    """Test suite for POST /auth/logout endpoint"""
    
    def test_CL_AUTHAPI_043_successful_logout(
        self, client: TestClient, test_user: User, auth_headers: dict
    ):
        """
        CL-AUTHAPI-043: Successfully logout authenticated user
        """
        response = client.post(
            "/api/v1/auth/logout",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert "message" in response.json()
        assert "success" in response.json()["message"].lower()
    
    def test_CL_AUTHAPI_044_logout_fails_without_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-044: Logout fails without authentication token
        """
        response = client.post("/api/v1/auth/logout")
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_045_logout_fails_with_invalid_token(
        self, client: TestClient
    ):
        """
        CL-AUTHAPI-045: Logout fails with invalid token
        """
        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_046_logout_fails_with_expired_token(
        self, client: TestClient, expired_access_token: str
    ):
        """
        CL-AUTHAPI-046: Logout fails with expired token
        """
        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {expired_access_token}"}
        )
        
        assert response.status_code == 401
    
    def test_CL_AUTHAPI_047_logout_with_admin_user(
        self, client: TestClient, admin_user: User, admin_auth_headers: dict
    ):
        """
        CL-AUTHAPI-047: Successfully logout admin user
        """
        response = client.post(
            "/api/v1/auth/logout",
            headers=admin_auth_headers
        )
        
        assert response.status_code == 200


# ==================== INTEGRATION TESTS ====================

class TestAuthenticationIntegration:
    """Integration tests for complete authentication workflows"""
    
    def test_CL_AUTHAPI_048_complete_login_logout_flow(
        self, client: TestClient, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-048: Complete flow: login -> access protected route -> logout
        """
        # Login
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
                "remember_me": False
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # Access protected route
        me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200
        
        # Logout
        logout_response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert logout_response.status_code == 200
    
    def test_CL_AUTHAPI_049_complete_password_reset_flow(
        self, client: TestClient, test_db: Session, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-049: Complete flow: forgot password -> reset password -> login with new password
        """
        # Request password reset
        forgot_response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": test_user_data["email"]}
        )
        assert forgot_response.status_code == 200
        
        # Get reset token from database
        test_db.refresh(test_user)
        reset_token = test_user.reset_token
        assert reset_token is not None
        
        # Reset password
        new_password = "ResetPassword123"
        reset_response = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "new_password": new_password
            }
        )
        assert reset_response.status_code == 200
        
        # Login with new password
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": new_password,
                "remember_me": False
            }
        )
        assert login_response.status_code == 200
    
    def test_CL_AUTHAPI_050_complete_token_refresh_flow(
        self, client: TestClient, test_user: User, test_user_data: dict
    ):
        """
        CL-AUTHAPI-050: Complete flow: login -> use access token -> refresh token -> use new access token
        """
        # Login
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
                "remember_me": False
            }
        )
        assert login_response.status_code == 200
        access_token = login_response.json()["access_token"]
        refresh_token = login_response.json()["refresh_token"]
        
        # Use access token
        me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        assert me_response.status_code == 200
        
        # Refresh token
        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        assert refresh_response.status_code == 200
        new_access_token = refresh_response.json()["access_token"]
        
        # Use new access token
        me_response2 = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {new_access_token}"}
        )
        assert me_response2.status_code == 200
