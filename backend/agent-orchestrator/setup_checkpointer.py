"""
Setup LangGraph PostgreSQL Checkpointer Schema
This script creates the necessary database tables for LangGraph checkpointer
"""
import logging
from langgraph.checkpoint.postgres import PostgresSaver
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def setup_checkpointer_schema():
    """Create checkpointer tables in PostgreSQL database"""
    try:
        logger.info("Setting up LangGraph checkpointer schema...")
        logger.info(f"Database: {settings.DATABASE_HOST}:{settings.DATABASE_PORT}/{settings.DATABASE_NAME}")

        # Create PostgresSaver instance using context manager
        # Connection string format: postgresql://user:password@host:port/database
        with PostgresSaver.from_conn_string(settings.DATABASE_URL) as checkpointer:
            # Setup the schema
            checkpointer.setup()

            logger.info("✓ Checkpointer schema created successfully!")
            logger.info("Tables created: checkpoints, checkpoint_writes")

        return True

    except Exception as e:
        logger.error(f"Failed to setup checkpointer schema: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = setup_checkpointer_schema()
    exit(0 if success else 1)
