"""
FastAPI service for AI Matrimonial RAG (MongoDB + ChromaDB).

Endpoints:
- POST /users: Add a new user profile (Mongo insert) and upsert embedding into ChromaDB (no retraining needed).
- GET  /match: Hybrid search using query + scalar filters (Age, Caste, Sect, State, Marital_Status),
               defaults to opposite-gender matching and supports +/- age tolerance.

Requirements: GEMINI_API_KEY in environment, MongoDB running locally.
"""
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from bson import ObjectId
from bson.errors import InvalidId
import os
import time

from pymongo import MongoClient
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import pickle
from datetime import datetime, timedelta


# ---------- Config ----------
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "aimat")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "users")

CHROMA_DIR = os.getenv("CHROMA_PERSIST_DIR", "chroma_db")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "user_embeddings")

EMBED_MODEL = "models/text-embedding-004"


# ---------- App ----------
app = FastAPI(title="AI Matrimonial RAG API", version="0.3.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

mongo_client: MongoClient | None = None
mongo_coll = None
analytics_coll = None
clusters_coll = None
embeddings = None
vector_store: Chroma | None = None
kmeans_model = None
scaler = None
cluster_cache = {}


# ---------- Schemas ----------
class UserIn(BaseModel):
    Age: int
    Gender: str
    Marital_Status: Optional[str] = None
    Caste: Optional[str] = None
    Sect: Optional[str] = None
    State: Optional[str] = None
    About: Optional[str] = Field(None, description="Short description about the user")
    Partner_Preference: Optional[str] = Field(
        None, description="What kind of partner the user is seeking"
    )


class UserOut(BaseModel):
    _id: str
    Age: Optional[int] = None
    Gender: Optional[str] = None
    Marital_Status: Optional[str] = None
    Caste: Optional[str] = None
    Sect: Optional[str] = None
    State: Optional[str] = None
    content: Optional[str] = None


class ProfileView(BaseModel):
    viewer_id: str
    viewed_profile_id: str
    time_spent_seconds: int
    timestamp: Optional[str] = None
    interaction_type: str = "view"  # view, like, skip


# ---------- Helpers ----------
def serialize_user(doc: Dict[str, Any]) -> Dict[str, Any]:
    d = dict(doc)
    if isinstance(d.get("_id"), ObjectId):
        d["_id"] = str(d["_id"])
    return d


def extract_features_for_clustering(user: Dict[str, Any]) -> List[float]:
    """Extract numerical features for KMeans clustering."""
    features = []
    
    # Age (normalized)
    features.append(user.get("Age", 30) / 100.0)
    
    # Gender encoding (Male=0, Female=1, Other=0.5)
    gender = user.get("Gender", "").lower()
    if gender == "male":
        features.append(0.0)
    elif gender == "female":
        features.append(1.0)
    else:
        features.append(0.5)
    
    # Marital Status encoding
    marital = user.get("Marital_Status", "").lower()
    if "never" in marital:
        features.append(0.0)
    elif "divorce" in marital:
        features.append(0.5)
    elif "widow" in marital:
        features.append(0.75)
    else:
        features.append(0.25)
    
    # One-hot encoding for common castes (top 10)
    common_castes = ["Brahmin", "Sheikh", "Vysya", "Reddy", "Nair", "Jat", "Rajput", "Maratha", "Yadav", "Agarwal"]
    caste = user.get("Caste", "")
    for c in common_castes:
        features.append(1.0 if c in caste else 0.0)
    
    # One-hot encoding for common states (top 10)
    common_states = ["Tamil Nadu", "Maharashtra", "Karnataka", "Delhi", "Uttar Pradesh", "Gujarat", "West Bengal", "Andhra Pradesh", "Telangana", "Kerala"]
    state = user.get("State", "")
    for s in common_states:
        features.append(1.0 if s in state else 0.0)
    
    return features


def build_kmeans_clusters(force_rebuild: bool = False):
    """Build KMeans clusters from all users in database."""
    global kmeans_model, scaler, cluster_cache
    
    # Check if we need to rebuild
    last_build = clusters_coll.find_one({"_id": "last_build_time"})
    if not force_rebuild and last_build:
        last_time = datetime.fromisoformat(last_build["timestamp"])
        if datetime.utcnow() - last_time < timedelta(hours=24):
            # Load cached model
            model_doc = clusters_coll.find_one({"_id": "kmeans_model"})
            if model_doc:
                kmeans_model = pickle.loads(model_doc["model"])
                scaler = pickle.loads(model_doc["scaler"])
                cluster_cache = model_doc.get("cluster_map", {})
                print("[KMeans] Loaded cached model")
                return
    
    print("[KMeans] Building new clusters...")
    
    # Get all users
    users = list(mongo_coll.find({}))
    if len(users) < 10:
        print("[KMeans] Not enough users for clustering")
        return
    
    # Extract features
    features_list = []
    user_ids = []
    for user in users:
        features = extract_features_for_clustering(user)
        features_list.append(features)
        user_ids.append(str(user["_id"]))
    
    X = np.array(features_list)
    
    # Normalize features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Determine optimal number of clusters (between 5 and 20)
    n_clusters = min(20, max(5, len(users) // 50))
    
    # Build KMeans model
    kmeans_model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans_model.fit_predict(X_scaled)
    
    # Store cluster assignments
    cluster_cache = {}
    for user_id, label in zip(user_ids, labels):
        cluster_cache[user_id] = int(label)
    
    # Save to database
    clusters_coll.update_one(
        {"_id": "kmeans_model"},
        {"$set": {
            "model": pickle.dumps(kmeans_model),
            "scaler": pickle.dumps(scaler),
            "cluster_map": cluster_cache,
            "n_clusters": n_clusters
        }},
        upsert=True
    )
    
    clusters_coll.update_one(
        {"_id": "last_build_time"},
        {"$set": {"timestamp": datetime.utcnow().isoformat()}},
        upsert=True
    )
    
    print(f"[KMeans] Built {n_clusters} clusters for {len(users)} users")


def get_user_cluster(user_id: str) -> Optional[int]:
    """Get cluster ID for a user."""
    if user_id in cluster_cache:
        return cluster_cache[user_id]
    
    # Calculate on-the-fly
    user = mongo_coll.find_one({"_id": ObjectId(user_id)})
    if not user or not kmeans_model or not scaler:
        return None
    
    features = extract_features_for_clustering(user)
    X = np.array([features])
    X_scaled = scaler.transform(X)
    cluster = int(kmeans_model.predict(X_scaled)[0])
    cluster_cache[user_id] = cluster
    return cluster


def filter_by_user_behavior(
    candidates: List[Dict[str, Any]],
    user_id: str,
    analytics_data: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Apply behavioral filtering based on user interaction patterns.
    Returns candidates with behavior_score added.
    """
    if not analytics_data:
        for c in candidates:
            c["behavior_score"] = 1.0
        return candidates
    
    # Analyze user preferences from past interactions
    high_engagement_profiles = {}
    for view in analytics_data:
        profile_id = view["viewed_profile_id"]
        time_spent = view.get("time_spent_seconds", 0)
        interaction = view.get("interaction_type", "view")
        
        if profile_id not in high_engagement_profiles:
            high_engagement_profiles[profile_id] = {"time": 0, "views": 0, "likes": 0}
        
        high_engagement_profiles[profile_id]["time"] += time_spent
        high_engagement_profiles[profile_id]["views"] += 1
        if interaction == "like":
            high_engagement_profiles[profile_id]["likes"] += 1
    
    # Get profiles user engaged with
    engaged_profile_ids = [pid for pid, data in high_engagement_profiles.items() 
                          if data["time"] > 30 or data["likes"] > 0]
    
    # Extract common attributes from engaged profiles
    engaged_profiles = []
    for pid in engaged_profile_ids[:10]:  # Top 10 engaged
        try:
            profile = mongo_coll.find_one({"_id": ObjectId(pid)})
            if profile:
                engaged_profiles.append(profile)
        except:
            continue
    
    # Calculate behavior score for each candidate
    for candidate in candidates:
        score = 1.0
        
        # Check if user already viewed this profile
        if candidate["_id"] in high_engagement_profiles:
            engagement = high_engagement_profiles[candidate["_id"]]
            # Boost based on previous engagement
            time_boost = min(engagement["time"] / 300.0, 0.3)
            like_boost = 0.5 if engagement["likes"] > 0 else 0
            score += time_boost + like_boost
        
        # Similarity to profiles user engaged with
        if engaged_profiles:
            similarity_score = 0
            for engaged in engaged_profiles:
                # Same caste
                if engaged.get("Caste") == candidate.get("Caste"):
                    similarity_score += 0.15
                # Same state
                if engaged.get("State") == candidate.get("State"):
                    similarity_score += 0.15
                # Same sect
                if engaged.get("Sect") == candidate.get("Sect"):
                    similarity_score += 0.1
                # Similar age (within 5 years)
                age_diff = abs(engaged.get("Age", 30) - candidate.get("Age", 30))
                if age_diff <= 5:
                    similarity_score += 0.1
            
            # Average similarity across engaged profiles
            score += similarity_score / len(engaged_profiles)
        
        candidate["behavior_score"] = round(score, 3)
    
    # Sort by behavior score
    candidates.sort(key=lambda x: x.get("behavior_score", 1.0), reverse=True)
    
    return candidates


def get_opposite_gender(gender: str) -> str:
    g = (gender or "").lower()
    if g == "male":
        return "Female"
    if g == "female":
        return "Male"
    return gender


def build_user_text(user: Dict[str, Any]) -> str:
    parts: List[str] = []
    # structured fields
    for field in ["Age", "Gender", "Marital_Status", "Caste", "Sect", "State"]:
        val = user.get(field)
        if val not in (None, ""):
            parts.append(f"{field.replace('_', ' ')} {val}")
    # free-text
    if user.get("About"):
        parts.append(f"About: {user['About']}")
    if user.get("Partner_Preference"):
        parts.append(f"Seeks: {user['Partner_Preference']}")
    return ", ".join(parts)


def upsert_user_embedding(user_id: str, text: str):
    # Use low-level delete to avoid duplicates, then upsert by id
    try:
        vector_store._collection.delete(where={"user_id": user_id})  # type: ignore[attr-defined]
    except Exception:
        pass
    vector_store.add_texts([text], metadatas=[{"user_id": user_id}], ids=[user_id])


def build_mongo_filter(
    caste: Optional[str],
    sect: Optional[str],
    gender: Optional[str],
    marital_status: Optional[str],
    state: Optional[str],
    min_age: Optional[int],
    max_age: Optional[int],
    match_opposite_gender: bool = True,
) -> Dict[str, Any]:
    f: Dict[str, Any] = {}
    if caste:
        f["Caste"] = caste
    if sect:
        f["Sect"] = sect
    if gender:
        f["Gender"] = get_opposite_gender(gender) if match_opposite_gender else gender
    if marital_status:
        f["Marital_Status"] = marital_status
    if state:
        f["State"] = state
    if min_age is not None or max_age is not None:
        age = {}
        if min_age is not None:
            age["$gte"] = min_age
        if max_age is not None:
            age["$lte"] = max_age
        f["Age"] = age
    return f


def hybrid_search(
    query_text: str,
    mongo_coll,
    top_k: int,
    mongo_filter: Optional[Dict[str, Any]],
):
    docs_cursor = mongo_coll.find(mongo_filter or {}, {"_id": 1})
    candidate_ids = [str(d["_id"]) for d in docs_cursor]
    if not candidate_ids:
        return [], 0

    MAX_IN = 900

    def _chunked(seq, n):
        for i in range(0, len(seq), n):
            yield seq[i : i + n]

    docs = []
    if len(candidate_ids) <= MAX_IN:
        docs_scores = vector_store.similarity_search_with_score(
            query_text,
            k=min(top_k, len(candidate_ids)),
            filter={"user_id": {"$in": candidate_ids}},
        )
        docs = [d for d, _ in docs_scores]
    else:
        best_by_user: Dict[str, tuple] = {}
        for chunk in _chunked(candidate_ids, MAX_IN):
            part = vector_store.similarity_search_with_score(
                query_text,
                k=min(top_k, len(chunk)),
                filter={"user_id": {"$in": chunk}},
            )
            for doc, score in part:
                uid = doc.metadata.get("user_id")
                if not uid:
                    continue
                # Keep best (lowest distance) score per user
                prev = best_by_user.get(uid)
                if prev is None or score < prev[1]:
                    best_by_user[uid] = (doc, score)
        docs = [d for d, _ in sorted(best_by_user.values(), key=lambda x: x[1])[:top_k]]
    results = []
    for doc in docs:
        uid = doc.metadata.get("user_id")
        if uid:
            u = mongo_coll.find_one({"_id": ObjectId(uid)})
            if u:
                u = serialize_user(u)
                u["content"] = doc.page_content
                results.append(u)
    return results, len(candidate_ids)

@app.on_event("startup")
def on_startup():
    global mongo_client, mongo_coll, embeddings, vector_store, analytics_coll, clusters_coll

    api_key = "AIzaSyBZmHqk_2uAvbk3DdzF4A4Rh9OpaVgf_SI"#os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")

    mongo_client = MongoClient(MONGO_URI)
    mongo_coll = mongo_client[MONGO_DB][MONGO_COLLECTION]
    
    # Create analytics collection
    db = mongo_client[MONGO_DB]
    analytics_coll = db["user_analytics"]
    clusters_coll = db["user_clusters"]
    
    # Create indexes for analytics
    analytics_coll.create_index([("viewer_id", 1)])
    analytics_coll.create_index([("viewed_profile_id", 1)])
    analytics_coll.create_index([("timestamp", -1)])

    embeddings = GoogleGenerativeAIEmbeddings(model=EMBED_MODEL, google_api_key=api_key)
    vector_store = Chroma(
        collection_name=CHROMA_COLLECTION,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )
    
    # Build KMeans clusters (will use cache if recent)
    try:
        build_kmeans_clusters(force_rebuild=False)
    except Exception as e:
        print(f"[KMeans] Warning: Could not build clusters: {e}")


@app.on_event("shutdown")
def on_shutdown():
    if mongo_client:
        mongo_client.close()


# ---------- Endpoints ----------
@app.get("/health")
def health():
    # quick ping for both stores
    total = mongo_coll.count_documents({})
    return {"status": "ok", "users": total, "chroma_collection": CHROMA_COLLECTION}


@app.post("/users", response_model=Dict[str, str])
def add_user(user: UserIn):
    """Add a user and upsert embedding to ChromaDB."""
    doc = user.model_dump()
    res = mongo_coll.insert_one(doc)
    uid = str(res.inserted_id)
    # Build and upsert embedding text
    text = build_user_text({**doc, "_id": uid})
    upsert_user_embedding(uid, text)
    return {"user_id": uid}


@app.get("/match", response_model=Dict[str, Any])
def match(
    query: Optional[str] = Query(None, description="Free-text preference. If omitted and user_id provided, uses user's Partner_Preference or About."),
    user_id: Optional[str] = Query(None, description="Requester user id to derive opposite gender and age range."),
    gender: Optional[str] = Query(None, description="Your gender (Male/Female); default: derived from user_id if provided."),
    same_gender: bool = Query(False, description="Match same gender instead of opposite."),
    caste: Optional[str] = None,
    sect: Optional[str] = None,
    marital_status: Optional[str] = None,
    state: Optional[str] = None,
    min_age: Optional[int] = None,
    max_age: Optional[int] = None,
    age_tolerance: int = Query(5, ge=0, le=20, description="If user_id provided and no explicit ages, uses user's age ± tolerance."),
    top_k: int = Query(10, ge=1, le=50),
):
    # Use user_id to infer defaults
    requester = None
    if user_id:
        try:
            obj_id = ObjectId(user_id)
        except InvalidId:
            raise HTTPException(status_code=400, detail="Invalid user_id format")
        requester = mongo_coll.find_one({"_id": obj_id})
        if not requester:
            raise HTTPException(status_code=404, detail="user_id not found")
        if gender is None:
            gender = requester.get("Gender")
        if min_age is None and max_age is None and requester.get("Age") is not None:
            age = int(requester["Age"])  # type: ignore
            min_age = max(18, age - age_tolerance)
            max_age = age + age_tolerance
        if query is None:
            # use their stated preference or about as the vector query
            query = requester.get("Partner_Preference") or requester.get("About") or ""

    if not query:
        query = "looking for suitable partner"

    mongo_filter = build_mongo_filter(
        caste=caste,
        sect=sect,
        gender=gender,
        marital_status=marital_status,
        state=state,
        min_age=min_age,
        max_age=max_age,
        match_opposite_gender=not same_gender,
    )

    start = time.time()
    results, candidate_count = hybrid_search(
        query_text=query,
        mongo_coll=mongo_coll,
        top_k=top_k,
        mongo_filter=mongo_filter,
    )
    elapsed = time.time() - start

    return {
        "query": query,
        "filters": mongo_filter,
        "candidates": candidate_count,
        "took_ms": round(elapsed * 1000, 2),
        "results": results,
    }


@app.post("/analytics/track", response_model=Dict[str, str])
def track_profile_view(view: ProfileView):
    """Track profile views and user interactions."""
    from datetime import datetime
    
    doc = view.model_dump()
    if not doc.get("timestamp"):
        doc["timestamp"] = datetime.utcnow().isoformat()
    
    analytics_coll.insert_one(doc)
    return {"status": "tracked", "viewer_id": view.viewer_id, "viewed_profile_id": view.viewed_profile_id}


@app.get("/analytics/user/{user_id}", response_model=Dict[str, Any])
def get_user_analytics(user_id: str):
    """Get analytics for a specific user's behavior."""
    views = list(analytics_coll.find({"viewer_id": user_id}).sort("timestamp", -1).limit(100))
    
    # Calculate engagement metrics
    total_views = len(views)
    avg_time = sum(v.get("time_spent_seconds", 0) for v in views) / total_views if total_views > 0 else 0
    
    # Get most viewed profiles
    from collections import Counter
    viewed_profiles = Counter(v["viewed_profile_id"] for v in views)
    top_viewed = [{"profile_id": pid, "count": cnt} for pid, cnt in viewed_profiles.most_common(10)]
    
    # Serialize MongoDB documents
    for view in views:
        if "_id" in view:
            view["_id"] = str(view["_id"])
    
    return {
        "user_id": user_id,
        "total_views": total_views,
        "avg_time_spent": round(avg_time, 2),
        "top_viewed_profiles": top_viewed,
        "recent_views": views[:20]
    }


@app.get("/match/advanced", response_model=Dict[str, Any])
def advanced_match(
    user_id: str = Query(..., description="User ID for advanced 3-stage matching"),
    top_k: int = Query(10, ge=1, le=50),
):
    """
    Advanced 3-stage matching pipeline:
    Stage 1: KMeans clustering - Filter to same cluster
    Stage 2: RAG vector search - Rank by semantic similarity
    Stage 3: Behavior filtering - Re-rank by user engagement patterns
    """
    try:
        obj_id = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid user_id format")
    
    requester = mongo_coll.find_one({"_id": obj_id})
    if not requester:
        raise HTTPException(status_code=404, detail="user_id not found")
    
    start = time.time()
    stage_times = {}
    
    # ========== STAGE 1: KMeans Clustering Filter ==========
    stage1_start = time.time()
    user_cluster = get_user_cluster(user_id)
    
    # Get users in same cluster
    cluster_user_ids = []
    if user_cluster is not None and cluster_cache:
        cluster_user_ids = [uid for uid, cluster in cluster_cache.items() 
                           if cluster == user_cluster and uid != user_id]
        print(f"[Stage 1] Found {len(cluster_user_ids)} users in cluster {user_cluster}")
    
    # Fallback to all users if clustering failed or cluster too small
    if len(cluster_user_ids) < 5:
        print(f"[Stage 1] ⚠️ Cluster too small ({len(cluster_user_ids)} users), expanding to all users")
        all_user_ids = [str(u["_id"]) for u in mongo_coll.find({"_id": {"$ne": obj_id}}, {"_id": 1})]
        print(f"[Stage 1] ✅ Total users available: {len(all_user_ids)}")
        cluster_user_ids = all_user_ids
    
    stage_times["stage1_clustering_ms"] = round((time.time() - stage1_start) * 1000, 2)
    
    # ========== STAGE 2: RAG Vector Search ==========
    stage2_start = time.time()
    
    # Build filters
    gender = requester.get("Gender")
    query = requester.get("Partner_Preference") or requester.get("About") or "looking for suitable partner"
    age = requester.get("Age")
    min_age = max(18, age - 5) if age else 18
    max_age = (age + 5) if age else 80
    
    mongo_filter = build_mongo_filter(
        caste=None,
        sect=None,
        gender=gender,
        marital_status=None,
        state=None,
        min_age=min_age,
        max_age=max_age,
        match_opposite_gender=True,
    )
    
    # Add cluster filter to mongo query
    mongo_filter["_id"] = {"$in": [ObjectId(uid) for uid in cluster_user_ids[:1000]]}
    
    # Perform RAG search
    results, candidate_count = hybrid_search(
        query_text=query,
        mongo_coll=mongo_coll,
        top_k=min(top_k * 3, 30),  # Get more for stage 3 filtering
        mongo_filter=mongo_filter,
    )
    
    stage_times["stage2_rag_ms"] = round((time.time() - stage2_start) * 1000, 2)
    
    # ========== STAGE 3: Behavior-Based Filtering ==========
    stage3_start = time.time()
    
    # Get user's analytics data
    user_views = list(analytics_coll.find({"viewer_id": user_id}).limit(100))
    
    # Apply behavioral filtering
    results = filter_by_user_behavior(results, user_id, user_views)
    
    # Limit to top_k after all filtering
    results = results[:top_k]
    
    stage_times["stage3_behavior_ms"] = round((time.time() - stage3_start) * 1000, 2)
    
    elapsed = time.time() - start
    
    # Serialize filters to remove ObjectId instances and convert numpy types
    def serialize_value(val):
        """Recursively serialize values, converting ObjectIds to strings and numpy types to Python types."""
        if isinstance(val, ObjectId):
            return str(val)
        elif isinstance(val, (np.integer, np.floating)):
            return val.item()
        elif isinstance(val, np.ndarray):
            return val.tolist()
        elif isinstance(val, dict):
            return {k: serialize_value(v) for k, v in val.items()}
        elif isinstance(val, list):
            return [serialize_value(item) for item in val]
        else:
            return val
    
    serialized_filter = serialize_value(mongo_filter)
    
    return {
        "query": query,
        "user_id": user_id,
        "user_cluster": int(user_cluster) if user_cluster is not None else None,
        "filters": serialized_filter,
        "candidates": candidate_count,
        "cluster_size": len(cluster_user_ids),
        "personalized": True,
        "advanced_pipeline": True,
        "behavior_data_points": len(user_views),
        "stage_times": stage_times,
        "total_ms": round(elapsed * 1000, 2),
        "results": results,
    }


@app.get("/match/personalized", response_model=Dict[str, Any])
def personalized_match(
    user_id: str = Query(..., description="User ID for personalized recommendations"),
    top_k: int = Query(10, ge=1, le=50),
):
    """
    Personalized matching using RAG + user behavior analytics.
    Combines vector similarity with user interaction patterns.
    """
    try:
        obj_id = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid user_id format")
    
    requester = mongo_coll.find_one({"_id": obj_id})
    if not requester:
        raise HTTPException(status_code=404, detail="user_id not found")
    
    # Get user's viewing history
    user_views = list(analytics_coll.find({"viewer_id": user_id}).limit(100))
    
    # Build preference query
    gender = requester.get("Gender")
    query = requester.get("Partner_Preference") or requester.get("About") or "looking for suitable partner"
    
    # Calculate age range
    age = requester.get("Age")
    min_age = max(18, age - 5) if age else 18
    max_age = (age + 5) if age else 80
    
    # Build filters
    mongo_filter = build_mongo_filter(
        caste=None,
        sect=None,
        gender=gender,
        marital_status=None,
        state=None,
        min_age=min_age,
        max_age=max_age,
        match_opposite_gender=True,
    )
    
    start = time.time()
    results, candidate_count = hybrid_search(
        query_text=query,
        mongo_coll=mongo_coll,
        top_k=top_k * 3,  # Get more candidates for re-ranking
        mongo_filter=mongo_filter,
    )
    
    # Apply graph-based scoring using user behavior
    if user_views:
        # Calculate engagement scores
        viewed_profiles = {}
        for view in user_views:
            profile_id = view["viewed_profile_id"]
            time_spent = view.get("time_spent_seconds", 0)
            interaction = view.get("interaction_type", "view")
            
            if profile_id not in viewed_profiles:
                viewed_profiles[profile_id] = {"time": 0, "views": 0, "likes": 0}
            
            viewed_profiles[profile_id]["time"] += time_spent
            viewed_profiles[profile_id]["views"] += 1
            if interaction == "like":
                viewed_profiles[profile_id]["likes"] += 1
        
        # Get profiles similar to ones user engaged with
        high_engagement = [pid for pid, data in viewed_profiles.items() 
                          if data["time"] > 30 or data["likes"] > 0]
        
        # Boost scores for similar profiles
        for result in results:
            profile_id = result["_id"]
            base_score = 1.0
            
            # Boost if user previously viewed
            if profile_id in viewed_profiles:
                engagement = viewed_profiles[profile_id]
                # Time-based boost (1-20% boost based on time spent)
                time_boost = min(engagement["time"] / 300.0, 0.2)
                # Like boost (30% if liked)
                like_boost = 0.3 if engagement["likes"] > 0 else 0
                base_score += time_boost + like_boost
            
            # Find similar attributes to high-engagement profiles
            if high_engagement:
                similarity_boost = 0
                for engaged_id in high_engagement[:5]:
                    engaged_profile = mongo_coll.find_one({"_id": ObjectId(engaged_id)})
                    if engaged_profile:
                        # Boost for matching attributes
                        if engaged_profile.get("Caste") == result.get("Caste"):
                            similarity_boost += 0.1
                        if engaged_profile.get("State") == result.get("State"):
                            similarity_boost += 0.1
                        if engaged_profile.get("Sect") == result.get("Sect"):
                            similarity_boost += 0.05
                
                base_score += similarity_boost
            
            result["personalization_score"] = round(base_score, 3)
        
        # Re-rank by personalization score
        results.sort(key=lambda x: x.get("personalization_score", 1.0), reverse=True)
    
    # Limit to top_k after re-ranking
    results = results[:top_k]
    
    elapsed = time.time() - start
    
    return {
        "query": query,
        "user_id": user_id,
        "filters": mongo_filter,
        "candidates": candidate_count,
        "personalized": True,
        "behavior_data_points": len(user_views),
        "took_ms": round(elapsed * 1000, 2),
        "results": results,
    }


@app.post("/clusters/rebuild", response_model=Dict[str, Any])
def rebuild_clusters():
    """Force rebuild KMeans clusters from current user data."""
    try:
        build_kmeans_clusters(force_rebuild=True)
        
        n_users = mongo_coll.count_documents({})
        n_clusters = len(set(cluster_cache.values())) if cluster_cache else 0
        
        return {
            "status": "success",
            "message": "Clusters rebuilt successfully",
            "total_users": n_users,
            "n_clusters": n_clusters,
            "users_clustered": len(cluster_cache)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cluster rebuild failed: {str(e)}")


@app.get("/clusters/status", response_model=Dict[str, Any])
def cluster_status():
    """Get current clustering status and statistics."""
    last_build = clusters_coll.find_one({"_id": "last_build_time"})
    model_info = clusters_coll.find_one({"_id": "kmeans_model"})
    
    cluster_sizes = {}
    for user_id, cluster in cluster_cache.items():
        cluster_sizes[cluster] = cluster_sizes.get(cluster, 0) + 1
    
    return {
        "clustering_enabled": kmeans_model is not None,
        "last_build": last_build.get("timestamp") if last_build else None,
        "n_clusters": model_info.get("n_clusters") if model_info else 0,
        "users_clustered": len(cluster_cache),
        "cluster_distribution": cluster_sizes,
        "model_cached": kmeans_model is not None
    }


if __name__ == "__main__":
    import uvicorn
    print("[Startup] Starting MatriAI API server...")
    print("[Info] For auto-reload, use: uvicorn main:app --reload --host 0.0.0.0 --port 8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)

