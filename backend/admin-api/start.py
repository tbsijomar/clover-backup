#!/usr/bin/env python
"""
Quick start script for Project Clover Admin API

This script helps you quickly start the admin API with proper setup.
"""
import subprocess
import sys
import os
from pathlib import Path


def check_requirements():
    """Check if required packages are installed"""
    print("Checking requirements...")
    try:
        import fastapi
        import sqlalchemy
        import pydantic
        import jose
        import passlib
        print("✓ All required packages are installed\n")
        return True
    except ImportError as e:
        print(f"✗ Missing required package: {e.name}")
        print("\nPlease install requirements:")
        print("  pip install -r requirements.txt\n")
        return False


def check_env_file():
    """Check if .env file exists"""
    env_file = Path(".env")
    if not env_file.exists():
        print("✗ .env file not found")
        print("\nPlease create .env file:")
        print("  cp .env.example .env")
        print("  # Then edit .env and set JWT_SECRET_KEY\n")
        return False
    
    # Check if JWT_SECRET_KEY is still default
    with open(env_file) as f:
        content = f.read()
        if "your-secret-key-change-in-production" in content or "CHANGEME" in content:
            print("⚠ WARNING: JWT_SECRET_KEY is set to default value!")
            print("  Please generate a secure key:")
            print("    python -c \"import secrets; print(secrets.token_urlsafe(32))\"")
            print("  And update it in .env file\n")
            
            response = input("Continue anyway? (y/n): ").lower()
            if response != 'y':
                return False

            # Generate secure key suggestion
            import secrets
            secure_key = f"clover_{secrets.token_urlsafe(32)}"
            print(f"Suggested secure key: {secure_key}\n")
    
    print("✓ .env file exists\n")
    return True


def check_database():
    """Check database connectivity"""
    print("Checking database connection...")
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__name__)))
        from app.database import init_db
        init_db()
        print("✓ Database connection successful\n")
        return True
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        print("\nPlease check:")
        print("  1. PostgreSQL is running at 192.168.2.70:5432")
        print("  2. Database 'project_clover' exists")
        print("  3. User 'cloverdb_admin' has access")
        print("  4. Database schema is initialized (clover_schema.sql)\n")
        return False


def check_admin_user():
    """Check if admin user exists"""
    print("Checking for admin users...")
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__name__)))
        from app.database import SessionLocal
        from app.models import User, UserRole
        
        db = SessionLocal()
        admin_count = db.query(User).filter(User.role == UserRole.ADMIN).count()
        db.close()
        
        if admin_count == 0:
            print("⚠ WARNING: No admin users found!")
            print("\nPlease create an admin user:")
            print("  python create_admin.py\n")
            
            response = input("Create admin user now? (y/n): ").lower()
            if response == 'y':
                subprocess.run([sys.executable, "create_admin.py"])
                return True
            return False
        
        print(f"✓ Found {admin_count} admin user(s)\n")
        return True
        
    except Exception as e:
        print(f"✗ Error checking admin users: {e}\n")
        return False


def start_server():
    """Start the FastAPI server"""
    print("=" * 60)
    print("Starting Project Clover Admin API")
    print("=" * 60)
    print()
    print("Server will start at: http://localhost:7010")
    print("API Documentation:    http://localhost:7010/docs")
    print("Health Check:         http://localhost:7010/health")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    print()
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "app.main:app",
            "--reload",
            "--host", "0.0.0.0",
            "--port", "7010"
        ])
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped")


def main():
    """Main entry point"""
    print()
    print("=" * 60)
    print("Project Clover Admin API - Quick Start")
    print("=" * 60)
    print()
    
    # Run checks
    checks = [
        ("Requirements", check_requirements),
        ("Environment", check_env_file),
        ("Database", check_database),
        ("Admin User", check_admin_user)
    ]
    
    for name, check_func in checks:
        if not check_func():
            print(f"\n✗ {name} check failed!")
            print("Please fix the issues above and try again.\n")
            sys.exit(1)
    
    print("=" * 60)
    print("✓ All checks passed!")
    print("=" * 60)
    print()
    
    # Start server
    start_server()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✗ Operation cancelled")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        sys.exit(1)
