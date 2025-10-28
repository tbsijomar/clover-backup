# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║                   AUTHENTICATION TEST SUITE - QUICK REFERENCE                ║
# ║                        Project Clover Admin API v2.1.0                       ║
# ║                    ✨ WITH AUTO CSV UPDATE FEATURE ✨                        ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

## 📋 OVERVIEW
Total Test Cases: 50
Endpoints Covered: 7 (login, refresh, forgot-password, reset-password, change-password, /me, logout)
Test File: tests/test_auth.py
Documentation: tests/auth_test_cases.csv (AUTO-UPDATES with test results!)

## 🤖 NEW: AUTOMATIC CSV UPDATES
✨ The CSV file now AUTOMATICALLY updates with:
   - Actual Result (success or error details)
   - Status (PASSED/FAILED)
   - Date and Time Tested (timestamp)

Just run tests and check the CSV - results are there!

## 🚀 QUICK START

### Setup (One-time)
cd C:\Users\talambayan_j\Documents\admin\project_clover\backend\admin-api
pip install -r requirements.txt

### Run Tests
.\run_auth_tests.ps1              # Interactive menu
pytest tests/test_auth.py -v      # All tests, verbose
pytest tests/test_auth.py -v -s   # With print output

## 📊 TEST COMMANDS CHEAT SHEET

### Run All Tests
pytest tests/test_auth.py -v

### Run by Test Class
pytest tests/test_auth.py::TestLogin -v                      # Login tests (12)
pytest tests/test_auth.py::TestRefreshToken -v               # Refresh tests (7)
pytest tests/test_auth.py::TestForgotPassword -v             # Forgot password (5)
pytest tests/test_auth.py::TestResetPassword -v              # Reset password (8)
pytest tests/test_auth.py::TestChangePassword -v             # Change password (5)
pytest tests/test_auth.py::TestGetCurrentUser -v             # Get user info (5)
pytest tests/test_auth.py::TestLogout -v                     # Logout tests (5)
pytest tests/test_auth.py::TestAuthenticationIntegration -v  # Integration (3)

### Run Specific Test
pytest tests/test_auth.py::TestLogin::test_CL_AUTHAPI_001_successful_login_with_valid_credentials -v

### Run with Coverage
pytest tests/test_auth.py --cov=app.routes.auth --cov-report=html
# Then open: htmlcov\index.html

### Debug Options
pytest tests/test_auth.py -v -s              # Show print statements
pytest tests/test_auth.py -x                 # Stop on first failure
pytest tests/test_auth.py -l                 # Show local vars on failure
pytest tests/test_auth.py --tb=short         # Short traceback
pytest tests/test_auth.py --tb=long          # Detailed traceback
pytest tests/test_auth.py -k "login"         # Run tests matching "login"
pytest tests/test_auth.py -k "not slow"      # Skip slow tests

### Parallel Execution (Faster)
pip install pytest-xdist
pytest tests/test_auth.py -n auto

## 🎯 TEST CASE IDS

### Login Tests (CL-AUTHAPI-001 to 012)
001: Successful login with valid credentials
002: Successful login with remember_me flag
003: Login fails with non-existent email
004: Login fails with incorrect password
005: Login fails for inactive user
006: Login fails for pending user
007: Login fails for Lark-only user (no password)
008: Login fails with invalid email format
009: Login fails with short password
010: Login fails with missing email
011: Login fails with missing password
012: Login with admin role

### Token Refresh Tests (CL-AUTHAPI-013 to 019)
013: Successfully refresh access token
014: Refresh fails with expired token
015: Refresh fails with invalid token
016: Refresh fails with access token (wrong type)
017: Refresh fails with missing token
018: Refresh fails when user becomes inactive
019: Refresh fails when user is deleted

### Forgot Password Tests (CL-AUTHAPI-020 to 024)
020: Successfully request password reset
021: Password reset with non-existent email (security)
022: Fails with invalid email format
023: Fails with missing email
024: Reset token stored in database

### Reset Password Tests (CL-AUTHAPI-025 to 032)
025: Successfully reset password
026: Fails with invalid token
027: Fails with expired token
028: Fails with weak password (no uppercase)
029: Fails with weak password (no lowercase)
030: Fails with weak password (no digit)
031: Fails with short password
032: Fails with mismatched token

### Change Password Tests (CL-AUTHAPI-033 to 037)
033: Successfully change password
034: Fails with wrong current password
035: Fails without authentication
036: Fails with weak new password
037: Fails with expired token

### Get Current User Tests (CL-AUTHAPI-038 to 042)
038: Successfully get current user info
039: Fails without token
040: Fails with invalid token
041: Fails with expired token
042: Successfully get admin user info

