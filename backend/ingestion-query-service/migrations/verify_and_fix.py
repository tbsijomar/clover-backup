"""
Verify and fix the format column migration
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text, inspect
from app.config import settings

def check_and_fix_format_column():
    """Check current format column length and fix if needed"""
    
    engine = create_engine(settings.DATABASE_URL)
    
    with engine.connect() as conn:
        # Check current column definition
        print("Checking current format column definition...")
        result = conn.execute(text("""
            SELECT column_name, data_type, character_maximum_length
            FROM information_schema.columns
            WHERE table_name = 'doc_ingest_jobs' AND column_name = 'format'
        """))
        
        row = result.fetchone()
        if row:
            col_name, data_type, max_length = row
            print(f"\nCurrent state:")
            print(f"  Column: {col_name}")
            print(f"  Type: {data_type}")
            print(f"  Max Length: {max_length}")
            
            if max_length == 10:
                print(f"\n⚠️  Column is still VARCHAR(10), applying migration...")
                
                # Step 1: Drop dependent view
                print("  Step 1: Dropping view doc_ingestion_status...")
                conn.execute(text("DROP VIEW IF EXISTS doc_ingestion_status"))
                conn.commit()
                
                # Step 2: Apply migration
                print("  Step 2: Altering format column to VARCHAR(50)...")
                conn.execute(text("ALTER TABLE doc_ingest_jobs ALTER COLUMN format TYPE VARCHAR(50)"))
                conn.commit()
                
                # Step 3: Recreate view
                print("  Step 3: Recreating view doc_ingestion_status...")
                conn.execute(text("""
                    CREATE OR REPLACE VIEW doc_ingestion_status AS
                    SELECT
                        dij.id,
                        dij.filename,
                        dij.format,
                        dij.status,
                        dij.chunks_total,
                        dij.chunks_processed,
                        CASE
                            WHEN dij.chunks_total > 0 THEN
                                ROUND((dij.chunks_processed::NUMERIC / dij.chunks_total::NUMERIC) * 100, 2)
                            ELSE 0
                        END as progress_percent,
                        dij.created_at,
                        dij.started_at,
                        dij.finished_at,
                        u.full_name as uploaded_by
                    FROM doc_ingest_jobs dij
                    LEFT JOIN users u ON dij.created_by = u.id
                    ORDER BY dij.created_at DESC
                """))
                conn.commit()
                
                print("✅ Migration applied!")
                
                # Verify
                result2 = conn.execute(text("""
                    SELECT character_maximum_length
                    FROM information_schema.columns
                    WHERE table_name = 'doc_ingest_jobs' AND column_name = 'format'
                """))
                new_length = result2.fetchone()[0]
                print(f"\n✅ Verified: format column is now VARCHAR({new_length})")
                
            elif max_length == 50:
                print(f"\n✅ Column is already VARCHAR(50), no migration needed!")
            else:
                print(f"\n⚠️  Unexpected length: {max_length}")
        else:
            print("❌ Column 'format' not found in table 'doc_ingest_jobs'")

if __name__ == "__main__":
    check_and_fix_format_column()
