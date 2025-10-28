"""
Utility script to create the first admin user for Project Clover Admin API

Usage:
    python create_admin.py

This script will prompt for admin user details and create the user in the database.
"""
import sys
import os
from getpass import getpass

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.models import User, UserRole, UserStatus
from app.auth import hash_password


def validate_email(email: str) -> bool:
    """Basic email validation"""
    return "@" in email and "." in email.split("@")[1]


def validate_password(password: str) -> tuple[bool, str]:
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    
    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"
    
    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"
    
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"
    
    return True, "Password is valid"


def create_admin_user():
    """Interactive script to create admin user"""
    print("=" * 60)
    print("Project Clover - Create Admin User")
    print("=" * 60)
    print()
    
    # Initialize database connection
    try:
        init_db()
        print("✓ Database connection established\n")
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        print("\nPlease check your database configuration in app/config.py")
        return False
    
    db = SessionLocal()
    
    try:
        # Get user input
        print("Enter admin user details:")
        print("-" * 60)
        
        # Email
        while True:
            email = input("Email address: ").strip()
            if not email:
                print("Email is required!")
                continue
            
            if not validate_email(email):
                print("Invalid email format!")
                continue
            
            # Check if email already exists
            existing_user = db.query(User).filter(User.email == email).first()
            if existing_user:
                print(f"✗ User with email '{email}' already exists!")
                overwrite = input("Do you want to continue? (y/n): ").lower()
                if overwrite != 'y':
                    return False
                # Delete existing user
                db.delete(existing_user)
                db.commit()
                print("✓ Existing user removed")
            
            break
        
        # Full name
        full_name = input("Full name (optional): ").strip() or None
        
        # Password
        while True:
            password = getpass("Password: ")
            if not password:
                print("Password is required!")
                continue
            
            valid, message = validate_password(password)
            if not valid:
                print(f"✗ {message}")
                continue
            
            password_confirm = getpass("Confirm password: ")
            if password != password_confirm:
                print("✗ Passwords do not match!")
                continue
            
            break
        
        print()
        print("-" * 60)
        print("Creating admin user...")
        
        # Create user
        admin_user = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print()
        print("=" * 60)
        print("✓ Admin user created successfully!")
        print("=" * 60)
        print()
        print(f"User ID:    {admin_user.id}")
        print(f"Email:      {admin_user.email}")
        print(f"Full Name:  {admin_user.full_name or '(not set)'}")
        print(f"Role:       {admin_user.role.value}")
        print(f"Status:     {admin_user.status.value}")
        print(f"Created:    {admin_user.created_at}")
        print()
        print("You can now login to the admin console with these credentials.")
        print()
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error creating admin user: {e}")
        db.rollback()
        return False
    finally:
        db.close()


def main():
    """Main entry point"""
    try:
        success = create_admin_user()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n✗ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
