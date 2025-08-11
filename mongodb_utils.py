# mongodb_utils.py
import pymongo
from pymongo import MongoClient
import traceback

def mongo_connect():
    client = MongoClient('mongodb://localhost:27017/')
    db = client['academicworld']
    print("MongoDB Connection Successful!")
    return db

# Get all unique keywords (Widget 5 Helper)
def get_all_keywords():
    db = mongo_connect()
    ret_list = []
    for keyword in db.faculty.distinct("keywords.name"):
        if keyword:
            ret_list += [keyword.strip()]
    return sorted(ret_list)

# Get top faculty by keyword (Widget 5)
def get_top_faculty_by_keyword(keyword, limit = 10):
    db = mongo_connect()
    pipeline = [
        {"$match": {"keywords.name": keyword}},
        {"$unwind": "$keywords"},
        {"$match": {"keywords.name": keyword}},
        {"$group": {
            "_id": "$_id",
            "name": {"$first": "$name"},
            "affiliation": {"$first": "$affiliation.name"},
            "keyword_score": {"$first": "$keywords.score"},
            "email": {"$first": "$email"},
            "phone": {"$first": "$phone"}
        }},
        {"$sort": {"keyword_score": -1}},
        {"$limit": limit},
        {"$project": {
            "name": 1,
            "affiliation": 1,
            "keyword_score": 1,
            "email": 1,
            "phone": 1,
            "_id": 0
        }}
    ]

    results = list(db.faculty.aggregate(pipeline))
    added_rank = []
    for i, faculty in enumerate(results):
        added_rank.append({
            'rank': i + 1,
            'name': faculty.get('name'),
            'affiliation': faculty.get('affiliation'),
            'keyword_score': round(faculty.get('keyword_score', 0), 2),
            'email': faculty.get('email'),
            'phone': faculty.get('phone')
        })
    return added_rank

# Get faculty research statistics by keyword (Widget 5 Helper)
def get_faculty_keyword_stats(keyword):
    db = mongo_connect()
    pipeline = [
        {"$match": {"keywords.name": keyword}},
        {"$unwind": "$keywords"},
        {"$match": {"keywords.name": keyword}},
        {"$group": {
            "_id": None,
            "total_faculty": {"$sum": 1},
            "avg_score": {"$avg": "$keywords.score"},
            "max_score": {"$max": "$keywords.score"},
            "min_score": {"$min": "$keywords.score"}
        }}
    ]
    result = list(db.faculty.aggregate(pipeline))
    if result:
        stats = result[0]
        return {
            'total_faculty': stats.get('total_faculty', 0),
            'avg_score': round(stats.get('avg_score', 0), 2),
            'max_score': round(stats.get('max_score', 0), 2),
            'min_score': round(stats.get('min_score', 0), 2)
        }
    return {}

# Get all keywords from publications for dropdown (Widget 5)
def get_publication_keywords():
    db = mongo_connect()
    ret_list = []
    for keyword in db.publications.distinct("keywords.name"):
        if keyword:
            ret_list += [keyword.strip()]
    return sorted(ret_list)

# Get keyword popularity across universities based on publications (Widget 6 Helper)
def get_keyword_popularity_by_university(keyword, limit = 15):
    db = mongo_connect()
    pipeline = [
        {"$match": {"keywords.name": keyword}},
        {"$unwind": "$authors"},
        {"$group": {
            "_id": "$authors.affiliation.name",
            "publication_count": {"$sum": 1},
            "total_keyword_score": {"$sum": {
                "$reduce": {
                    "input": "$keywords",
                    "initialValue": 0,
                    "in": {
                        "$cond": [
                            {"$eq": ["$$this.name", keyword]},
                            {"$add": ["$$value", "$$this.score"]},
                            "$$value"
                        ]
                    }
                }
            }}
        }},
        {"$match": {"_id": {"$ne": None, "$ne": ""}}},
        {"$sort": {"publication_count": -1}},
        {"$project": {
            "university": "$_id",
            "publication_count": 1,
            "avg_keyword_score": {
                "$round": [
                    {"$divide": ["$total_keyword_score", "$publication_count"]}, 2
                ]
            }
        }}
    ]
    
    results = list(db.publications.aggregate(pipeline))
    added_rank = []
    for i, result in enumerate(results):
        added_rank.append({
            'rank': i + 1,
            'university': result.get('university'),
            'publication_count': result.get('publication_count'),
            'avg_keyword_score': result.get('avg_keyword_score')
        })
    
    return added_rank

# Get overall statistics for a keyword across all publications (Widget 6)
def get_keyword_publication_stats(keyword):
    db = mongo_connect()
        
    pipeline = [
        {"$match": {"keywords.name": keyword}},
        {"$unwind": "$authors"},
        {"$group": {
            "_id": None,
            "total_publications": {"$sum": 1},
            "unique_universities": {"$addToSet": "$authors.affiliation.name"},
            "total_authors": {"$sum": 1},
            "avg_year": {"$avg": "$year"},
            "total_citations": {"$sum": "$numCitations"}
        }},
        {"$project": {
            "total_publications": 1,
            "unique_universities_count": {"$size": "$unique_universities"},
            "total_authors": 1,
            "avg_year": {"$round": ["$avg_year", 0]},
            "total_citations": 1,
            "_id": 0
        }}
    ]
    result = list(db.publications.aggregate(pipeline))
    if result:
        stats = result[0]
        return {
            'total_publications': stats.get('total_publications'),
            'unique_universities': stats.get('unique_universities_count'),
            'total_authors': stats.get('total_authors'),
            'avg_year': stats.get('avg_year'),
            'total_citations': stats.get('total_citations')
        }
    return {}

def get_keyword_popularity_via_faculty(keyword, limit = 15):
    db = mongo_connect()
    pipeline = [
        {"$match": {"keywords.name": keyword}},
        {"$unwind": "$keywords"},
        {"$match": {"keywords.name": keyword}},
        {"$group": {
            "_id": "$affiliation.name",
            "faculty_count": {"$sum": 1},
            "total_score": {"$sum": "$keywords.score"},
            "avg_score": {"$avg": "$keywords.score"}
        }},
        {"$match": {"_id": {"$ne": None, "$ne": ""}}},
        {"$sort": {"faculty_count": -1}},
        {"$limit": limit},
        {"$project": {
            "university": "$_id",
            "faculty_count": 1,
            "avg_score": {"$round": ["$avg_score", 2]},
            "_id": 0
        }}
    ]
    
    results = list(db.faculty.aggregate(pipeline))
    added_rank = []
    for i, result in enumerate(results):
        added_rank.append({
            'rank': i + 1,
            'university': result.get('university'),
            'faculty_count': result.get('faculty_count'),
            'avg_score': result.get('avg_score')
        })
    return added_rank