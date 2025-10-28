"""
Database connection and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from typing import Generator
import logging

from app.config import settings

logger = logging.getLogger(__name__)

try:    
    # Create SQLAlchemy engine with connection pooling
    engine = create_engine(
        settings.DATABASE_URL,
        poolclass=QueuePool,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=True,  # Verify connections before using
        echo=settings.DEBUG,  # Log SQL statements in debug mode
    )
    logger.info(f"Database engine created with URL: {settings.DATABASE_URL}")
except ImportError as e:
    logger.error(f"Failed to create database engine: {e}")
    raise


# Create session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function to get database session.
    Automatically handles session lifecycle.
    
    Usage:
        @app.get("/users")
        def get_users(db: Session = Depends(get_db)):
            return db.query(User).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Initialize database connection.
    Note: Tables are already created via clover_schema.sql
    This function just verifies connectivity.
    """
    try:
        with engine.connect() as conn:
            logger.info("✓ Database connection successful")
            logger.info(f"  Host: {settings.DATABASE_HOST}")
            logger.info(f"  Database: {settings.DATABASE_NAME}")
            logger.info(f"  User: {settings.DATABASE_USER}")
    except Exception as e:
        logger.error(f"✗ Database connection failed: {e}")
        raise


def close_db() -> None:
    """
    Close database connections on shutdown.
    """
    engine.dispose()
    logger.info("Database connections closed")
