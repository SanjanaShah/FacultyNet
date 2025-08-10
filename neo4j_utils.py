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
                return True
        except Exception as e:
            print(f"Neo4j connection failed: {e}")
            traceback.print_exc()
            return False
    
    def disconnect(self):
        if self.driver:
            self.driver.close()

    def get_available_keywords_for_clustering(self, min_institutes=2, limit=2000):
        """Get keywords that have faculty associations across multiple institutes"""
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
                keywords = [record["keyword"] for record in result if record.get("keyword")]
                print(f"Found {len(keywords)} keywords with at least {min_institutes} institutes")
                return keywords
        except Exception as e:
            print(f"Error getting available keywords: {e}")
            traceback.print_exc()
            return []

    def get_university_keyword_clusters(self, keyword, min_faculty=1, limit=None):
        """Get institutes clustered by their strength in a specific keyword"""
        if not self.driver and not self.connect():
            print("Failed to connect to Neo4j database")
            return []
            
        try:
            with self.driver.session(database=self.database) as session:
                # First, check if the keyword exists
                check_keyword_query = """
                MATCH (k:KEYWORD {name: $keyword})
                RETURN COUNT(k) as count
                """
                result = session.run(check_keyword_query, keyword=keyword)
                record = result.single()
                if not record or record["count"] == 0:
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
                       COALESCE(ROUND(total_score * 100) / 100, 0.0) as total_score,
                       COALESCE(ROUND(avg_score * 100) / 100, 0.0) as avg_score,
                       COALESCE(ROUND(max_score * 100) / 100, 0.0) as max_score,
                       i.photoUrl as photo_url
                ORDER BY total_score DESC, faculty_count DESC
                """
                
                # Add LIMIT clause if specified
                if limit is not None and limit > 0:
                    query += f"\nLIMIT {int(limit)}"
                
                # Execute the query
                result = session.run(query, keyword=keyword, min_faculty=min_faculty)
                records = [dict(record) for record in result]
                
                return records
                
        except Exception as e:
            print(f"Error in get_university_keyword_clusters: {str(e)}")
            return []

    def get_university_keyword_network(self, keyword, min_faculty=1):
        """Get university network data based on shared research interests"""
        if not self.driver and not self.connect():
            print("Failed to connect to Neo4j database")
            return {'nodes': [], 'edges': []}
            
        try:
            with self.driver.session(database=self.database) as session:
                check_keyword_query = "MATCH (k:KEYWORD {name: $keyword}) RETURN COUNT(k) as count"
                result = session.run(check_keyword_query, keyword=keyword)
                record = result.single()
                if not record or record["count"] == 0:
                    print(f"Keyword '{keyword}' not found in database")
                    return {'nodes': [], 'edges': []}
                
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
                
                # Create nodes
                nodes = [{
                    'id': inst['institute'],
                    'label': inst['institute'],
                    'size': int(inst['faculty_count']),
                    'faculty_count': int(inst['faculty_count']),
                    'photo_url': inst.get('photo_url', ''),
                    'type': 'institute',
                    'avg_score': 0
                } for inst in institutes]
                
                # Find edges (universities that share faculty with common research interests)
                edges_query = """
                MATCH (f1:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
                MATCH (f1)-[:AFFILIATION_WITH]->(i1:INSTITUTE)
                MATCH (f2:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD {name: $keyword})
                MATCH (f2)-[:AFFILIATION_WITH]->(i2:INSTITUTE)
                WHERE i1 <> i2
                WITH i1.name as source, i2.name as target, COUNT(*) as weight
                WHERE weight > 0
                RETURN source, target, weight
                ORDER BY weight DESC
                LIMIT 50
                """
                
                result = session.run(edges_query, keyword=keyword)
                edges = [{
                    'source': record['source'],
                    'target': record['target'],
                    'weight': int(record['weight'])
                } for record in result]
                
                return {'nodes': nodes, 'edges': edges}
                
        except Exception as e:
            print(f"Error in get_university_keyword_network: {str(e)}")
            return {'nodes': [], 'edges': []}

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

def test_similarity():
    """Quick test function for similarity"""
    if not neo4j_utils.driver:
        neo4j_utils.connect()
    return neo4j_utils.test_similarity_query()

# Test the fixed similarity
if __name__ == "__main__":
    print("=== TESTING FIXED NEO4J SIMILARITY ===")
    test_similarity()