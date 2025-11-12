"""
Find matches for a random unmarried female user
Criteria: Male, higher age, same caste & sect
"""
import os
import random
import requests
from pymongo import MongoClient
from bson import ObjectId

BASE_URL = "http://localhost:8000"

def get_random_unmarried_female():
    """Get a random unmarried female user from MongoDB"""
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    client = MongoClient(mongo_uri)
    db = client.aimat.users
    
    # Find unmarried females
    query = {
        "Gender": "Female",
        "Marital_Status": {"$in": ["Never Married", "Unmarried"]},
        "Age": {"$exists": True, "$ne": None},
        "Caste": {"$exists": True, "$ne": None, "$ne": ""}
    }
    
    # Get total count
    total = db.count_documents(query)
    
    if total == 0:
        print("No unmarried female users found")
        return None, None
    
    # Get random user
    skip = random.randint(0, total - 1)
    user = db.find_one(query, skip=skip)
    
    client.close()
    return user, total

def find_matches(user):
    """Find matches for the user using the API"""
    user_age = user.get("Age")
    user_caste = user.get("Caste")
    user_sect = user.get("Sect")
    user_state = user.get("State")
    
    # Build query - use partner preference if available, else generic
    query = user.get("Partner_Preference") or user.get("About") or "looking for suitable life partner"
    
    # API parameters
    params = {
        "query": query,
        "gender": "Female",  # User's gender (will match opposite gender Male)
        "min_age": user_age + 1,  # Man should be older
        "max_age": user_age + 10,  # Up to 10 years older
        "top_k": 5
    }
    
    # Add filters
    if user_caste:
        params["caste"] = user_caste
    if user_sect:
        params["sect"] = user_sect
    if user_state:
        params["state"] = user_state
    
    try:
        response = requests.get(f"{BASE_URL}/match", params=params, timeout=30)
        
        if response.status_code == 200:
            return response.json(), params
        else:
            print(f"API Error: {response.status_code}")
            return None, params
    except Exception as e:
        print(f"Error: {e}")
        return None, params

def print_user_profile(user, label="USER PROFILE"):
    """Pretty print user profile"""
    print("\n" + "="*70)
    print(f"  {label}")
    print("="*70)
    print(f"  User ID:        {user.get('_id')}")
    print(f"  Age:            {user.get('Age')} years")
    print(f"  Gender:         {user.get('Gender')}")
    print(f"  Marital Status: {user.get('Marital_Status')}")
    print(f"  Caste:          {user.get('Caste')}")
    print(f"  Sect:           {user.get('Sect')}")
    print(f"  State:          {user.get('State')}")
    
    if user.get('About'):
        print(f"\n  About:")
        print(f"  {user.get('About')}")
    
    if user.get('Partner_Preference'):
        print(f"\n  Partner Preference:")
        print(f"  {user.get('Partner_Preference')}")
    
    print("="*70)

def print_matches(matches_data, params):
    """Pretty print match results"""
    if not matches_data:
        print("\n✗ No matches found")
        return
    
    print("\n" + "="*70)
    print("  SEARCH CRITERIA")
    print("="*70)
    print(f"  Query:       {matches_data.get('query')}")
    print(f"  Looking for: Male")
    print(f"  Age Range:   {params.get('min_age')}-{params.get('max_age')} years")
    print(f"  Caste:       {params.get('caste', 'Any')}")
    print(f"  Sect:        {params.get('sect', 'Any')}")
    print(f"  State:       {params.get('state', 'Any')}")
    print(f"\n  Candidates:  {matches_data.get('candidates'):,}")
    print(f"  Time:        {matches_data.get('took_ms')} ms")
    print("="*70)
    
    results = matches_data.get('results', [])
    
    if not results:
        print("\n✗ No matches found with the specified criteria")
        print("\nSuggestions:")
        print("  - Try widening the age range")
        print("  - Remove some filters (sect, state)")
        print("  - Generate more embeddings if you have limited data")
        return
    
    print(f"\n{'='*70}")
    print(f"  TOP {len(results)} RECOMMENDED MATCHES")
    print(f"{'='*70}")
    
    for i, match in enumerate(results, 1):
        print(f"\n┌─ MATCH #{i} " + "─"*60)
        print(f"│ User ID:        {match.get('_id')}")
        print(f"│ Age:            {match.get('Age')} years")
        print(f"│ Gender:         {match.get('Gender')}")
        print(f"│ Marital Status: {match.get('Marital_Status')}")
        print(f"│ Caste:          {match.get('Caste')}")
        print(f"│ Sect:           {match.get('Sect')}")
        print(f"│ State:          {match.get('State')}")
        
        if match.get('content'):
            print(f"│")
            print(f"│ Profile Summary:")
            # Wrap long text
            content = match.get('content', '')
            max_width = 65
            words = content.split()
            line = "│   "
            for word in words:
                if len(line) + len(word) + 1 > max_width:
                    print(line)
                    line = "│   " + word
                else:
                    line += " " + word if line != "│   " else word
            if line != "│   ":
                print(line)
        
        print("└" + "─"*69)

def main():
    print("\n" + "="*70)
    print("  MATRIMONY AI - FIND MATCHES FOR RANDOM UNMARRIED FEMALE")
    print("="*70)
    
    # Check API health
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("\n✗ API is not responding. Make sure the server is running.")
            return
        
        health_data = response.json()
        print(f"\n✓ API Connected")
        print(f"  Total Users: {health_data.get('users'):,}")
    except:
        print(f"\n✗ Cannot connect to API at {BASE_URL}")
        print("  Run: docker compose up")
        return
    
    # Get random unmarried female
    print("\n🔍 Searching for random unmarried female user...")
    user, total = get_random_unmarried_female()
    
    if not user:
        print("✗ No unmarried female users found in database")
        return
    
    print(f"✓ Found user from pool of {total:,} unmarried females")
    
    # Display user profile
    print_user_profile(user)
    
    # Find matches
    print("\n🔍 Searching for compatible matches...")
    print("   Criteria: Male, older age, same caste & sect")
    
    matches_data, params = find_matches(user)
    
    # Display matches
    print_matches(matches_data, params)
    
    print("\n" + "="*70)
    print("  SEARCH COMPLETE")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
