"""
Migration Runner for Agent Orchestrator Memory Tables

This script reads database credentials from .env and executes
the migration SQL files in the correct order.

Usage:
    python run_migrations.py
    python run_migrations.py --rollback
    python run_migrations.py --verify-only

Requirements:
    pip install psycopg2-binary python-dotenv
"""

import os
import sys
from pathlib import Path
from typing import Optional
import argparse

try:
    import psycopg2
    from psycopg2 import sql
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
except ImportError:
    print("❌ Error: psycopg2 not installed")
    print("Install with: pip install psycopg2-binary")
    sys.exit(1)

try:
    from dotenv import load_dotenv
except ImportError:
    print("❌ Error: python-dotenv not installed")
    print("Install with: pip install python-dotenv")
    sys.exit(1)


class MigrationRunner:
    """Handles database migrations for the memory system"""
    
    def __init__(self, env_path: Optional[Path] = None):
        """Initialize migration runner with database credentials from .env"""
        if env_path is None:
            env_path = Path(__file__).parent / ".env"
        
        if not env_path.exists():
            raise FileNotFoundError(f".env file not found at: {env_path}")
        
        # Load environment variables
        load_dotenv(env_path)
        
        # Get database credentials
        self.db_config = {
            'host': os.getenv('DATABASE_HOST', 'localhost'),
            'port': int(os.getenv('DATABASE_PORT', '5432')),
            'database': os.getenv('DATABASE_NAME', 'project_clover'),
            'user': os.getenv('DATABASE_USER', 'cloverdb_admin'),
            'password': os.getenv('DATABASE_PASSWORD', ''),
        }
        
        self.migrations_dir = Path(__file__).parent / "migrations"
        
        if not self.migrations_dir.exists():
            raise FileNotFoundError(f"Migrations directory not found: {self.migrations_dir}")
        
        # Track last error for better error messages
        self.last_error = None
    
    def get_connection(self):
        """Create a database connection"""
        try:
            conn = psycopg2.connect(**self.db_config)
            conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            return conn
        except psycopg2.Error as e:
            print(f"❌ Failed to connect to database:")
            print(f"   Host: {self.db_config['host']}:{self.db_config['port']}")
            print(f"   Database: {self.db_config['database']}")
            print(f"   User: {self.db_config['user']}")
            print(f"   Error: {e}")
            sys.exit(1)
    
    def execute_sql_file(self, filepath: Path) -> bool:
        """Execute a SQL file and return success status"""
        if not filepath.exists():
            print(f"❌ SQL file not found: {filepath}")
            return False
        
        print(f"\n{'='*70}")
        print(f"📝 Executing: {filepath.name}")
        print(f"{'='*70}")
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Read SQL file
            with open(filepath, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # Execute SQL
            cursor.execute(sql_content)
            
            # Fetch all notices/messages
            if conn.notices:
                for notice in conn.notices:
                    # Clean up notice formatting
                    notice = notice.strip()
                    if notice:
                        if 'NOTICE:' in notice:
                            print(f"ℹ️  {notice.split('NOTICE:')[1].strip()}")
                        elif 'WARNING:' in notice:
                            print(f"⚠️  {notice.split('WARNING:')[1].strip()}")
                        else:
                            print(f"   {notice}")
            
            cursor.close()
            conn.close()
            
            print(f"✅ Successfully executed: {filepath.name}")
            return True
            
        except psycopg2.Error as e:
            self.last_error = str(e)
            print(f"❌ Error executing {filepath.name}:")
            print(f"   {e}")
            
            # Print error context if available
            if hasattr(e, 'pgerror') and e.pgerror:
                print(f"\n   PostgreSQL Error Details:")
                for line in e.pgerror.strip().split('\n'):
                    print(f"   {line}")
            
            return False
        except Exception as e:
            print(f"❌ Unexpected error executing {filepath.name}:")
            print(f"   {e}")
            return False
    
    def verify_installation(self) -> bool:
        """Verify that migrations were successful"""
        print(f"\n{'='*70}")
        print(f"🔍 Verifying Migration Installation")
        print(f"{'='*70}")
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Check for memory tables
            cursor.execute("""
                SELECT tablename 
                FROM pg_tables 
                WHERE schemaname = 'public' 
                AND tablename IN ('semantic_memory', 'episodic_memory', 'memory_cache_tracking')
                ORDER BY tablename;
            """)
            
            tables = [row[0] for row in cursor.fetchall()]
            
            print(f"\n📊 Memory Tables Found: {len(tables)}/3")
            for table in tables:
                print(f"   ✓ {table}")
            
            missing = set(['semantic_memory', 'episodic_memory', 'memory_cache_tracking']) - set(tables)
            if missing:
                print(f"\n   ❌ Missing tables: {', '.join(missing)}")
            
            # Check for pgvector extension
            cursor.execute("""
                SELECT extname, extversion 
                FROM pg_extension 
                WHERE extname = 'vector';
            """)
            
            vector_ext = cursor.fetchone()
            if vector_ext:
                print(f"\n✅ pgvector Extension: v{vector_ext[1]}")
            else:
                print(f"\n❌ pgvector Extension: NOT INSTALLED")
            
            # Check for cloverdb_admin role
            cursor.execute("""
                SELECT rolname 
                FROM pg_catalog.pg_roles 
                WHERE rolname = 'cloverdb_admin';
            """)
            
            admin_role = cursor.fetchone()
            if admin_role:
                print(f"✅ Database Role 'cloverdb_admin': EXISTS")
            else:
                print(f"⚠️  Database Role 'cloverdb_admin': NOT FOUND")
            
            # Check memory-related columns in conversations table
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'conversations' 
                AND column_name IN ('memory_snapshot', 'message_pairs_count', 'last_summarized_at')
                ORDER BY column_name;
            """)
            
            conv_columns = [row[0] for row in cursor.fetchall()]
            print(f"\n📋 Conversations Table Extensions: {len(conv_columns)}/3")
            for col in conv_columns:
                print(f"   ✓ {col}")
            
            cursor.close()
            conn.close()
            
            success = len(tables) == 3 and vector_ext is not None
            
            if success:
                print(f"\n{'='*70}")
                print(f"🎉 Migration verification PASSED!")
                print(f"{'='*70}")
            else:
                print(f"\n{'='*70}")
                print(f"⚠️  Migration verification INCOMPLETE")
                print(f"{'='*70}")
            
            return success
            
        except psycopg2.Error as e:
            print(f"❌ Error verifying installation:")
            print(f"   {e}")
            return False
    
    def run_migrations(self, skip_vector: bool = False) -> bool:
        """Run all migration files in order"""
        print(f"🚀 Starting Memory Tables Migration")
        print(f"📁 Migrations directory: {self.migrations_dir}")
        print(f"🗄️  Database: {self.db_config['database']} @ {self.db_config['host']}")
        
        if skip_vector:
            print(f"⚠️  Running WITHOUT pgvector (fallback mode)")
            migration_files = [
                "00_pre_migration_setup_no_vector.sql",
                "add_memory_tables_v2_no_vector.sql"
            ]
        else:
            # Migration files in order
            migration_files = [
                "00_pre_migration_setup.sql",
                "add_memory_tables_v2.sql"
            ]
        
        # Check all files exist first
        for filename in migration_files:
            filepath = self.migrations_dir / filename
            if not filepath.exists():
                print(f"❌ Missing migration file: {filename}")
                print(f"   Expected at: {filepath}")
                return False
        
        # Execute migrations
        for filename in migration_files:
            filepath = self.migrations_dir / filename
            success = self.execute_sql_file(filepath)
            
            if not success:
                print(f"\n❌ Migration failed at: {filename}")
                print(f"   Stopping migration process.")
                
                # Suggest fallback if vector error
                if not skip_vector and 'vector.control' in str(self.last_error):
                    print(f"\n💡 TIP: pgvector is not installed on your PostgreSQL server")
                    print(f"   ")
                    print(f"   Option 1 (Recommended): Install pgvector on server")
                    print(f"   • SSH to 192.168.2.70 and run: migrations/install_pgvector.sh")
                    print(f"   • Then re-run: python run_migrations.py")
                    print(f"   ")
                    print(f"   Option 2 (Temporary): Skip pgvector for now")
                    print(f"   • Run: python run_migrations.py --no-vector")
                    print(f"   • WARNING: Semantic similarity search will be limited!")
                
                return False
        
        # Verify installation
        return self.verify_installation()
    
    def run_rollback(self) -> bool:
        """Run rollback migration"""
        rollback_file = self.migrations_dir / "rollback_memory_tables.sql"
        
        if not rollback_file.exists():
            print(f"❌ Rollback file not found: {rollback_file}")
            return False
        
        print(f"🔄 Running Rollback Migration")
        print(f"⚠️  This will DROP all memory tables!")
        
        response = input("\nAre you sure you want to rollback? (yes/no): ")
        if response.lower() != 'yes':
            print("❌ Rollback cancelled.")
            return False
        
        return self.execute_sql_file(rollback_file)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Run database migrations for Agent Orchestrator memory system"
    )
    parser.add_argument(
        '--rollback',
        action='store_true',
        help='Run rollback migration (drops all memory tables)'
    )
    parser.add_argument(
        '--verify-only',
        action='store_true',
        help='Only verify existing installation without running migrations'
    )
    parser.add_argument(
        '--no-vector',
        action='store_true',
        help='Run migrations WITHOUT pgvector (fallback mode - limited semantic search)'
    )
    parser.add_argument(
        '--env-file',
        type=Path,
        help='Path to .env file (default: .env in current directory)'
    )
    
    args = parser.parse_args()
    
    try:
        runner = MigrationRunner(env_path=args.env_file)
        
        if args.verify_only:
            success = runner.verify_installation()
        elif args.rollback:
            success = runner.run_rollback()
        else:
            success = runner.run_migrations(skip_vector=args.no_vector)
        
        if success:
            print("\n✅ Operation completed successfully!")
            sys.exit(0)
        else:
            print("\n❌ Operation failed. Check errors above.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Operation cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
