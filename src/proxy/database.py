"""
SVALINN Proxy - Database Connection Pool
=========================================
Async PostgreSQL connection using asyncpg.
Maintains a connection pool for efficiency.
"""

import asyncpg
from asyncpg import Pool
from typing import Optional, Any, List, Dict
import structlog

from config import settings

logger = structlog.get_logger()


class DatabasePool:
    """Manages asyncpg connection pool to PostgreSQL."""
    
    def __init__(self):
        self._pool: Optional[Pool] = None
    
    async def connect(self) -> None:
        """Initialize the connection pool."""
        if self._pool is not None:
            return
        
        dsn = (
            f"postgresql://{settings.db_user}:{settings.db_password}"
            f"@{settings.db_host}:{settings.db_port}/{settings.db_name}"
        )
        
        logger.info(
            "connecting_to_database",
            host=settings.db_host,
            port=settings.db_port,
            database=settings.db_name
        )
        
        self._pool = await asyncpg.create_pool(
            dsn=dsn,
            min_size=settings.db_pool_min,
            max_size=settings.db_pool_max,
            command_timeout=30.0
        )
        
        logger.info("database_pool_created")
    
    async def disconnect(self) -> None:
        """Close the connection pool."""
        if self._pool:
            await self._pool.close()
            self._pool = None
            logger.info("database_pool_closed")
    
    async def execute(self, query: str, *args) -> str:
        """Execute a query that doesn't return rows."""
        if not self._pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self._pool.acquire() as conn:
            result = await conn.execute(query, *args)
            return result
    
    async def fetch(self, query: str, *args) -> List[Dict[str, Any]]:
        """Execute a SELECT query and return results as dicts."""
        if not self._pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *args)
            return [dict(row) for row in rows]
    
    async def fetchone(self, query: str, *args) -> Optional[Dict[str, Any]]:
        """Execute a query and return single row."""
        if not self._pool:
            raise RuntimeError("Database pool not initialized")
        
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, *args)
            return dict(row) if row else None


# Singleton instance
db = DatabasePool()
