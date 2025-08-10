from neo4j import GraphDatabase
import pandas as pd
import traceback

class Neo4jUtils:
    def __init__(self, uri='bolt://localhost:7687', user='neo4j', password='ilovecs411', database="academicworld"):
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self.driver = None
    
    def connect(self):
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            # Test connection
            with self.driver.session(database=self.database) as session:
                result = session.run("MATCH (n) RETURN count(n) as node_count")
                count = result.single()["node_count"]
                print(f"Neo4j connection successful. Found {count} nodes in database '{self.database}'")
                
                # Check if database is empty
                if count == 0:
                    print("WARNING: The database appears to be empty. Please ensure you've imported your data.")
                    
                return True
        except Exception as e:
            print(f"Neo4j connection failed: {e}")
            traceback.print_exc()
            return False
    
    def disconnect(self):
        if self.driver:
            self.driver.close()

    def get_available_keywords_for_clustering(self, min_institutes=2, limit=100):
        """
        Get keywords that have faculty associations across multiple institutes
        """
        if not self.driver:
            success = self.connect()
            if not success:
                print("Failed to connect to Neo4j")
                return []
        
        query = """
        MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD)
        MATCH (f)-[:AFFILIATION_WITH]->(i:INSTITUTE)
        WITH k.name as keyword, 
             COUNT(DISTINCT i) as institute_count,
             COUNT(DISTINCT f) as faculty_count
        WHERE institute_count >= $min_institutes
        RETURN keyword, institute_count, faculty_count
        ORDER BY institute_count DESC, faculty_count DESC, keyword
        LIMIT $limit
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(query, min_institutes=min_institutes, limit=limit)
                return [record["keyword"] for record in result if record.get("keyword")]
        except Exception as e:
            print(f"Error getting available keywords: {e}")
            traceback.print_exc()
            return []

    def get_keyword_university_stats(self, keyword):
        """
        Get overall statistics for a keyword across institutes
        Returns a dictionary with the following keys:
        - institutes: Number of unique institutes with faculty interested in the keyword
        - total_faculty: Total number of faculty interested in the keyword
        - min_faculty: Minimum number of faculty per institute
        - max_faculty: Maximum number of faculty per institute
        - avg_faculty: Average number of faculty per institute
        """
        if not self.driver and not self.connect():
            print("Failed to connect to Neo4j database")
            return {}
            
        # First check if the keyword exists
        check_keyword_query = """
        MATCH (k:KEYWORD {name: $keyword})
        RETURN COUNT(k) as count
        """
        
        # Get detailed statistics
        stats_query = """
        MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
        MATCH (f)-[:AFFILIATION_WITH]->(i:INSTITUTE)
        WITH i, COUNT(DISTINCT f) as faculty_count
        RETURN 
            COUNT(DISTINCT i) as institutes,
            SUM(faculty_count) as total_faculty,
            MIN(faculty_count) as min_faculty,
            MAX(faculty_count) as max_faculty,
            AVG(faculty_count) as avg_faculty
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                # Check if keyword exists
                result = session.run(check_keyword_query, keyword=keyword)
                if not result.single()["count"]:
                    print(f"Keyword '{keyword}' not found in database")
                    return {}
                
                # Get statistics
                result = session.run(stats_query, keyword=keyword)
                record = result.single()
                
                if not record:
                    print(f"No statistics available for keyword '{keyword}'")
                    return {}
                
                # Convert record to dictionary and ensure numeric values
                stats = dict(record)
                for key in stats:
                    if isinstance(stats[key], (int, float)):
                        stats[key] = float(stats[key]) if '.' in str(stats[key]) else int(stats[key])
                
                print(f"Statistics for '{keyword}': {stats}")
                return stats
                
        except Exception as e:
            print(f"Error in get_keyword_university_stats: {str(e)}")
            traceback.print_exc()
            return {}

    def get_university_keyword_clusters(self, keyword, min_faculty=1, limit=None):
        """
        Get institutes clustered by their strength in a specific keyword
        
        Args:
            keyword (str): The research keyword to search for
            min_faculty (int): Minimum number of faculty required for inclusion
            limit (int, optional): Maximum number of results to return
            
        Returns:
            list: List of dictionaries containing institute information with scores
        """
        if not self.driver and not self.connect():
            print("Failed to connect to Neo4j database")
            return []
            
        # First, check if the keyword exists
        check_keyword_query = """
        MATCH (k:KEYWORD {name: $keyword})
        RETURN COUNT(k) as count
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                # Check if keyword exists
                result = session.run(check_keyword_query, keyword=keyword)
                if not result.single()["count"]:
                    print(f"Keyword '{keyword}' not found in database")
                    return []
                
                # Build the query to get university clusters with scores
                query = """
                MATCH (f:FACULTY)-[r:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
                MATCH (f)-[:AFFILIATION_WITH]->(i:INSTITUTE)
                WITH i, 
                     COUNT(DISTINCT f) as faculty_count,
                     SUM(r.score) as total_score,
                     AVG(r.score) as avg_score,
                     MAX(r.score) as max_score
                WHERE faculty_count >= $min_faculty
                RETURN i.name as institute,
                       faculty_count,
                       ROUND(total_score * 100) / 100 as total_score,
                       ROUND(avg_score * 100) / 100 as avg_score,
                       ROUND(max_score * 100) / 100 as max_score,
                       i.photoUrl as photo_url
                ORDER BY total_score DESC
                """
                
                # Add LIMIT clause if specified
                if limit is not None and limit > 0:
                    query += f"\n                LIMIT {int(limit)}"
                
                # Execute the query
                result = session.run(query, keyword=keyword, min_faculty=min_faculty)
                records = [dict(record) for record in result]
                
                if not records:
                    print(f"No universities found for keyword '{keyword}' with min_faculty={min_faculty}")
                else:
                    print(f"Found {len(records)} universities for keyword '{keyword}'")
                
                return records
                
        except Exception as e:
            print(f"Error in get_university_keyword_clusters: {str(e)}")
            traceback.print_exc()
            return []

    def get_university_keyword_network(self, keyword, min_faculty=1):
        """
        Get institute network data for visualization based on shared faculty interests
        Returns a dictionary with 'nodes' and 'edges' keys.
        Nodes represent institutes and edges represent shared faculty interests.
        """
        if not self.driver and not self.connect():
            print("Failed to connect to Neo4j database")
            return {'nodes': [], 'edges': []}
            
        # First check if the keyword exists
        check_keyword_query = """
        MATCH (k:KEYWORD {name: $keyword})
        RETURN COUNT(k) as count
        """
            
        try:
            with self.driver.session(database=self.database) as session:
                # Check if keyword exists
                result = session.run(check_keyword_query, keyword=keyword)
                if not result.single()["count"]:
                    print(f"Keyword '{keyword}' not found in database")
                    return {'nodes': [], 'edges': []}
                
                # First get the list of institutes with faculty counts
                institutes_query = """
                MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
                MATCH (f)-[:AFFILIATION_WITH]->(i:INSTITUTE)
                WITH i, COUNT(DISTINCT f) as faculty_count
                WHERE faculty_count >= $min_faculty
                RETURN i.name as institute, faculty_count, i.photoUrl as photo_url
                ORDER BY faculty_count DESC
                LIMIT 20
                """
                
                result = session.run(institutes_query, keyword=keyword, min_faculty=min_faculty)
                institutes = [dict(record) for record in result]
                
                if not institutes:
                    print(f"No institutes found for keyword '{keyword}' with min_faculty={min_faculty}")
                    return {'nodes': [], 'edges': []}
                
                print(f"Found {len(institutes)} institutes for network visualization")
                
                # Create pairs of institutes for comparison (only top 20 to keep it manageable)
                pairs = []
                for i in range(min(len(institutes), 20)):  # Limit to first 20 institutes
                    for j in range(i+1, min(len(institutes), 20)):
                        pairs.append({
                            'inst1': institutes[i]['institute'],
                            'inst2': institutes[j]['institute']
                        })
                
                if not pairs:
                    print("No institute pairs to compare")
                    return {'nodes': [], 'edges': []}
                
                # Query to find shared faculty between institute pairs
                edges_query = """
                UNWIND $pairs AS pair
                MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
                MATCH (f)-[:AFFILIATION_WITH]->(i1:INSTITUTE {name: pair.inst1})
                WITH pair, f
                MATCH (f)-[:AFFILIATION_WITH]->(i2:INSTITUTE {name: pair.inst2})
                RETURN pair.inst1 as source, pair.inst2 as target, COUNT(DISTINCT f) as weight
                """
                
                # Get edges with weights
                result = session.run(edges_query, keyword=keyword, pairs=pairs)
                edges = [{
                    'source': record['source'],
                    'target': record['target'],
                    'weight': int(record['weight'])
                } for record in result if record['weight'] > 0]
                
                # Create nodes with size based on faculty count
                nodes = [{
                    'id': inst['institute'],
                    'label': inst['institute'],
                    'size': int(inst['faculty_count']),
                    'faculty_count': int(inst['faculty_count']),
                    'photo_url': inst.get('photo_url', ''),
                    'type': 'institute',
                    'avg_score': 0  # Placeholder, can be calculated if needed
                } for inst in institutes]
                
                print(f"Generated network with {len(nodes)} nodes and {len(edges)} edges")
                return {'nodes': nodes, 'edges': edges}
                
        except Exception as e:
            print(f"Error in get_university_keyword_network: {str(e)}")
            traceback.print_exc()
            return {'nodes': [], 'edges': []}

    def get_top_faculty_by_keyword_and_university(self, keyword, institute):
        """
        Get faculty for a specific keyword at a specific institute
        
        Args:
            keyword (str): The research keyword to search for
            institute (str): The name of the institute
            
        Returns:
            list: List of dictionaries containing faculty information
        """
        if not self.driver and not self.connect():
            print("Failed to connect to Neo4j database")
            return []
            
        # First check if the keyword and institute exist
        check_query = """
        MATCH (k:KEYWORD {name: $keyword})
        MATCH (i:INSTITUTE {name: $institute})
        RETURN COUNT(k) as keyword_count, COUNT(i) as institute_count
        """
        
        faculty_query = """
        MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
        MATCH (f)-[:AFFILIATION_WITH]->(i:INSTITUTE {name: $institute})
        RETURN DISTINCT 
            f.name as faculty_name,
            f.email as email,
            f.photoUrl as photo_url,
            f.position as position,
            f.phone as phone,
            f.researchInterest as research_interest
        ORDER BY f.name
        """
        
        try:
            with self.driver.session(database=self.database) as session:
                # Check if keyword and institute exist
                result = session.run(check_query, keyword=keyword, institute=institute)
                record = result.single()
                
                if not record or record["keyword_count"] == 0:
                    print(f"Keyword '{keyword}' not found in database")
                    return []
                if record["institute_count"] == 0:
                    print(f"Institute '{institute}' not found in database")
                    return []
                
                # Get faculty details
                result = session.run(faculty_query, keyword=keyword, institute=institute)
                faculty = [dict(record) for record in result]
                
                if not faculty:
                    print(f"No faculty found for keyword '{keyword}' at {institute}")
                else:
                    print(f"Found {len(faculty)} faculty members for keyword '{keyword}' at {institute}")
                
                return faculty
                
        except Exception as e:
            print(f"Error in get_top_faculty_by_keyword_and_university: {str(e)}")
            traceback.print_exc()
            return []

    def test_database_connection(self):
        """
{{ ... }}
        """
        if not self.driver:
            success = self.connect()
            if not success:
                return "Connection failed"
        
        try:
            with self.driver.session(database="academicworld") as session:
                # Test basic connectivity
                result = session.run("RETURN 1 as test")
                if not result.single():
                    return "Database query failed"
                
                # Check if nodes exist
                result = session.run("MATCH (n) RETURN labels(n) as labels, count(n) as count LIMIT 10")
                node_info = [(record["labels"], record["count"]) for record in result]
                
                # Check for FACULTY and KEYWORD nodes specifically
                result = session.run("MATCH (f:FACULTY) RETURN count(f) as faculty_count LIMIT 1")
                faculty_count = result.single()["faculty_count"] if result.single() else 0
                
                result = session.run("MATCH (k:KEYWORD) RETURN count(k) as keyword_count LIMIT 1")
                keyword_count = result.single()["keyword_count"] if result.single() else 0
                
                # Check for relationships
                result = session.run("MATCH (f:FACULTY)-[r:INTERESTED_IN]->(k:KEYWORD) RETURN count(r) as rel_count LIMIT 1")
                rel_count = result.single()["rel_count"] if result.single() else 0
                
                return {
                    "status": "Connected",
                    "node_types": node_info,
                    "faculty_count": faculty_count,
                    "keyword_count": keyword_count,
                    "interested_in_relationships": rel_count
                }
                
        except Exception as e:
            return f"Database test failed: {e}"

# Create global instance
neo4j_utils = Neo4jUtils()

# Helper functions for the main app
def get_available_keywords_for_clustering():
    if not neo4j_utils.driver:
        success = neo4j_utils.connect()
        if not success:
            return []
    return neo4j_utils.get_available_keywords_for_clustering()

def get_university_keyword_clusters(keyword, min_faculty=1, limit=None):
    if not neo4j_utils.driver:
        neo4j_utils.connect()
    return neo4j_utils.get_university_keyword_clusters(keyword, min_faculty, limit)

def get_university_keyword_network(keyword, min_faculty=1):
    if not neo4j_utils.driver:
        neo4j_utils.connect()
    return neo4j_utils.get_university_keyword_network(keyword, min_faculty)

def get_keyword_university_stats(keyword):
    if not neo4j_utils.driver:
        neo4j_utils.connect()
    return neo4j_utils.get_keyword_university_stats(keyword)

def get_top_faculty_by_keyword_and_university(keyword, institute):
    if not neo4j_utils.driver:
        neo4j_utils.connect()
    return neo4j_utils.get_top_faculty_by_keyword_and_university(keyword, institute)

def test_neo4j_connection():
    """Test function you can call to debug the connection"""
    return neo4j_utils.test_database_connection()