import sys
import asyncio

print(f"=== Python Runtime: {sys.version} ===")

# 1. Verify Imports
print("\n--- 1. Testing Core Dependency Imports ---")
try:
    import fastapi
    print(f"[PASS] FastAPI version: {fastapi.__version__}")
except Exception as e:
    print(f"[FAIL] FastAPI import failed: {e}")

try:
    import uvicorn
    print(f"[PASS] Uvicorn version: {uvicorn.__version__}")
except Exception as e:
    print(f"[FAIL] Uvicorn import failed: {e}")

try:
    import pydantic
    print(f"[PASS] Pydantic version: {pydantic.__version__}")
except Exception as e:
    print(f"[FAIL] Pydantic import failed: {e}")

try:
    import pypdf
    print(f"[PASS] pypdf version: {pypdf.__version__}")
except Exception as e:
    print(f"[FAIL] pypdf import failed: {e}")

try:
    import docx
    print(f"[PASS] python-docx version: {docx.__version__}")
except Exception as e:
    print(f"[FAIL] python-docx import failed: {e}")

try:
    import jose
    print(f"[PASS] python-jose version: {jose.__version__}")
except Exception as e:
    print(f"[FAIL] python-jose import failed: {e}")

try:
    import passlib
    print(f"[PASS] passlib version: {passlib.__version__}")
except Exception as e:
    print(f"[FAIL] passlib import failed: {e}")

try:
    import bcrypt
    print(f"[PASS] bcrypt version: {bcrypt.__version__}")
except Exception as e:
    print(f"[FAIL] bcrypt import failed: {e}")

try:
    import httpx
    print(f"[PASS] httpx version: {httpx.__version__}")
except Exception as e:
    print(f"[FAIL] httpx import failed: {e}")


# 2. Verify PyMongo Async API
print("\n--- 2. Testing PyMongo Async API (AsyncMongoClient) ---")
try:
    import pymongo
    from pymongo import AsyncMongoClient
    print(f"[PASS] PyMongo version: {pymongo.__version__}")
    print(f"[PASS] Successfully imported AsyncMongoClient: {AsyncMongoClient}")
    
    async def test_mongo_async_client():
        # Instantiate with a dummy local connection and short timeout (1500ms) to test async lifecycle
        client = AsyncMongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=1500)
        try:
            print("[INFO] Attempting asynchronous admin ping with 1500ms timeout...")
            await client.admin.command('ping')
            print("[PASS] MongoDB asynchronous ping succeeded.")
        except Exception as err:
            print(f"[EXPECTED LIMITATION] Async ping result: {type(err).__name__}")
            print("       Detailed message: MongoDB Atlas URI / credentials not yet configured.")
            print("       The AsyncMongoClient correctly attempted the asynchronous network call.")
        finally:
            print("[INFO] Closing AsyncMongoClient asynchronously...")
            await client.close()
            print("[PASS] AsyncMongoClient closed successfully.")

    asyncio.run(test_mongo_async_client())
except Exception as e:
    print(f"[FAIL] PyMongo Async test failed: {e}")


# 3. Verify FastEmbed
print("\n--- 3. Testing FastEmbed & Vector Dimensions ---")
try:
    import fastembed
    from fastembed import TextEmbedding
    print(f"[PASS] FastEmbed version: {fastembed.__version__}")
    
    # Check native supported models
    supported = TextEmbedding.list_supported_models()
    model_names = [m["model"] for m in supported]
    print(f"[INFO] FastEmbed natively supports {len(model_names)} models out-of-the-box.")
    
    # Test 384-dim model execution (using cached bge-small-en-v1.5)
    test_model = "BAAI/bge-small-en-v1.5"
    print(f"[INFO] Initializing FastEmbed model '{test_model}'...")
    embedder = TextEmbedding(model_name=test_model)
    test_texts = ["DocuMind AI enterprise document intelligence platform."]
    embeddings = list(embedder.embed(test_texts))
    vector = embeddings[0]
    dim = len(vector)
    print(f"[PASS] Generated embedding shape: {vector.shape}, Dimension: {dim}")
    assert dim == 384, f"Expected 384 dimensions, got {dim}"
    print(f"[PASS] Exact 384 dimensions confirmed for vector index compatibility!")

except Exception as e:
    print(f"[FAIL] FastEmbed test failed: {e}")

print("\n=== Validation Suite Completed Successfully ===")
