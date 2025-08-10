# mongodb_utils.py
import pymongo
from pymongo import MongoClient
import traceback

# Connect to MongoDB
def mongo_connect():
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client['academicworld']
        print("MongoDB Connection Successful!")
        return db
    except Exception as e:
        print(f"MongoDB Connection Error: {e}")
        return None

# Get all unique keywords for the dropdown
def get_all_keywords():
    try:
        db = mongo_connect()
        if db is None:
            return []
        keywords = db.faculty.distinct("keywords.name")
        keywords = [k for k in keywords if k and k.strip()]
        return sorted(keywords)
    except Exception as e:
        print(f"Error getting keywords: {e}")
        return []

# Get top faculty by keyword
def get_top_faculty_by_keyword(keyword, limit=10):
    try:
        db = mongo_connect()
        if db is None:
            return []
        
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
        
        # Format the results for the dashboard
        formatted_results = []
        for i, faculty in enumerate(results):
            formatted_results.append({
                'rank': i + 1,
                'name': faculty.get('name', 'N/A'),
                'affiliation': faculty.get('affiliation', 'N/A'),
                'keyword_score': round(faculty.get('keyword_score', 0), 2),
                'email': faculty.get('email', 'N/A'),
                'phone': faculty.get('phone', 'N/A')
            })
        
        return formatted_results
    except Exception as e:
        print(f"Error getting top faculty by keyword: {e}")
        traceback.print_exc()
        return []

# Get faculty research statistics by keyword
def get_faculty_keyword_stats(keyword):
    try:
        db = mongo_connect()
        if db is None:
            return {}
        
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
    except Exception as e:
        print(f"Error getting faculty keyword stats: {e}")
        return {}

# NEW FUNCTIONS FOR KEYWORD POPULARITY WIDGET

# Get all keywords from publications for dropdown
def get_publication_keywords():
    """Get all unique keywords from publications collection"""
    try:
        db = mongo_connect()
        if db is None:
            return []
        
        # Get keywords from publications collection
        keywords = db.publications.distinct("keywords.name")
        keywords = [k for k in keywords if k and k.strip()]
        return sorted(keywords)
    except Exception as e:
        print(f"Error getting publication keywords: {e}")
        return []

# Get keyword popularity across universities based on publications
def get_keyword_popularity_by_university(keyword, limit=15):
    """
    Get keyword popularity across universities based on publication data.
    Returns universities ranked by number of publications containing the keyword.
    """
    try:
        db = mongo_connect()
        if db is None:
            return []
        
        pipeline = [
            # Match publications that have the specified keyword
            {"$match": {"keywords.name": keyword}},
            
            # Unwind the authors array to work with individual authors
            {"$unwind": "$authors"},
            
            # Group by university (affiliation) and count publications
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
            
            # Filter out null/empty university names
            {"$match": {"_id": {"$ne": None, "$ne": ""}}},
            
            # Sort by publication count (descending)
            {"$sort": {"publication_count": -1}},
            
            # Limit results
            {"$limit": limit},
            
            # Project final fields
            {"$project": {
                "university": "$_id",
                "publication_count": 1,
                "avg_keyword_score": {
                    "$round": [
                        {"$divide": ["$total_keyword_score", "$publication_count"]}, 
                        2
                    ]
                },
                "_id": 0
            }}
        ]
        
        results = list(db.publications.aggregate(pipeline))
        
        # Format results for visualization
        formatted_results = []
        for i, result in enumerate(results):
            formatted_results.append({
                'rank': i + 1,
                'university': result.get('university', 'Unknown'),
                'publication_count': result.get('publication_count', 0),
                'avg_keyword_score': result.get('avg_keyword_score', 0)
            })
        
        return formatted_results
        
    except Exception as e:
        print(f"Error getting keyword popularity by university: {e}")
        traceback.print_exc()
        return []

# Get overall statistics for a keyword across all publications
def get_keyword_publication_stats(keyword):
    """Get overall statistics for a keyword across all publications"""
    try:
        db = mongo_connect()
        if db is None:
            return {}
        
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
                'total_publications': stats.get('total_publications', 0),
                'unique_universities': stats.get('unique_universities_count', 0),
                'total_authors': stats.get('total_authors', 0),
                'avg_year': stats.get('avg_year', 0),
                'total_citations': stats.get('total_citations', 0)
            }
        return {}
        
    except Exception as e:
        print(f"Error getting keyword publication stats: {e}")
        return {}

