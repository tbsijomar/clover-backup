# Authentication Test Suite - Quick Start Guide
# Project Clover Admin API
# Author: Jomar Talambayan | R&D Department

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Project Clover - Authentication Tests" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Check if we're in the correct directory
$expectedPath = "backend\admin-api"
$currentPath = Get-Location

if ($currentPath -notmatch [regex]::Escape($expectedPath)) {
    Write-Host "❌ Error: Please run this script from the backend/admin-api directory" -ForegroundColor Red
    Write-Host "Current directory: $currentPath" -ForegroundColor Yellow
    Write-Host "`nNavigate to the correct directory:" -ForegroundColor Yellow
    Write-Host "cd C:\Users\talambayan_j\Documents\admin\project_clover\backend\admin-api`n" -ForegroundColor White
    exit 1
}

Write-Host "✓ Current directory: $currentPath" -ForegroundColor Green

# Check if Python is installed
Write-Host "`nChecking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "✓ Virtual environment found" -ForegroundColor Green
    Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
    & ".\venv\Scripts\Activate.ps1"
} else {
    Write-Host "⚠ Virtual environment not found" -ForegroundColor Yellow
    $createVenv = Read-Host "Would you like to create one? (Y/N)"
    if ($createVenv -eq "Y" -or $createVenv -eq "y") {
        Write-Host "Creating virtual environment..." -ForegroundColor Yellow
        python -m venv venv
        Write-Host "✓ Virtual environment created" -ForegroundColor Green
        & ".\venv\Scripts\Activate.ps1"
    }
}

# Check if pytest is installed
Write-Host "`nChecking pytest installation..." -ForegroundColor Yellow
try {
    $pytestVersion = pytest --version 2>&1
    Write-Host "✓ $pytestVersion" -ForegroundColor Green
} catch {
    Write-Host "⚠ pytest not found, installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
}

# Display test options
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test Execution Options" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "1. Run ALL authentication tests (50 test cases)" -ForegroundColor White
Write-Host "2. Run SPECIFIC test class (e.g., Login tests only)" -ForegroundColor White
Write-Host "3. Run with COVERAGE report" -ForegroundColor White
Write-Host "4. Run SPECIFIC test case by ID" -ForegroundColor White
Write-Host "5. View test documentation (CSV)" -ForegroundColor White
Write-Host "6. Exit`n" -ForegroundColor White

$choice = Read-Host "Select option (1-6)"

switch ($choice) {
    "1" {
        Write-Host "`n🧪 Running all authentication tests...`n" -ForegroundColor Cyan
        pytest tests/test_auth.py -v
    }
    "2" {
        Write-Host "`nAvailable test classes:" -ForegroundColor Yellow
        Write-Host "  - TestLogin" -ForegroundColor White
        Write-Host "  - TestRefreshToken" -ForegroundColor White
        Write-Host "  - TestForgotPassword" -ForegroundColor White
        Write-Host "  - TestResetPassword" -ForegroundColor White
        Write-Host "  - TestChangePassword" -ForegroundColor White
        Write-Host "  - TestGetCurrentUser" -ForegroundColor White
        Write-Host "  - TestLogout" -ForegroundColor White
        Write-Host "  - TestAuthenticationIntegration`n" -ForegroundColor White
        
        $testClass = Read-Host "Enter test class name"
        Write-Host "`n🧪 Running $testClass tests...`n" -ForegroundColor Cyan
        pytest "tests/test_auth.py::$testClass" -v
    }
    "3" {
        Write-Host "`n🧪 Running tests with coverage report...`n" -ForegroundColor Cyan
        pytest tests/test_auth.py --cov=app.routes.auth --cov-report=html --cov-report=term
        Write-Host "`n✓ Coverage report generated: htmlcov\index.html" -ForegroundColor Green
        $openReport = Read-Host "Open coverage report in browser? (Y/N)"
        if ($openReport -eq "Y" -or $openReport -eq "y") {
            Start-Process "htmlcov\index.html"
        }
    }
    "4" {
        Write-Host "`nExample: test_CL_AUTHAPI_001_successful_login_with_valid_credentials" -ForegroundColor Yellow
        $testId = Read-Host "Enter test case function name"
        Write-Host "`n🧪 Running specific test case...`n" -ForegroundColor Cyan
        pytest "tests/test_auth.py::TestLogin::$testId" -v -s
    }
    "5" {
        Write-Host "`n📄 Opening test documentation..." -ForegroundColor Cyan
        if (Test-Path "tests\auth_test_cases.csv") {
            Start-Process "tests\auth_test_cases.csv"
        } else {
            Write-Host "❌ Test documentation not found" -ForegroundColor Red
        }
    }
    "6" {
        Write-Host "`nExiting...`n" -ForegroundColor Yellow
        exit 0
    }
    default {
        Write-Host "`n❌ Invalid option. Please run the script again." -ForegroundColor Red
        exit 1
    }
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Test execution completed!" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "📝 For detailed test documentation, see:" -ForegroundColor Yellow
Write-Host "   - tests\README.md (Setup and usage guide)" -ForegroundColor White
Write-Host "   - tests\auth_test_cases.csv (Test case details)`n" -ForegroundColor White

Write-Host "💡 Quick commands:" -ForegroundColor Yellow
Write-Host "   pytest tests/test_auth.py -v              # Run all tests" -ForegroundColor White
Write-Host "   pytest tests/test_auth.py::TestLogin -v   # Run login tests" -ForegroundColor White
Write-Host "   pytest tests/test_auth.py --cov           # With coverage`n" -ForegroundColor White
