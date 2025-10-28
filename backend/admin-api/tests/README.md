# Authentication API Test Suite

## Overview

Comprehensive test suite for Project Clover Admin API authentication routes using **pytest**. This suite includes 50 test cases covering all authentication endpoints with detailed documentation.

**Author**: Jomar Talambayan | R&D Department  
**Project**: Project Clover v2.1.0  
**Date**: October 28, 2025

---

## Table of Contents

- [Test Coverage](#test-coverage)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Running Tests](#running-tests)
- [Test Structure](#test-structure)
- [Test Documentation](#test-documentation)
- [Understanding Test Results](#understanding-test-results)
- [Test Case Breakdown](#test-case-breakdown)
- [CI/CD Integration](#cicd-integration)
- [Troubleshooting](#troubleshooting)

---

## Test Coverage

### Endpoints Tested

1. **POST /auth/login** - User authentication (12 test cases)
2. **POST /auth/refresh** - Token refresh (7 test cases)
3. **POST /auth/forgot-password** - Password reset request (5 test cases)
4. **POST /auth/reset-password** - Password reset completion (8 test cases)
5. **POST /auth/change-password** - Password change (5 test cases)
6. **GET /auth/me** - Current user info (5 test cases)
7. **POST /auth/logout** - User logout (5 test cases)
8. **Integration Tests** - Complete workflows (3 test cases)

### Test Categories

- ✅ **Positive Tests**: Valid inputs and expected success scenarios
- ❌ **Negative Tests**: Invalid inputs, error handling, edge cases
- 🔒 **Security Tests**: Authentication, authorization, token validation
- 🔄 **Integration Tests**: Complete user workflows
- 📝 **Validation Tests**: Input validation, format checking

**Total Test Cases**: 50

---

## Prerequisites

### System Requirements

- Python 3.10 or higher
- PostgreSQL 12+ (for production) or SQLite (for tests)
- pip package manager

### Dependencies

All dependencies are listed in `requirements.txt`:

```
pytest>=7.4.0
pytest-asyncio>=0.21.0
pytest-cov>=4.1.0
httpx>=0.24.0
```

---

## Installation

### Step 1: Navigate to Admin API Directory

```powershell
cd C:\Users\talambayan_j\Documents\admin\project_clover\backend\admin-api
```

### Step 2: Create Virtual Environment (Recommended)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Install pytest (if not included)

```powershell
pip install pytest pytest-asyncio pytest-cov
```

---

## Running Tests

### 🎯 Automatic CSV Updates

**NEW FEATURE**: The test suite now **automatically updates** the `auth_test_cases.csv` file with test results!

When you run tests, the following columns are automatically populated:
- **Actual Result**: "Test executed successfully..." or error details
- **Status**: PASSED or FAILED
- **Date and Time Tested**: Timestamp of test execution

Simply run tests as normal, and the CSV file will be updated automatically.

### Run All Authentication Tests

```powershell
pytest tests/test_auth.py -v
```

After execution, check `tests/auth_test_cases.csv` to see updated results!

### Run Specific Test Class

```powershell
# Test only login functionality
pytest tests/test_auth.py::TestLogin -v

# Test only token refresh
pytest tests/test_auth.py::TestRefreshToken -v
```

### Run Specific Test Case

```powershell
pytest tests/test_auth.py::TestLogin::test_CL_AUTHAPI_001_successful_login_with_valid_credentials -v
```

### Run with Coverage Report

```powershell
pytest tests/test_auth.py --cov=app.routes.auth --cov-report=html
```

This generates an HTML coverage report in `htmlcov/index.html`.

### Run with Detailed Output

```powershell
pytest tests/test_auth.py -v -s
```

- `-v`: Verbose mode (shows each test name)
- `-s`: Show print statements and logging output

### Run Tests in Parallel (Faster)

```powershell
pip install pytest-xdist
pytest tests/test_auth.py -n auto
```

### Run Tests with Markers

```powershell
# Run only integration tests (requires adding markers)
pytest tests/test_auth.py -m integration

# Skip slow tests
pytest tests/test_auth.py -m "not slow"
```

---

## Test Structure

### Directory Layout

```
backend/admin-api/
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures and configuration
│   ├── csv_updater.py           # Automatic CSV results updater plugin
│   ├── test_auth.py             # Authentication test cases
│   ├── auth_test_cases.csv      # Test case documentation (auto-updated!)
│   └── README.md                # This file
├── app/
│   └── routes/
│       └── auth.py              # Authentication routes (code under test)
└── requirements.txt
```

### Test File Structure

**conftest.py** - Shared fixtures:
- Database setup/teardown
- Test client creation
- User fixtures (test users, admin users, inactive users)
- Token fixtures (valid, expired, access, refresh)
- CSV updater plugin registration

**csv_updater.py** - Automatic CSV updater:
- Hooks into pytest test execution lifecycle
- Extracts test case IDs from test function names
- Captures test results (pass/fail with details)
- Updates CSV file after all tests complete
- Helper fixtures (auth headers, test data)

**test_auth.py** - Test cases organized by endpoint:
- `TestLogin` - Login endpoint tests
- `TestRefreshToken` - Token refresh tests
- `TestForgotPassword` - Password reset request tests
- `TestResetPassword` - Password reset completion tests
- `TestChangePassword` - Password change tests
- `TestGetCurrentUser` - User info retrieval tests
- `TestLogout` - Logout tests
- `TestAuthenticationIntegration` - End-to-end workflow tests

---

## Test Documentation

### CSV Test Case Documentation

The file `auth_test_cases.csv` contains detailed documentation for all 50 test cases with the following columns:

| Column | Description |
|--------|-------------|
| **Test Case ID** | Unique identifier (CL-AUTHAPI-001 to CL-AUTHAPI-050) |
| **Test Scenario** | Brief description of what is being tested |
| **Precondition** | Required setup before test execution |
| **Test Steps** | Step-by-step execution instructions |
| **Test Data** | Input data used in the test |
| **Expected Result** | Expected outcome and assertions |
| **Actual Result** | ✨ **AUTO-UPDATED** by test execution |
| **Status** | ✨ **AUTO-UPDATED** (PASSED/FAILED) |
| **Remarks** | Additional notes or observations (manual) |
| **Date and Time Tested** | ✨ **AUTO-UPDATED** with timestamp |

### 🤖 Automatic CSV Updates

The test suite includes a **custom pytest plugin** (`csv_updater.py`) that automatically updates the CSV file with test results:

**What gets updated:**
- ✅ **Actual Result**: Success message or error details
- ✅ **Status**: PASSED or FAILED
- ✅ **Date and Time Tested**: Execution timestamp (YYYY-MM-DD HH:MM:SS)

**How it works:**
1. Run tests: `pytest tests/test_auth.py -v`
2. Plugin captures results during execution
3. After all tests complete, CSV is automatically updated
4. Open CSV to see results instantly

**Example CSV output:**
```
Test Case ID: CL-AUTHAPI-001
Actual Result: Test executed successfully. All assertions passed.
Status: PASSED
Date and Time Tested: 2025-10-27 14:30:25
```

**Manual updates:**
The **Remarks** column is left for manual notes. You can add observations, blockers, or additional context as needed.

### Test Case ID Format

```
CL-AUTHAPI-XXX
│   │      │
│   │      └─ Sequential number (001-050)
│   └──────── Component being tested (AUTHAPI)
└────────────── Project name (Clover)
```

---

## Understanding Test Results

### Successful Test Run

```
tests/test_auth.py::TestLogin::test_CL_AUTHAPI_001_successful_login_with_valid_credentials PASSED [2%]
tests/test_auth.py::TestLogin::test_CL_AUTHAPI_002_successful_login_with_remember_me PASSED [4%]
...
================================ 50 passed in 2.34s ================================
```

### Failed Test Example

```
tests/test_auth.py::TestLogin::test_CL_AUTHAPI_003_login_fails_with_invalid_email FAILED [6%]

FAILED tests/test_auth.py::TestLogin::test_CL_AUTHAPI_003_login_fails_with_invalid_email
AssertionError: assert 200 == 401
```

### Test Status Meanings

- ✅ **PASSED**: Test executed successfully, all assertions passed
- ❌ **FAILED**: Test failed, one or more assertions did not pass
- ⏳ **ONGOING**: Test is currently being executed or reviewed
- 🚫 **BLOCKED**: Test cannot run due to dependency issues
- 🔍 **FOR VALIDATION**: Test needs manual review or validation

---

## Test Case Breakdown

### Login Tests (CL-AUTHAPI-001 to CL-AUTHAPI-012)

- Valid credentials (with/without remember_me)
- Invalid email or password
- User status validation (inactive, pending)
- Lark-only users (no password)
- Input validation (email format, password length)
- Missing fields
- Admin role authentication

### Token Refresh Tests (CL-AUTHAPI-013 to CL-AUTHAPI-019)

- Valid refresh token
- Expired tokens
- Invalid token format
- Wrong token type (access vs refresh)
- Missing token
- Inactive/deleted user scenarios

### Password Reset Request Tests (CL-AUTHAPI-020 to CL-AUTHAPI-024)

- Valid email (existing user)
- Non-existent email (security test)
- Invalid email format
- Missing email field
- Token storage verification

### Password Reset Completion Tests (CL-AUTHAPI-025 to CL-AUTHAPI-032)

- Valid token and new password
- Invalid/expired token
- Password strength validation (uppercase, lowercase, digit, length)
- Token mismatch

### Password Change Tests (CL-AUTHAPI-033 to CL-AUTHAPI-037)

- Successful password change
- Wrong current password
- Missing authentication
- Weak new password
- Expired token

### Get Current User Tests (CL-AUTHAPI-038 to CL-AUTHAPI-042)

- Valid token
- Missing/invalid/expired token
- Admin user information

### Logout Tests (CL-AUTHAPI-043 to CL-AUTHAPI-047)

- Successful logout
- Missing/invalid/expired token
- Admin logout

### Integration Tests (CL-AUTHAPI-048 to CL-AUTHAPI-050)

- Complete login-logout flow
- Complete password reset flow
- Complete token refresh flow

---

## CI/CD Integration

### GitHub Actions Example

Create `.github/workflows/test.yml`:

```yaml
name: Authentication Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        cd backend/admin-api
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Run authentication tests
      run: |
        cd backend/admin-api
        pytest tests/test_auth.py -v --cov=app.routes.auth --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

### Jenkins Pipeline Example

```groovy
pipeline {
    agent any
    
    stages {
        stage('Setup') {
            steps {
                sh 'pip install -r backend/admin-api/requirements.txt'
                sh 'pip install pytest pytest-cov'
            }
        }
        
        stage('Test') {
            steps {
                sh 'cd backend/admin-api && pytest tests/test_auth.py -v --junitxml=test-results.xml'
            }
        }
        
        stage('Report') {
            steps {
                junit 'backend/admin-api/test-results.xml'
            }
        }
    }
}
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: Import Errors

```
ModuleNotFoundError: No module named 'app'
```

**Solution**: Ensure you're running pytest from the `admin-api` directory:

```powershell
cd C:\Users\talambayan_j\Documents\admin\project_clover\backend\admin-api
pytest tests/test_auth.py
```

#### Issue 2: Database Connection Errors

```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution**: Tests use in-memory SQLite database by default. Ensure `conftest.py` is properly configured. No external database needed for tests.

#### Issue 3: Token Validation Failures

```
AssertionError: assert 401 == 200
```

**Solution**: Check if JWT_SECRET_KEY in `app/config.py` matches the one used during token creation. For tests, this should be consistent.

#### Issue 4: Fixture Not Found

```
fixture 'test_user' not found
```

**Solution**: Ensure `conftest.py` is in the `tests/` directory and pytest can discover it.

#### Issue 5: SQLAlchemy Enum Issues

```
AttributeError: type object 'UserRole' has no attribute 'value'
```

**Solution**: SQLite doesn't support native enums. The test fixtures handle this by using string values.

---

## Best Practices

### Writing New Tests

1. **Follow Naming Convention**: `test_CL_AUTHAPI_XXX_descriptive_name`
2. **Use Fixtures**: Leverage existing fixtures in `conftest.py`
3. **Clear Assertions**: Use descriptive assertion messages
4. **Document**: Add docstring with test case ID and description
5. **Isolate Tests**: Each test should be independent

### Maintaining Tests

1. **Update CSV**: When adding/modifying tests, update `auth_test_cases.csv`
2. **Keep Fixtures DRY**: Reuse fixtures instead of duplicating setup code
3. **Regular Runs**: Run tests before committing code
4. **Coverage**: Maintain >90% code coverage for auth routes

---

## Additional Resources

### pytest Documentation

- [pytest Official Docs](https://docs.pytest.org/)
- [pytest Fixtures](https://docs.pytest.org/en/stable/fixture.html)
- [pytest Markers](https://docs.pytest.org/en/stable/example/markers.html)

### FastAPI Testing

- [FastAPI Testing Guide](https://fastapi.tiangolo.com/tutorial/testing/)
- [TestClient Documentation](https://fastapi.tiangolo.com/advanced/testing-dependencies/)

### Related Documentation

- `backend/admin-api/README.md` - Admin API documentation
- `backend/admin-api/IMPLEMENTATION_SUMMARY.md` - Implementation details
- `docs/fastapi_patterns.md` - FastAPI patterns and best practices

---

## Contact

For questions or issues with the test suite:

**Author**: Jomar Talambayan  
**Department**: R&D  
**Project**: Project Clover  
**Version**: 2.1.0

---

## Changelog

### 2025-10-27
- Initial test suite creation
- 50 comprehensive test cases
- Complete CSV documentation
- Setup instructions and README

---

## License

This test suite is part of Project Clover and follows the project's licensing terms.
