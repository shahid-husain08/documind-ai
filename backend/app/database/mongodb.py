import logging
from typing import Optional, Dict, Any
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, PyMongoError

from app.core.config import get_settings

logger = logging.getLogger("documind.database")


class MongoDBManager:
    """Manages the lifecycle of the PyMongo AsyncMongoClient connection."""

    def __init__(self) -> None:
        self.client: Optional[AsyncMongoClient] = None
        self.db: Optional[AsyncDatabase] = None

    async def connect(
        self,
        uri: Optional[str] = None,
        database_name: Optional[str] = None,
        server_selection_timeout_ms: int = 5000,
    ) -> AsyncMongoClient:
        """Initializes the AsyncMongoClient and selects the configured database.
        
        Args:
            uri: Optional MongoDB connection string override.
            database_name: Optional target database name override.
            server_selection_timeout_ms: Timeout for initial server selection in ms.
            
        Returns:
            The connected AsyncMongoClient instance.
        """
        settings = get_settings()
        target_uri = uri or settings.MONGODB_URI
        target_db = database_name or settings.DATABASE_NAME

        logger.info("Initializing PyMongo AsyncMongoClient...")
        self.client = AsyncMongoClient(
            target_uri,
            serverSelectionTimeoutMS=server_selection_timeout_ms,
            connectTimeoutMS=server_selection_timeout_ms,
        )
        self.db = self.client[target_db]
        return self.client

    async def close(self) -> None:
        """Asynchronously closes the AsyncMongoClient connection pool."""
        if self.client is not None:
            logger.info("Closing PyMongo AsyncMongoClient connection...")
            await self.client.close()
            self.client = None
            self.db = None
            logger.info("MongoDB client closed cleanly.")

    async def ping(self, timeout_ms: int = 3000) -> Dict[str, Any]:
        """Executes an asynchronous admin ping to verify database responsiveness.
        
        Returns:
            Dict containing status ('ok' or 'failed'), latency_ms, and details.
        """
        if self.client is None:
            return {
                "status": "failed",
                "error": "ClientNotInitialized",
                "message": "AsyncMongoClient has not been initialized. Call connect() first.",
            }

        try:
            # PyMongo Async API command execution must be awaited
            result = await self.client.admin.command("ping")
            return {
                "status": "ok",
                "result": result,
                "message": "MongoDB ping succeeded.",
            }
        except ServerSelectionTimeoutError as e:
            logger.warning("MongoDB ping failed: Server selection timeout.")
            return {
                "status": "failed",
                "error": "ServerSelectionTimeoutError",
                "message": (
                    "Could not connect to MongoDB server within timeout. "
                    "Verify MONGODB_URI in .env and check Atlas Network Access (IP whitelist)."
                ),
            }
        except ConnectionFailure as e:
            logger.warning("MongoDB connection failure: %s", str(e))
            return {
                "status": "failed",
                "error": "ConnectionFailure",
                "message": f"MongoDB connection failure: {str(e)}",
            }
        except PyMongoError as e:
            logger.error("PyMongo unexpected error during ping: %s", str(e))
            return {
                "status": "failed",
                "error": e.__class__.__name__,
                "message": str(e),
            }

    def get_collection(self, collection_name: str) -> AsyncCollection:
        """Returns an AsyncCollection from the active database."""
        if self.db is None:
            raise RuntimeError("Database not connected. Call connect() before accessing collections.")
        return self.db[collection_name]


# Module-level singleton instance
mongodb = MongoDBManager()


async def connect_to_mongo() -> AsyncMongoClient:
    """FastAPI lifecycle startup hook."""
    return await mongodb.connect()


async def close_mongo_connection() -> None:
    """FastAPI lifecycle shutdown hook."""
    await mongodb.close()


async def get_database() -> AsyncDatabase:
    """FastAPI dependency provider for the active AsyncDatabase."""
    if mongodb.db is None:
        await mongodb.connect()
    assert mongodb.db is not None
    return mongodb.db


async def ping_database() -> Dict[str, Any]:
    """Utility function to check database health."""
    return await mongodb.ping()