# Alternative method using faculty-publication relationships if direct publication data isn't available
def get_keyword_popularity_via_faculty(keyword, limit=15):
    """
    Alternative method: Get keyword popularity by counting faculty with the keyword per university
    """
    try:
        db = mongo_connect()
        if db is None:
            return []
        
        pipeline = [
            # Match faculty who have the specified keyword
            {"$match": {"keywords.name": keyword}},
            
            # Unwind keywords to work with individual keyword scores
            {"$unwind": "$keywords"},
            {"$match": {"keywords.name": keyword}},
            
            # Group by university
            {"$group": {
                "_id": "$affiliation.name",
                "faculty_count": {"$sum": 1},
                "total_score": {"$sum": "$keywords.score"},
                "avg_score": {"$avg": "$keywords.score"}
            }},
            
            # Filter out null/empty university names
            {"$match": {"_id": {"$ne": None, "$ne": ""}}},
            
            # Sort by faculty count
            {"$sort": {"faculty_count": -1}},
            
            # Limit results
            {"$limit": limit},
            
            # Project final fields
            {"$project": {
                "university": "$_id",
                "faculty_count": 1,
                "avg_score": {"$round": ["$avg_score", 2]},
                "_id": 0
            }}
        ]
        
        results = list(db.faculty.aggregate(pipeline))
        
        # Format results
        formatted_results = []
        for i, result in enumerate(results):
            formatted_results.append({
                'rank': i + 1,
                'university': result.get('university', 'Unknown'),
                'faculty_count': result.get('faculty_count', 0),
                'avg_score': result.get('avg_score', 0)
            })
        
        return formatted_results
        
    except Exception as e:
        print(f"Error getting keyword popularity via faculty: {e}")
        traceback.print_exc()
        return []

# In your mongodb_utils.py file, update the get_keyword_popularity_via_faculty function:

def get_keyword_popularity_via_faculty(keyword, limit=15):
    """
    Alternative method: Get keyword popularity by counting faculty with the keyword per university
    Sorted by average keyword score (highest to lowest)
    """
    try:
        db = mongo_connect()
        if db is None:
            return []
        
        pipeline = [
            # Match faculty who have the specified keyword
            {"$match": {"keywords.name": keyword}},
            # Unwind keywords to work with individual keyword scores
            {"$unwind": "$keywords"},
            {"$match": {"keywords.name": keyword}},
            # Group by university
            {"$group": {
                "_id": "$affiliation.name",
                "faculty_count": {"$sum": 1},
                "total_score": {"$sum": "$keywords.score"},
                "avg_score": {"$avg": "$keywords.score"}
            }},
            # Filter out null/empty university names
            {"$match": {"_id": {"$ne": None, "$ne": ""}}},
            # Sort by average score (descending - highest to lowest)
            {"$sort": {"avg_score": -1}},
            # Limit results
            {"$limit": limit},
            # Project final fields
            {"$project": {
                "university": "$_id",
                "faculty_count": 1,
                "avg_score": {"$round": ["$avg_score", 2]},
                "_id": 0
            }}
        ]
        
        results = list(db.faculty.aggregate(pipeline))
        
        # Format results
        formatted_results = []
        for i, result in enumerate(results):
            formatted_results.append({
                'rank': i + 1,
                'university': result.get('university', 'Unknown'),
                'faculty_count': result.get('faculty_count', 0),
                'avg_score': result.get('avg_score', 0)
            })
        
        return formatted_results
        
    except Exception as e:
        print(f"Error getting keyword popularity via faculty: {e}")
        traceback.print_exc()
        return []

# Add this function to your mongodb_utils.py file

