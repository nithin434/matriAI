"""
Performance benchmarking for Matrimony AI search
"""
import time
import statistics
import requests
from typing import List

BASE_URL = "http://localhost:8000"

def benchmark_query(params: dict, iterations: int = 10) -> dict:
    """Run a query multiple times and collect timing stats"""
    times = []
    
    print(f"\nBenchmarking: {params.get('query', 'user-based search')[:40]}...")
    
    for i in range(iterations):
        start = time.time()
        try:
            response = requests.get(f"{BASE_URL}/match", params=params, timeout=30)
            elapsed = (time.time() - start) * 1000  # Convert to ms
            
            if response.status_code == 200:
                times.append(elapsed)
                data = response.json()
                if i == 0:
                    print(f"  Candidates: {data.get('candidates'):,}")
                    print(f"  Results: {len(data.get('results', []))}")
        except Exception as e:
            print(f"  Error on iteration {i+1}: {e}")
    
    if not times:
        return {"error": "No successful requests"}
    
    return {
        "min": min(times),
        "max": max(times),
        "mean": statistics.mean(times),
        "median": statistics.median(times),
        "stdev": statistics.stdev(times) if len(times) > 1 else 0,
        "iterations": len(times)
    }

def print_stats(name: str, stats: dict):
    """Pretty print benchmark statistics"""
    print(f"\n{name}:")
    print(f"  Iterations: {stats.get('iterations', 0)}")
    print(f"  Min:        {stats.get('min', 0):.2f} ms")
    print(f"  Max:        {stats.get('max', 0):.2f} ms")
    print(f"  Mean:       {stats.get('mean', 0):.2f} ms")
    print(f"  Median:     {stats.get('median', 0):.2f} ms")
    print(f"  Std Dev:    {stats.get('stdev', 0):.2f} ms")

def main():
    print("="*60)
    print("  MATRIMONY AI - PERFORMANCE BENCHMARK")
    print("="*60)
    
    iterations = 10
    
    # Test 1: Small candidate set (specific filters)
    print("\n[1/4] Testing: SMALL CANDIDATE SET (highly filtered)")
    stats1 = benchmark_query({
        "query": "educated professional software engineer",
        "gender": "Female",
        "caste": "Syed",
        "state": "Maharashtra",
        "min_age": 28,
        "max_age": 32,
        "top_k": 10
    }, iterations)
    print_stats("Small Candidate Set", stats1)
    
    # Test 2: Medium candidate set
    print("\n[2/4] Testing: MEDIUM CANDIDATE SET (moderate filters)")
    stats2 = benchmark_query({
        "query": "caring understanding partner",
        "gender": "Male",
        "state": "Karnataka",
        "min_age": 25,
        "max_age": 35,
        "top_k": 10
    }, iterations)
    print_stats("Medium Candidate Set", stats2)
    
    # Test 3: Large candidate set
    print("\n[3/4] Testing: LARGE CANDIDATE SET (minimal filters)")
    stats3 = benchmark_query({
        "query": "suitable match",
        "gender": "Female",
        "min_age": 20,
        "max_age": 50,
        "top_k": 20
    }, iterations)
    print_stats("Large Candidate Set", stats3)
    
    # Test 4: Different top_k values
    print("\n[4/4] Testing: VARYING TOP_K VALUES")
    for k in [5, 10, 20, 50]:
        stats = benchmark_query({
            "query": "good family values",
            "gender": "Male",
            "min_age": 25,
            "max_age": 35,
            "top_k": k
        }, iterations=5)
        print(f"  top_k={k:2d}: {stats.get('mean', 0):6.2f} ms (mean)")
    
    print("\n" + "="*60)
    print("  BENCHMARK COMPLETE")
    print("="*60)
    
    # Summary
    print("\nSUMMARY:")
    if stats1.get('mean', 0) < 500:
        print("  ✓ Small queries: EXCELLENT")
    elif stats1.get('mean', 0) < 1000:
        print("  ✓ Small queries: GOOD")
    else:
        print("  ⚠ Small queries: NEEDS OPTIMIZATION")
    
    if stats3.get('mean', 0) < 2000:
        print("  ✓ Large queries: GOOD")
    elif stats3.get('mean', 0) < 5000:
        print("  ⚠ Large queries: ACCEPTABLE")
    else:
        print("  ✗ Large queries: SLOW")
    
    print()

if __name__ == "__main__":
    try:
        # Quick health check
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("✗ API health check failed")
            exit(1)
        
        main()
    except requests.exceptions.ConnectionError:
        print(f"✗ Cannot connect to API at {BASE_URL}")
        print("  Make sure the server is running")
        exit(1)
