"""
Database configuration and connection management
"""

import asyncio
from typing import Optional
import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
import structlog

from app.core.config import settings

logger = structlog.get_logger()

# =============================================================================
# Database Engine Configuration
# =============================================================================

class Database:
    """Database connection manager"""
    
    def __init__(self):
        self.engine = None
        self.session_factory = None
        self._connected = False
    
    async def connect(self):
        """Initialize database connection"""
        if self._connected:
            return
            
        if not settings.database_url:
            logger.warning("No database URL configured, skipping database setup")
            return
        
        try:
            # Create async engine
            self.engine = create_async_engine(
                settings.database_url,
                poolclass=NullPool if settings.environment == "testing" else None,
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow,
                echo=settings.debug,
                future=True
            )
            
            # Create session factory
            self.session_factory = sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Test connection
            async with self.engine.begin() as conn:
                await conn.execute("SELECT 1")
            
            self._connected = True
            logger.info("Database connected successfully")
            
        except Exception as e:
            logger.error("Failed to connect to database", error=str(e))
            raise
    
    async def disconnect(self):
        """Close database connection"""
        if not self._connected:
            return
            
        try:
            if self.engine:
                await self.engine.dispose()
            
            self._connected = False
            logger.info("Database disconnected")
            
        except Exception as e:
            logger.error("Error disconnecting from database", error=str(e))
    
    async def get_session(self) -> AsyncSession:
        """Get database session"""
        if not self._connected:
            await self.connect()
        
        if not self.session_factory:
            raise RuntimeError("Database not properly initialized")
        
        return self.session_factory()
    
    @property
    def is_connected(self) -> bool:
        """Check if database is connected"""
        return self._connected

# =============================================================================
# Database Instance
# =============================================================================

database = Database()

# =============================================================================
# Raw Connection Pool (for direct asyncpg usage)
# =============================================================================

class ConnectionPool:
    """Raw asyncpg connection pool for direct database access"""
    
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
    
    async def create_pool(self):
        """Create connection pool"""
        if not settings.database_url:
            logger.warning("No database URL configured, skipping connection pool setup")
            return
        
        try:
            # Parse database URL for asyncpg
            db_url = settings.database_url.replace("postgresql://", "").replace("postgresql+asyncpg://", "")
            
            self.pool = await asyncpg.create_pool(
                f"postgresql://{db_url}",
                min_size=1,
                max_size=settings.database_pool_size,
                command_timeout=60
            )
            
            logger.info("Connection pool created successfully")
            
        except Exception as e:
            logger.error("Failed to create connection pool", error=str(e))
            raise
    
    async def close_pool(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Connection pool closed")
    
    async def execute(self, query: str, *args):
        """Execute query"""
        if not self.pool:
            await self.create_pool()
        
        async with self.pool.acquire() as connection:
            return await connection.execute(query, *args)
    
    async def fetch(self, query: str, *args):
        """Fetch multiple rows"""
        if not self.pool:
            await self.create_pool()
        
        async with self.pool.acquire() as connection:
            return await connection.fetch(query, *args)
    
    async def fetchrow(self, query: str, *args):
        """Fetch single row"""
        if not self.pool:
            await self.create_pool()
        
        async with self.pool.acquire() as connection:
            return await connection.fetchrow(query, *args)
    
    async def fetchval(self, query: str, *args):
        """Fetch single value"""
        if not self.pool:
            await self.create_pool()
        
        async with self.pool.acquire() as connection:
            return await connection.fetchval(query, *args)

# =============================================================================
# Connection Pool Instance
# =============================================================================

connection_pool = ConnectionPool()

# =============================================================================
# Health Check Function
# =============================================================================

async def check_database_health() -> dict:
    """Check database health"""
    if not settings.database_url:
        return {"status": "disabled", "message": "Database not configured"}
    
    try:
        if database.is_connected:
            # Test query
            async with database.get_session() as session:
                result = await session.execute("SELECT 1 as health_check")
                row = result.fetchone()
                
                if row and row[0] == 1:
                    return {"status": "healthy", "message": "Database connection OK"}
                else:
                    return {"status": "unhealthy", "message": "Unexpected query result"}
        else:
            return {"status": "unhealthy", "message": "Database not connected"}
            
    except Exception as e:
        return {"status": "unhealthy", "message": f"Database error: {str(e)}"}

# =============================================================================
# Dependency for FastAPI
# =============================================================================

async def get_db_session():
    """Dependency to get database session"""
    async with database.get_session() as session:
        try:
            yield session
        finally:
            await session.close()
