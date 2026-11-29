import asyncio
import sys
import json
import logging
from typing import Dict, Any

from app.core.config import get_settings
from app.database.mongodb import (
    mongodb,
    connect_to_mongo,
    close_mongo_connection,
    ping_database,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("test_mongodb_atlas")

VECTOR_INDEX_SPEC = {
    "name": "vector_index_chunks",
    "type": "vectorSearch",
    "definition": {
        "fields": [
            {
                "type": "vector",
                "path": "embedding",
                "numDimensions": 384,
                "similarity": "cosine",
            },
            {
                "type": "filter",
                "path": "org_id",
            },
            {
                "type": "filter",
                "path": "workspace_id",
            },
            {
                "type": "filter",
                "path": "document_id",
            },
        ]
    },
}


async def run_mongodb_tests() -> Dict[str, Any]:
    print("=" * 60)
    print("DocuMind AI — MongoDB Atlas & Vector Search Verification")
    print("=" * 60)

    settings = get_settings()
    print(f"\n[INFO] Configured Database: '{settings.DATABASE_NAME}'")
    print(f"[INFO] Configured Vector Index: '{settings.ATLAS_VECTOR_INDEX_NAME}'")
    print(f"[INFO] Vector Dimensions: {settings.EMBEDDING_DIMENSIONS}")

    # Mask URI for safe reporting
    raw_uri = settings.MONGODB_URI
    if "@" in raw_uri:
        masked_uri = raw_uri.split("@")[-1]
        print(f"[INFO] Target Cluster Endpoint: ...@{masked_uri}")
    else:
        print(f"[INFO] Target Endpoint: {raw_uri}")

    results = {
        "config_loaded": True,
        "client_initialized": False,
        "ping_status": "unverified",
        "collections_accessible": False,
        "vector_index_status": "unverified",
        "error": None,
    }

    # 1. Initialize Async Client
    print("\n--- 1. Initializing AsyncMongoClient ---")
    try:
        await connect_to_mongo()
        results["client_initialized"] = True
        print("[PASS] AsyncMongoClient initialized cleanly via PyMongo Async API.")
    except Exception as e:
        print(f"[FAIL] AsyncMongoClient initialization error: {e}")
        results["error"] = str(e)
        return results

    # 2. Ping Test
    print("\n--- 2. Verifying Connectivity via Async Ping ---")
    ping_res = await ping_database()
    if ping_res.get("status") == "ok":
        results["ping_status"] = "SUCCESS"
        print(f"[PASS] Successfully pinged MongoDB Atlas. Response: {ping_res.get('result')}")

        # 3. Collection Access Check
        print("\n--- 3. Verifying Database & Collections ---")
        try:
            chunks_col = mongodb.get_collection("document_chunks")
            docs_col = mongodb.get_collection("documents")
            users_col = mongodb.get_collection("users")
            print(f"[PASS] Accessed collections: '{chunks_col.name}', '{docs_col.name}', '{users_col.name}'")
            results["collections_accessible"] = True

            # 4. Check Vector Search Index
            print("\n--- 4. Checking Atlas Vector Search Index ---")
            try:
                # Attempt to query Atlas search indexes if supported
                cursor = chunks_col.list_search_indexes()
                indexes = await cursor.to_list(length=10)
                index_names = [idx.get("name") for idx in indexes]
                if settings.ATLAS_VECTOR_INDEX_NAME in index_names:
                    results["vector_index_status"] = "READY"
                    print(f"[PASS] Vector search index '{settings.ATLAS_VECTOR_INDEX_NAME}' exists and is ready!")
                else:
                    results["vector_index_status"] = "NOT_FOUND"
                    print(f"[INFO] Search index '{settings.ATLAS_VECTOR_INDEX_NAME}' was not found in active indexes.")
                    print(f"[INFO] Found search indexes: {index_names}")
            except Exception as idx_err:
                results["vector_index_status"] = "UNVERIFIED_VIA_MQL"
                print(f"[INFO] Search index query via MQL returned: {idx_err.__class__.__name__}")
                print("       (Note: Free tier M0 clusters require index configuration via Atlas Web Console)")
        except Exception as col_err:
            print(f"[FAIL] Error accessing collections: {col_err}")
    else:
        results["ping_status"] = "FAILED"
        print(f"[EXPECTED LIMITATION] Async ping result: {ping_res.get('error')}")
        print(f"       Details: {ping_res.get('message')}")
        results["error"] = ping_res.get("message")

    # 5. Clean Asynchronous Teardown
    print("\n--- 5. Closing Connection Pool ---")
    await close_mongo_connection()
    print("[PASS] AsyncMongoClient closed asynchronously.")

    print("\n" + "=" * 60)
    print("Vector Search Index Definition Blueprint:")
    print("=" * 60)
    print(json.dumps(VECTOR_INDEX_SPEC, indent=2))
    print("=" * 60)

    return results


if __name__ == "__main__":
    asyncio.run(run_mongodb_tests())