### Logout Tests (CL-AUTHAPI-043 to 047)
043: Successfully logout
044: Fails without token
045: Fails with invalid token
046: Fails with expired token
047: Successfully logout admin user

### Integration Tests (CL-AUTHAPI-048 to 050)
048: Complete login-logout flow
049: Complete password reset flow
050: Complete token refresh flow

## 📝 CSV DOCUMENTATION

File: tests/auth_test_cases.csv
Columns: Test Case ID | Test Scenario | Precondition | Test Steps | Test Data | 
         Expected Result | Actual Result | Status | Remarks | Date and Time Tested

Status Values:
- PASSED: Test successful
- FAILED: Test failed
- ONGOING: Currently testing
- BLOCKED: Dependency issue
- FOR VALIDATION: Needs review

## 🔧 FIXTURES AVAILABLE

### Database
- test_db: Clean SQLite in-memory database

### Users
- test_user: Standard active user
- admin_user: Admin role user
- inactive_user: Inactive status user
- pending_user: Pending status user
- user_without_password: Lark-only user

### Tokens
- test_access_token: Valid access token
- test_refresh_token: Valid refresh token
- admin_access_token: Admin user token
- expired_access_token: Expired access token
- expired_refresh_token: Expired refresh token

### Helpers
- auth_headers: Authorization header with token
- admin_auth_headers: Admin authorization header
- test_user_data: Test user credentials dict
- admin_user_data: Admin user credentials dict

### Plugins
- csv_updater.py: Automatic CSV results updater

## 🤖 CSV AUTO-UPDATE FEATURE

### How It Works
1. Run tests: pytest tests/test_auth.py -v
2. Plugin captures each test result
3. Extracts test case ID from function name (e.g., test_CL_AUTHAPI_001...)
4. After all tests: CSV file automatically updated
5. Check tests/auth_test_cases.csv for results

### What Gets Updated
✓ Actual Result: Success message or error details
✓ Status: PASSED or FAILED  
✓ Date and Time Tested: YYYY-MM-DD HH:MM:SS

### Manual Columns
The "Remarks" column is NOT auto-updated - use it for your notes!

## 🐛 TROUBLESHOOTING

### Import Errors
✓ Run from: backend/admin-api directory
✓ Check: pytest.ini exists
✓ Verify: tests/__init__.py exists

### CSV Not Updating
✓ Check: tests/csv_updater.py exists
✓ Check: tests/auth_test_cases.csv exists
✓ Verify: Test function names match pattern test_CL_AUTHAPI_XXX...

### Test Failures
✓ Check: JWT_SECRET_KEY in config
✓ Verify: All fixtures in conftest.py
✓ Run: pytest tests/test_auth.py -v -s (see output)

### Database Errors
✓ Tests use SQLite in-memory (no external DB needed)
✓ Each test gets fresh database
✓ Check: SQLAlchemy version compatible

## 📁 FILE STRUCTURE

backend/admin-api/
├── tests/
│   ├── __init__.py              # Package init
│   ├── conftest.py              # Fixtures (389 lines)
│   ├── test_auth.py             # Test suite (1,246 lines)
│   ├── auth_test_cases.csv      # Test documentation
│   ├── README.md                # Full documentation
│   ├── IMPLEMENTATION_SUMMARY.md # This summary
│   └── QUICK_REFERENCE.md       # This file
├── pytest.ini                   # Pytest config
├── run_auth_tests.ps1           # Interactive script
└── requirements.txt             # Includes pytest

## 💡 BEST PRACTICES

✓ Run tests before committing
✓ Add test for new features
✓ Update CSV when tests change
✓ Maintain >90% coverage
✓ Keep tests independent
✓ Use fixtures for setup
✓ Clear assertion messages
✓ Document edge cases

## 🔗 USEFUL LINKS

- pytest docs: https://docs.pytest.org/
- FastAPI testing: https://fastapi.tiangolo.com/tutorial/testing/
- Coverage docs: https://pytest-cov.readthedocs.io/

## 📞 CONTACT

Author: Jomar Talambayan
Department: R&D
Project: Project Clover v2.1.0
Date: October 27, 2025

## ⚡ MOST COMMON COMMANDS

# Run everything
pytest tests/test_auth.py -v

# Run with coverage
pytest tests/test_auth.py --cov=app.routes.auth --cov-report=html

# Run specific class
pytest tests/test_auth.py::TestLogin -v

# Interactive mode
.\run_auth_tests.ps1

# Stop on first failure
pytest tests/test_auth.py -x

# Show output
pytest tests/test_auth.py -v -s

═══════════════════════════════════════════════════════════════════════════════
                            HAPPY TESTING! 🎉
═══════════════════════════════════════════════════════════════════════════════
