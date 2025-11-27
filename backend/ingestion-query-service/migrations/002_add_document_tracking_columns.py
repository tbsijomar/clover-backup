"""
Database Migration Script for Document Tracking Columns
Run this to add admin_uid, file_path, and image_paths columns
"""
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from app.config import settings

def run_migration():
    """Add missing columns to doc_ingest_jobs table"""
    print("=" * 60)
    print("Migration: Add Document Tracking Columns")
    print("=" * 60)
    print(f"Database: {settings.DATABASE_NAME}")
    print(f"Table: doc_ingest_jobs")
    print("")

    # Create engine
    engine = create_engine(settings.DATABASE_URL)

    migrations = [
        ("admin_uid", "ALTER TABLE doc_ingest_jobs ADD COLUMN IF NOT EXISTS admin_uid UUID NULL"),
        ("file_path", "ALTER TABLE doc_ingest_jobs ADD COLUMN IF NOT EXISTS file_path TEXT NULL"),
        ("image_paths", "ALTER TABLE doc_ingest_jobs ADD COLUMN IF NOT EXISTS image_paths JSONB NULL"),
    ]

    # Execute migrations
    with engine.connect() as conn:
        for column_name, statement in migrations:
            print(f"Adding column: {column_name}")
            try:
                conn.execute(text(statement))
                conn.commit()
                print(f"✓ {column_name} column added/verified")
            except Exception as e:
                print(f"✗ Error adding {column_name}: {e}")
                raise

        print("\nVerifying columns...")
        result = conn.execute(text("""
            SELECT
                column_name,
                data_type,
                is_nullable
            FROM information_schema.columns
            WHERE table_name = 'doc_ingest_jobs'
                AND column_name IN ('admin_uid', 'file_path', 'image_paths')
            ORDER BY column_name
        """))

        rows = result.fetchall()
        if rows:
            print("\nColumn Details:")
            print("-" * 60)
            for row in rows:
                print(f"  {row[0]:15} | {row[1]:20} | Nullable: {row[2]}")
        else:
            print("⚠ Warning: No columns found after migration")

    print("\n" + "=" * 60)
    print("✅ Migration completed successfully!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        run_migration()
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        sys.exit(1)
