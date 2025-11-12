"""
Interactive testing tool for Matrimony AI
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def print_result(user, index):
    """Print a single user result"""
    print(f"\n  [{index}] User ID: {user.get('_id')}")
    print(f"      Age: {user.get('Age')} | Gender: {user.get('Gender')} | Status: {user.get('Marital_Status')}")
    print(f"      Caste: {user.get('Caste')} | Sect: {user.get('Sect')} | State: {user.get('State')}")
    if user.get('content'):
        print(f"      Profile: {user.get('content')[:150]}...")

def search_interactive():
    """Interactive search interface"""
    print("\n" + "="*60)
    print("  MATRIMONY AI - INTERACTIVE SEARCH")
    print("="*60)
    
    # Get search parameters
    query = input("\nWhat are you looking for? (e.g., 'educated caring partner'): ").strip()
    if not query:
        query = "looking for suitable partner"
    
    your_gender = input("Your gender (Male/Female): ").strip()
    
    # Age range
    min_age = input("Minimum age (press Enter to skip): ").strip()
    max_age = input("Maximum age (press Enter to skip): ").strip()
    
    # Optional filters
    caste = input("Caste (press Enter to skip): ").strip()
    sect = input("Sect (press Enter to skip): ").strip()
    state = input("State (press Enter to skip): ").strip()
    marital_status = input("Marital Status (press Enter to skip): ").strip()
    
    # Top K
    top_k = input("How many results? (default 10): ").strip()
    if not top_k:
        top_k = "10"
    
    # Build params
    params = {
        "query": query,
        "top_k": top_k
    }
    
    if your_gender:
        params["gender"] = your_gender
    if min_age:
        params["min_age"] = min_age
    if max_age:
        params["max_age"] = max_age
    if caste:
        params["caste"] = caste
    if sect:
        params["sect"] = sect
    if state:
        params["state"] = state
    if marital_status:
        params["marital_status"] = marital_status
    
    print("\n" + "-"*60)
    print("Searching...")
    print("-"*60)
    
    try:
        response = requests.get(f"{BASE_URL}/match", params=params, timeout=30)
        
        if response.status_code != 200:
            print(f"Error: {response.status_code} - {response.text}")
            return
        
        data = response.json()
        
        print(f"\nQuery: {data.get('query')}")
        print(f"Filters Applied: {json.dumps(data.get('filters', {}), indent=2)}")
        print(f"Candidates Found: {data.get('candidates'):,}")
        print(f"Response Time: {data.get('took_ms')} ms")
        print(f"\nTop {len(data.get('results', []))} Matches:")
        print("-"*60)
        
        for i, user in enumerate(data.get('results', []), 1):
            print_result(user, i)
        
        print("\n" + "="*60)
        
    except requests.exceptions.ConnectionError:
        print(f"\n✗ Cannot connect to API at {BASE_URL}")
        print("  Make sure the server is running")
    except Exception as e:
        print(f"\n✗ Error: {e}")

def quick_tests():
    """Run predefined quick tests"""
    print("\n" + "="*60)
    print("  QUICK TEST SCENARIOS")
    print("="*60)
    
    tests = [
        {
            "name": "Young Professionals (25-30)",
            "params": {
                "query": "educated professional from good family",
                "gender": "Female",
                "min_age": 25,
                "max_age": 30,
                "top_k": 5
            }
        },
        {
            "name": "Religious Match (Sunni)",
            "params": {
                "query": "religious family oriented",
                "gender": "Male",
                "sect": "Sunni",
                "min_age": 26,
                "max_age": 35,
                "top_k": 5
            }
        },
        {
            "name": "Never Married Only",
            "params": {
                "query": "caring understanding partner",
                "gender": "Female",
                "marital_status": "Never Married",
                "min_age": 24,
                "max_age": 32,
                "top_k": 5
            }
        }
    ]
    
    for test in tests:
        print(f"\n{'-'*60}")
        print(f"Test: {test['name']}")
        print(f"{'-'*60}")
        
        try:
            response = requests.get(f"{BASE_URL}/match", params=test['params'], timeout=30)
            data = response.json()
            
            print(f"Candidates: {data.get('candidates'):,} | Results: {len(data.get('results', []))} | Time: {data.get('took_ms')} ms")
            
            if data.get('results'):
                print("\nTop 3 matches:")
                for i, user in enumerate(data.get('results', [])[:3], 1):
                    print(f"  {i}. Age {user.get('Age')} {user.get('Gender')} from {user.get('State')} ({user.get('Caste')})")
            
        except Exception as e:
            print(f"Error: {e}")

def main():
    """Main menu"""
    print("\n" + "="*60)
    print("  MATRIMONY AI - TESTING TOOL")
    print("="*60)
    
    # Health check
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"\n✓ API Connected")
            print(f"  Total Users: {data.get('users'):,}")
            print(f"  ChromaDB Collection: {data.get('chroma_collection')}")
        else:
            print("\n✗ API health check failed")
            return
    except:
        print(f"\n✗ Cannot connect to API at {BASE_URL}")
        print("  Make sure the server is running with: docker compose up")
        return
    
    while True:
        print("\n" + "-"*60)
        print("OPTIONS:")
        print("  1. Interactive Search")
        print("  2. Run Quick Tests")
        print("  3. Exit")
        print("-"*60)
        
        choice = input("\nSelect option (1-3): ").strip()
        
        if choice == "1":
            search_interactive()
        elif choice == "2":
            quick_tests()
        elif choice == "3":
            print("\nGoodbye!")
            break
        else:
            print("\nInvalid option. Please select 1, 2, or 3.")

if __name__ == "__main__":
    main()
