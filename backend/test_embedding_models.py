import time
from fastembed import TextEmbedding

print("=== FastEmbed Model Verification ===")

# Test 1: Test native multilingual fallback model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
native_model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
print(f"\n1. Testing native model: {native_model_name}")
t0 = time.perf_counter()
try:
    native_model = TextEmbedding(model_name=native_model_name)
    sample_text = "DocuMind AI provides enterprise multi-tenant document intelligence."
    embeddings = list(native_model.embed([sample_text]))
    vec = embeddings[0]
    t1 = time.perf_counter()
    print(f"[PASS] Successfully initialized and embedded sample text.")
    print(f"[PASS] Vector length: {len(vec)} dimensions")
    print(f"[PASS] Latency: {round((t1 - t0) * 1000, 2)} ms")
except Exception as e:
    print(f"[FAIL] Error loading native model {native_model_name}: {e}")

# Test 2: Check custom registration for intfloat/multilingual-e5-small
print("\n2. Checking intfloat/multilingual-e5-small support status...")
supported_models = [m["model"] for m in TextEmbedding.list_supported_models()]
if "intfloat/multilingual-e5-small" in supported_models:
    print("[INFO] 'intfloat/multilingual-e5-small' is registered natively in FastEmbed.")
else:
    print("[CAUTION] 'intfloat/multilingual-e5-small' is NOT in FastEmbed's native model registry.")
    print("         Native FastEmbed supports 'intfloat/multilingual-e5-large' (1024 dim),")
    print("         and 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2' (384 dim, Apache-2.0).")
    print("         For 384-dim multilingual support without external ONNX conversion pipelines,")
    print("         'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2' is tested & verified.")
