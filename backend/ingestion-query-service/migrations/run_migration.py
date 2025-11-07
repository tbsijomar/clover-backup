"""
Database Migration Script
Run this to apply database schema changes
"""
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from app.config import settings

def run_migration(migration_file: str):
    """Run a SQL migration file"""
    print(f"Running migration: {migration_file}")
    
    # Create engine
    engine = create_engine(settings.DATABASE_URL)
    
    # Read migration file
    migration_path = Path(__file__).parent / migration_file
    with open(migration_path, 'r') as f:
        sql = f.read()
    
    # Execute migration
    with engine.connect() as conn:
        # Split by semicolon and execute each statement
        statements = [s.strip() for s in sql.split(';') if s.strip() and not s.strip().startswith('--')]
        
        for statement in statements:
            if statement:
                print(f"\nExecuting:\n{statement}\n")
                result = conn.execute(text(statement))
                conn.commit()
                
                # If it's a SELECT query, print results
                if statement.strip().upper().startswith('SELECT'):
                    rows = result.fetchall()
                    for row in rows:
                        print(row)
    
    print(f"\n✅ Migration {migration_file} completed successfully!")

if __name__ == "__main__":
    # Run the format column migration
    run_migration("001_increase_format_column_length.sql")
