"""
Quick data analysis script for matrimony database
"""
import os
from pymongo import MongoClient
from collections import Counter

def analyze_database():
    # Connect
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    mongo_db = os.getenv("MONGO_DB", "aimat")
    mongo_collection = os.getenv("MONGO_COLLECTION", "users")
    
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    coll = db[mongo_collection]
    
    print("="*60)
    print("  MATRIMONY DATABASE ANALYSIS")
    print("="*60)
    
    # Total count
    total = coll.count_documents({})
    print(f"\nTotal Users: {total:,}")
    
    # Gender distribution
    print("\n" + "-"*60)
    print("GENDER DISTRIBUTION")
    print("-"*60)
    male_count = coll.count_documents({"Gender": "Male"})
    female_count = coll.count_documents({"Gender": "Female"})
    print(f"  Male:   {male_count:,} ({male_count/total*100:.1f}%)")
    print(f"  Female: {female_count:,} ({female_count/total*100:.1f}%)")
    
    # Age statistics
    print("\n" + "-"*60)
    print("AGE DISTRIBUTION")
    print("-"*60)
    pipeline = [
        {"$group": {
            "_id": None,
            "min_age": {"$min": "$Age"},
            "max_age": {"$max": "$Age"},
            "avg_age": {"$avg": "$Age"}
        }}
    ]
    age_stats = list(coll.aggregate(pipeline))
    if age_stats:
        stats = age_stats[0]
        print(f"  Min Age: {stats.get('min_age')}")
        print(f"  Max Age: {stats.get('max_age')}")
        print(f"  Avg Age: {stats.get('avg_age', 0):.1f}")
    
    # Age ranges
    age_ranges = [
        ("18-25", 18, 25),
        ("26-30", 26, 30),
        ("31-35", 31, 35),
        ("36-40", 36, 40),
        ("41+", 41, 100)
    ]
    print("\n  Age Ranges:")
    for label, min_age, max_age in age_ranges:
        count = coll.count_documents({"Age": {"$gte": min_age, "$lte": max_age}})
        print(f"    {label}: {count:,} ({count/total*100:.1f}%)")
    
    # Marital Status
    print("\n" + "-"*60)
    print("MARITAL STATUS")
    print("-"*60)
    marital_pipeline = [
        {"$group": {"_id": "$Marital_Status", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    for item in coll.aggregate(marital_pipeline):
        status = item['_id'] or "Not Specified"
        count = item['count']
        print(f"  {status}: {count:,} ({count/total*100:.1f}%)")
    
    # Top Castes
    print("\n" + "-"*60)
    print("TOP 10 CASTES")
    print("-"*60)
    caste_pipeline = [
        {"$group": {"_id": "$Caste", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    for item in coll.aggregate(caste_pipeline):
        caste = item['_id'] or "Not Specified"
        count = item['count']
        print(f"  {caste}: {count:,} ({count/total*100:.1f}%)")
    
    # Top Sects
    print("\n" + "-"*60)
    print("TOP 10 SECTS")
    print("-"*60)
    sect_pipeline = [
        {"$group": {"_id": "$Sect", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    for item in coll.aggregate(sect_pipeline):
        sect = item['_id'] or "Not Specified"
        count = item['count']
        print(f"  {sect}: {count:,} ({count/total*100:.1f}%)")
    
    # Top States
    print("\n" + "-"*60)
    print("TOP 15 STATES")
    print("-"*60)
    state_pipeline = [
        {"$group": {"_id": "$State", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 15}
    ]
    for item in coll.aggregate(state_pipeline):
        state = item['_id'] or "Not Specified"
        count = item['count']
        print(f"  {state}: {count:,} ({count/total*100:.1f}%)")
    
    # Popular search combinations
    print("\n" + "-"*60)
    print("POPULAR COMBINATIONS (Caste + Sect)")
    print("-"*60)
    combo_pipeline = [
        {"$group": {
            "_id": {"caste": "$Caste", "sect": "$Sect"},
            "count": {"$sum": 1}
        }},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    for item in coll.aggregate(combo_pipeline):
        caste = item['_id'].get('caste') or "Not Specified"
        sect = item['_id'].get('sect') or "Not Specified"
        count = item['count']
        print(f"  {caste} + {sect}: {count:,}")
    
    print("\n" + "="*60)
    print("  ANALYSIS COMPLETE")
    print("="*60 + "\n")
    
    client.close()

if __name__ == "__main__":
    try:
        analyze_database()
    except Exception as e:
        print(f"Error: {e}")
