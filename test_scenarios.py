"""
Test different matching scenarios for the Matrimony AI system
"""
import os
import requests
import json
from pymongo import MongoClient
from bson import ObjectId

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def print_results(response_data):
    """Pretty print match results"""
    print(f"\nQuery: {response_data.get('query')}")
    print(f"Filters: {json.dumps(response_data.get('filters', {}), indent=2)}")
    print(f"Candidates: {response_data.get('candidates')}")
    print(f"Response Time: {response_data.get('took_ms')} ms")
    print(f"\nResults ({len(response_data.get('results', []))}):")
    
    for i, user in enumerate(response_data.get('results', [])[:5], 1):
        print(f"\n  {i}. User ID: {user.get('_id')}")
        print(f"     Age: {user.get('Age')} | Gender: {user.get('Gender')} | Status: {user.get('Marital_Status')}")
        print(f"     Caste: {user.get('Caste')} | Sect: {user.get('Sect')} | State: {user.get('State')}")
        print(f"     Content: {user.get('content', '')[:100]}...")

def test_health():
    print_section("Test 1: Health Check")
    response = requests.get(f"{BASE_URL}/health")
    data = response.json()
    print(f"Status: {data.get('status')}")
    print(f"Total Users: {data.get('users'):,}")
    print(f"ChromaDB Collection: {data.get('chroma_collection')}")
    return data.get('status') == 'ok'

def test_semantic_search():
    print_section("Test 2: Semantic Search - Educated Professional")
    params = {
        "query": "educated software engineer from good family",
        "gender": "Female",
        "min_age": 25,
        "max_age": 32,
        "state": "Maharashtra",
        "top_k": 5
    }
    response = requests.get(f"{BASE_URL}/match", params=params)
    print_results(response.json())

def test_caste_specific():
    print_section("Test 3: Caste & Sect Specific Search")
    params = {
        "query": "religious family oriented caring",
        "gender": "Male",
        "caste": "Syed",
        "sect": "Sunni",
        "min_age": 28,
        "max_age": 35,
        "top_k": 5
    }
    response = requests.get(f"{BASE_URL}/match", params=params)
    print_results(response.json())

def test_marital_status():
    print_section("Test 4: Marital Status Filter - Never Married")
    params = {
        "query": "looking for life partner compatible understanding",
        "gender": "Female",
        "marital_status": "Never Married",
        "min_age": 24,
        "max_age": 30,
        "top_k": 5
    }
    response = requests.get(f"{BASE_URL}/match", params=params)
    print_results(response.json())

def test_wide_search():
    print_section("Test 5: Wide Age Range Search")
    params = {
        "query": "suitable match family values",
        "gender": "Male",
        "min_age": 22,
        "max_age": 40,
        "state": "Delhi",
        "top_k": 10
    }
    response = requests.get(f"{BASE_URL}/match", params=params)
    print_results(response.json())

def test_user_based_matching():
    print_section("Test 6: User-Based Matching")
    
    # Get a sample user ID from MongoDB
    try:
        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
        client = MongoClient(mongo_uri)
        user = client.aimat.users.find_one({"Gender": "Female", "Age": {"$gte": 25, "$lte": 30}})
        
        if user:
            user_id = str(user["_id"])
            print(f"\nUsing User: {user_id}")
            print(f"Age: {user.get('Age')} | Gender: {user.get('Gender')} | State: {user.get('State')}")
            
            params = {
                "user_id": user_id,
                "age_tolerance": 5,
                "top_k": 5
            }
            response = requests.get(f"{BASE_URL}/match", params=params)
            print_results(response.json())
        else:
            print("No sample user found in database")
        
        client.close()
    except Exception as e:
        print(f"Error: {e}")

def test_performance():
    print_section("Test 7: Performance Test - Large Candidate Set")
    params = {
        "query": "good partner",
        "gender": "Female",
        "min_age": 20,
        "max_age": 50,
        "top_k": 20
    }
    response = requests.get(f"{BASE_URL}/match", params=params)
    data = response.json()
    print(f"Query: {data.get('query')}")
    print(f"Candidates Filtered: {data.get('candidates'):,}")
    print(f"Results Returned: {len(data.get('results', []))}")
    print(f"Response Time: {data.get('took_ms')} ms")
    
    if data.get('took_ms', 0) < 1000:
        print("✓ Performance: GOOD (< 1 second)")
    elif data.get('took_ms', 0) < 3000:
        print("⚠ Performance: ACCEPTABLE (< 3 seconds)")
    else:
        print("✗ Performance: SLOW (> 3 seconds)")

def test_state_specific():
    print_section("Test 8: State-Specific Search")
    states = ["Karnataka", "Tamil Nadu", "Kerala"]
    
    for state in states:
        params = {
            "query": "educated professional",
            "gender": "Male",
            "state": state,
            "min_age": 26,
            "max_age": 32,
            "top_k": 3
        }
        response = requests.get(f"{BASE_URL}/match", params=params)
        data = response.json()
        print(f"\n{state}: {data.get('candidates')} candidates, {len(data.get('results', []))} results")

def run_all_tests():
    print("\n" + "="*60)
    print("  MATRIMONY AI - COMPREHENSIVE TEST SUITE")
    print("="*60)
    
    try:
        if not test_health():
            print("\n✗ Health check failed. Make sure the server is running.")
            return
        
        test_semantic_search()
        test_caste_specific()
        test_marital_status()
        test_wide_search()
        test_user_based_matching()
        test_performance()
        test_state_specific()
        
        print("\n" + "="*60)
        print("  ✓ ALL TESTS COMPLETED")
        print("="*60 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n✗ Cannot connect to API. Make sure the server is running at", BASE_URL)
    except Exception as e:
        print(f"\n✗ Error: {e}")

if __name__ == "__main__":
    run_all_tests()
