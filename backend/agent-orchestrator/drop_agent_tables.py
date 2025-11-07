"""
Drop agent-orchestrator tables to allow recreation with UUID types
Run this script before starting the application
"""
import psycopg2
import sys

# Database connection parameters
DB_HOST = "192.168.2.70"
DB_PORT = 5432
DB_NAME = "project_clover"
DB_USER = "cloverdb_admin"
DB_PASSWORD = "cL0v3rDB@Adm!n"

def drop_tables():
    """Drop agent-orchestrator tables in correct order"""
    try:
        # Connect to database
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        conn.autocommit = True
        cursor = conn.cursor()
        
        print("Connected to database successfully")
        
        # Drop tables in reverse order of dependencies
        tables = [
            "agent_executions",
            "messages",
            "conversations",
            "user_sessions",
            "client_mappings"
        ]
        
        for table in tables:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
                print(f"✓ Dropped table: {table}")
            except Exception as e:
                print(f"✗ Error dropping {table}: {e}")
        
        cursor.close()
        conn.close()
        
        print("\n✓ All tables dropped successfully!")
        print("You can now start the application - tables will be recreated with UUID types")
        
    except Exception as e:
        print(f"✗ Database connection error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    print("This script will drop the following tables:")
    print("  - agent_executions")
    print("  - messages")
    print("  - conversations")
    print("  - user_sessions")
    print("  - client_mappings")
    print("\nThey will be recreated automatically with UUID types when you start the app.\n")
    
    response = input("Do you want to continue? (yes/no): ")
    if response.lower() in ['yes', 'y']:
        drop_tables()
    else:
        print("Operation cancelled")