def get_top_universities_with_faculty_publications(keyword, top_n=3):
    """
    Get top N universities by average keyword score with detailed faculty and publication information
    """
    try:
        db = mongo_connect()
        if db is None:
            return []
        
        # First, get the top universities by average score
        university_pipeline = [
            {"$match": {"keywords.name": keyword}},
            {"$unwind": "$keywords"},
            {"$match": {"keywords.name": keyword}},
            {"$group": {
                "_id": "$affiliation.name",
                "faculty_count": {"$sum": 1},
                "avg_score": {"$avg": "$keywords.score"}
            }},
            {"$match": {"_id": {"$ne": None, "$ne": ""}}},
            {"$sort": {"avg_score": -1}},
            {"$limit": top_n},
            {"$project": {
                "university": "$_id",
                "faculty_count": 1,
                "avg_score": {"$round": ["$avg_score", 2]},
                "_id": 0
            }}
        ]
        
        top_universities = list(db.faculty.aggregate(university_pipeline))
        
        detailed_results = []
        
        for rank, univ_data in enumerate(top_universities, 1):
            university_name = univ_data['university']
            
            # Get faculty details for this university with the keyword
            faculty_pipeline = [
                {
                    "$match": {
                        "affiliation.name": university_name,
                        "keywords.name": keyword
                    }
                },
                {"$unwind": "$keywords"},
                {"$match": {"keywords.name": keyword}},
                {
                    "$project": {
                        "faculty_id": "$_id",
                        "name": 1,
                        "email": 1,
                        "phone": 1,
                        "keyword_score": "$keywords.score",
                        "_id": 0
                    }
                },
                {"$sort": {"keyword_score": -1}}
            ]
            
            faculty_details = list(db.faculty.aggregate(faculty_pipeline))
            
            # Get publications for each faculty member
            faculty_with_publications = []
            
            for faculty in faculty_details:
                # Get publications for this faculty member
                publications_pipeline = [
                    {
                        "$match": {
                            "authors.id": faculty['faculty_id'],
                            "keywords.name": keyword
                        }
                    },
                    {
                        "$project": {
                            "title": 1,
                            "year": 1,
                            "venue": 1,
                            "numCitations": 1,
                            "keyword_scores": {
                                "$filter": {
                                    "input": "$keywords",
                                    "cond": {"$eq": ["$$this.name", keyword]}
                                }
                            },
                            "_id": 0
                        }
                    },
                    {"$sort": {"numCitations": -1}},
                    {"$limit": 5}  # Top 5 publications per faculty
                ]
                
                publications = list(db.publications.aggregate(publications_pipeline))
                
                faculty_info = {
                    'name': faculty['name'],
                    'email': faculty.get('email', 'N/A'),
                    'phone': faculty.get('phone', 'N/A'),
                    'keyword_score': round(faculty['keyword_score'], 2),
                    'publications': []
                }
                
                for pub in publications:
                    keyword_score = pub['keyword_scores'][0]['score'] if pub['keyword_scores'] else 0
                    faculty_info['publications'].append({
                        'title': pub.get('title', 'N/A'),
                        'year': pub.get('year', 'N/A'),
                        'venue': pub.get('venue', 'N/A'),
                        'citations': pub.get('numCitations', 0),
                        'keyword_score': round(keyword_score, 2)
                    })
                
                faculty_with_publications.append(faculty_info)
            
            detailed_results.append({
                'rank': rank,
                'university': university_name,
                'avg_score': univ_data['avg_score'],
                'faculty_count': univ_data['faculty_count'],
                'faculty_details': faculty_with_publications
            })
        
        return detailed_results
        
    except Exception as e:
        print(f"Error getting detailed university information: {e}")
        traceback.print_exc()
        return []


def format_university_details_for_display(keyword, top_n=3):
    """
    Format the detailed university information for easy reading
    """
    try:
        detailed_data = get_top_universities_with_faculty_publications(keyword, top_n)
        
        if not detailed_data:
            return "No data found for the specified keyword."
        
        formatted_output = f"\n📊 TOP {top_n} UNIVERSITIES FOR KEYWORD: '{keyword.upper()}'\n"
        formatted_output += "=" * 60 + "\n\n"
        
        for univ_data in detailed_data:
            formatted_output += f"🏆 RANK #{univ_data['rank']}: {univ_data['university']}\n"
            formatted_output += f"   Average Score: {univ_data['avg_score']} | Faculty Count: {univ_data['faculty_count']}\n"
            formatted_output += "-" * 50 + "\n"
            
            for i, faculty in enumerate(univ_data['faculty_details'], 1):
                formatted_output += f"   👨‍🏫 Faculty #{i}: {faculty['name']}\n"
                formatted_output += f"      Score: {faculty['keyword_score']} | Email: {faculty['email']}\n"
                
                if faculty['publications']:
                    formatted_output += f"      📚 Top Publications ({len(faculty['publications'])}):\n"
                    for j, pub in enumerate(faculty['publications'], 1):
                        formatted_output += f"         {j}. {pub['title'][:80]}{'...' if len(pub['title']) > 80 else ''}\n"
                        formatted_output += f"            Year: {pub['year']} | Citations: {pub['citations']} | Score: {pub['keyword_score']}\n"
                else:
                    formatted_output += f"      📚 No publications found with this keyword\n"
                
                formatted_output += "\n"
            
            formatted_output += "\n"
        
        return formatted_output
        
    except Exception as e:
        print(f"Error formatting university details: {e}")
        return f"Error retrieving data: {str(e)}"