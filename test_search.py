"""Quick test of ChromaDB search"""
import os
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from pymongo import MongoClient
import chromadb
from chromadb.config import Settings

# Check API key
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("ERROR: GEMINI_API_KEY not set")
    exit(1)

print("✓ API key found")

# Connect to MongoDB
print("Connecting to MongoDB...")
mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
mongo_db = os.getenv("MONGO_DB", "aimat")
mongo_collection = os.getenv("MONGO_COLLECTION", "users")

client = MongoClient(mongo_uri)
db = client[mongo_db]
coll = db[mongo_collection]
count = coll.count_documents({})
print(f"✓ MongoDB connected: {count:,} users")

# Connect to ChromaDB
print("Connecting to ChromaDB...")
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/text-embedding-004",
    google_api_key=api_key
)

chroma_collection = os.getenv("CHROMA_COLLECTION", "user_embeddings")
host = os.getenv("CHROMA_SERVER_HOST")
if host:
    port = int(os.getenv("CHROMA_SERVER_PORT", "8000"))
    ssl = os.getenv("CHROMA_SERVER_SSL", "false").lower() in {"1", "true", "yes"}
    # Use the older Client API with FastAPI implementation to avoid auth issues
    settings = Settings(
        chroma_api_impl="chromadb.api.fastapi.FastAPI",
        chroma_server_host=host,
        chroma_server_http_port=port,
        chroma_server_ssl_enabled=ssl,
        anonymized_telemetry=False,
    )
    chroma_client = chromadb.Client(settings)
    vector_store = Chroma(
        collection_name=chroma_collection,
        embedding_function=embeddings,
        client=chroma_client,
    )
else:
    vector_store = Chroma(
        collection_name=chroma_collection,
        embedding_function=embeddings,
        persist_directory="chroma_db",
    )
print("✓ ChromaDB connected")

# Test search
print("\nTesting search for: 'educated caring partner'")
query = "educated caring partner from good family"
results = vector_store.similarity_search(query, k=3)

print(f"\n✓ Found {len(results)} results:")
for i, doc in enumerate(results, 1):
    print(f"\n{i}. User ID: {doc.metadata.get('user_id')}")
    print(f"   Content: {doc.page_content}")

print("\n✓ Search test complete!")
if 'client' in locals():
    client.close()
