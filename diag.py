#!/usr/bin/env python3
"""
Diagnosis script to understand the Neo4j database structure and fix similarity issues
"""

from neo4j import GraphDatabase
import traceback

class Neo4jDiagnosis:
    def __init__(self, uri='bolt://localhost:7687', user='neo4j', password='ilovecs411', database="academicworld"):
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self.driver = None
    
    def connect(self):
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def diagnose_database(self):
        """Comprehensive diagnosis of the database structure"""
        if not self.connect():
            return
        
        print("=== NEO4J DATABASE DIAGNOSIS ===\n")
        
        try:
            with self.driver.session(database=self.database) as session:
                
                # 1. Check what node types exist
                print("1. NODE TYPES IN DATABASE:")
                result = session.run("MATCH (n) RETURN DISTINCT labels(n) as labels, count(n) as count ORDER BY count DESC")
                node_types = list(result)
                
                if not node_types:
                    print("❌ NO NODES FOUND - Database is empty!")
                    return
                
                for record in node_types:
                    labels = record['labels']
                    count = record['count']
                    print(f"   • {labels}: {count} nodes")
                
                # 2. Check relationship types
                print("\n2. RELATIONSHIP TYPES:")
                result = session.run("MATCH ()-[r]->() RETURN DISTINCT type(r) as rel_type, count(r) as count ORDER BY count DESC")
                rel_types = list(result)
                
                if not rel_types:
                    print("❌ NO RELATIONSHIPS FOUND!")
                    return
                
                for record in rel_types:
                    rel_type = record['rel_type']
                    count = record['count']
                    print(f"   • {rel_type}: {count} relationships")
                
                # 3. Check specific nodes we need
                print("\n3. CHECKING REQUIRED NODE TYPES:")
                
                # Check FACULTY nodes
                result = session.run("MATCH (f:FACULTY) RETURN count(f) as count, collect(f.name)[0..5] as sample_names")
                faculty_record = result.single()
                if faculty_record and faculty_record['count'] > 0:
                    print(f"   ✅ FACULTY: {faculty_record['count']} nodes")
                    print(f"      Sample names: {faculty_record['sample_names']}")
                else:
                    print("   ❌ No FACULTY nodes found!")
                
                # Check KEYWORD nodes
                result = session.run("MATCH (k:KEYWORD) RETURN count(k) as count, collect(k.name)[0..5] as sample_names")
                keyword_record = result.single()
                if keyword_record and keyword_record['count'] > 0:
                    print(f"   ✅ KEYWORD: {keyword_record['count']} nodes")
                    print(f"      Sample names: {keyword_record['sample_names']}")
                else:
                    print("   ❌ No KEYWORD nodes found!")
                
                # Check INSTITUTE nodes
                result = session.run("MATCH (i:INSTITUTE) RETURN count(i) as count, collect(i.name)[0..5] as sample_names")
                institute_record = result.single()
                if institute_record and institute_record['count'] > 0:
                    print(f"   ✅ INSTITUTE: {institute_record['count']} nodes")
                    print(f"      Sample names: {institute_record['sample_names']}")
                else:
                    print("   ❌ No INSTITUTE nodes found!")
                
                # 4. Check specific relationships we need
                print("\n4. CHECKING REQUIRED RELATIONSHIPS:")
                
                # Check INTERESTED_IN relationships
                result = session.run("MATCH (f:FACULTY)-[r:INTERESTED_IN]->(k:KEYWORD) RETURN count(r) as count LIMIT 1")
                interested_record = result.single()
                if interested_record and interested_record['count'] > 0:
                    print(f"   ✅ INTERESTED_IN: {interested_record['count']} relationships")
                else:
                    print("   ❌ No INTERESTED_IN relationships found!")
                
                # Check AFFILIATION_WITH relationships
                result = session.run("MATCH (f:FACULTY)-[r:AFFILIATION_WITH]->(i:INSTITUTE) RETURN count(r) as count LIMIT 1")
                affiliation_record = result.single()
                if affiliation_record and affiliation_record['count'] > 0:
                    print(f"   ✅ AFFILIATION_WITH: {affiliation_record['count']} relationships")
                else:
                    print("   ❌ No AFFILIATION_WITH relationships found!")
                
                # 5. Check if the similarity query structure is possible
                print("\n5. TESTING SIMILARITY QUERY COMPONENTS:")
                
                # Test each part of the similarity query
                print("   Testing faculty with research interests...")
                result = session.run("MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD) RETURN count(*) as count")
                count1 = result.single()['count'] if result.single() else 0
                print(f"   Faculty-Keyword connections: {count1}")
                
                print("   Testing faculty with affiliations...")
                result = session.run("MATCH (f:FACULTY)-[:AFFILIATION_WITH]->(i:INSTITUTE) RETURN count(*) as count")
                count2 = result.single()['count'] if result.single() else 0
                print(f"   Faculty-Institute connections: {count2}")
                
                print("   Testing faculty with both interests and affiliations...")
                result = session.run("""
                    MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD)
                    MATCH (f)-[:AFFILIATION_WITH]->(i:INSTITUTE)
                    RETURN count(DISTINCT f) as faculty_count, 
                           count(DISTINCT k) as keyword_count,
                           count(DISTINCT i) as institute_count
                """)
                both_record = result.single()
                if both_record:
                    print(f"   Faculty with both: {both_record['faculty_count']}")
                    print(f"   Keywords involved: {both_record['keyword_count']}")
                    print(f"   Institutes involved: {both_record['institute_count']}")
                
                # 6. Check for potential similarities with simpler query
                print("\n6. CHECKING FOR POTENTIAL SIMILARITIES:")
                
                # Check if multiple faculty share keywords
                result = session.run("""
                    MATCH (k:KEYWORD)<-[:INTERESTED_IN]-(f:FACULTY)
                    WITH k, count(f) as faculty_count
                    WHERE faculty_count > 1
                    RETURN count(k) as shared_keywords, max(faculty_count) as max_faculty_per_keyword
                """)
                shared_record = result.single()
                if shared_record and shared_record['shared_keywords'] > 0:
                    print(f"   ✅ Keywords shared by multiple faculty: {shared_record['shared_keywords']}")
                    print(f"   Max faculty per keyword: {shared_record['max_faculty_per_keyword']}")
                else:
                    print("   ❌ No keywords are shared by multiple faculty")
                
                # Check if multiple institutes have faculty
                result = session.run("""
                    MATCH (i:INSTITUTE)<-[:AFFILIATION_WITH]-(f:FACULTY)
                    WITH i, count(f) as faculty_count
                    RETURN count(i) as institutes_with_faculty, max(faculty_count) as max_faculty_per_institute
                """)
                institute_faculty_record = result.single()
                if institute_faculty_record:
                    print(f"   Institutes with faculty: {institute_faculty_record['institutes_with_faculty']}")
                    print(f"   Max faculty per institute: {institute_faculty_record['max_faculty_per_institute']}")
                
                # 7. Provide specific recommendations
                print("\n7. RECOMMENDATIONS:")
                self._provide_recommendations(faculty_record, keyword_record, institute_record, 
                                            interested_record, affiliation_record, shared_record)
                
        except Exception as e:
            print(f"Error during diagnosis: {e}")
            traceback.print_exc()
        finally:
            if self.driver:
                self.driver.close()
    
    def _provide_recommendations(self, faculty_record, keyword_record, institute_record, 
                                interested_record, affiliation_record, shared_record):
        """Provide specific recommendations based on diagnosis results"""
        
        recommendations = []
        
        # Check what's missing
        if not faculty_record or faculty_record['count'] == 0:
            recommendations.append("❌ Import FACULTY nodes into your database")
        
        if not keyword_record or keyword_record['count'] == 0:
            recommendations.append("❌ Import KEYWORD nodes into your database")
        
        if not institute_record or institute_record['count'] == 0:
            recommendations.append("❌ Import INSTITUTE nodes into your database")
        
        if not interested_record or interested_record['count'] == 0:
            recommendations.append("❌ Create INTERESTED_IN relationships between FACULTY and KEYWORD nodes")
        
        if not affiliation_record or affiliation_record['count'] == 0:
            recommendations.append("❌ Create AFFILIATION_WITH relationships between FACULTY and INSTITUTE nodes")
        
        if not shared_record or shared_record['shared_keywords'] == 0:
            recommendations.append("⚠️  No keywords are shared by multiple faculty - this means no similarities are possible with current data")
        
        if recommendations:
            print("\n   ISSUES TO FIX:")
            for rec in recommendations:
                print(f"   {rec}")
        else:
            print("   ✅ All required components are present!")
            print("   🔍 The similarity issue might be that faculty from different institutes")
            print("      don't actually share research interests in your current dataset.")
    
    def test_alternative_similarity_approaches(self):
        """Test different ways to find similarities"""
        if not self.connect():
            return
        
        print("\n=== TESTING ALTERNATIVE SIMILARITY APPROACHES ===\n")
        
        try:
            with self.driver.session(database=self.database) as session:
                
                # Approach 1: Find any two faculty with same research interest
                print("1. Faculty pairs with shared research interests:")
                result = session.run("""
                    MATCH (f1:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD)<-[:INTERESTED_IN]-(f2:FACULTY)
                    WHERE f1 <> f2
                    RETURN f1.name as faculty1, f2.name as faculty2, k.name as shared_keyword
                    LIMIT 5
                """)
                
                pairs = list(result)
                if pairs:
                    for pair in pairs:
                        print(f"   • {pair['faculty1']} & {pair['faculty2']} both interested in '{pair['shared_keyword']}'")
                else:
                    print("   ❌ No faculty pairs share research interests")
                
                # Approach 2: Show faculty distribution across institutes
                print("\n2. Faculty distribution across institutes:")
                result = session.run("""
                    MATCH (f:FACULTY)-[:AFFILIATION_WITH]->(i:INSTITUTE)
                    WITH i.name as institute, count(f) as faculty_count
                    RETURN institute, faculty_count
                    ORDER BY faculty_count DESC
                    LIMIT 10
                """)
                
                distribution = list(result)
                for dist in distribution:
                    print(f"   • {dist['institute']}: {dist['faculty_count']} faculty")
                
                # Approach 3: Show keyword distribution
                print("\n3. Most popular research keywords:")
                result = session.run("""
                    MATCH (f:FACULTY)-[:INTERESTED_IN]->(k:KEYWORD)
                    WITH k.name as keyword, count(f) as faculty_count
                    WHERE faculty_count > 1
                    RETURN keyword, faculty_count
                    ORDER BY faculty_count DESC
                    LIMIT 10
                """)
                
                keywords = list(result)
                if keywords:
                    for kw in keywords:
                        print(f"   • '{kw['keyword']}': {kw['faculty_count']} faculty")
                else:
                    print("   ❌ No keywords have multiple faculty interested")
                
        except Exception as e:
            print(f"Error testing alternatives: {e}")
        finally:
            if self.driver:
                self.driver.close()

    def create_fixed_similarity_query(self):
        """Create a corrected similarity query based on actual database structure"""
        if not self.connect():
            return
        
        print("\n=== GENERATING FIXED SIMILARITY QUERY ===\n")
        
        try:
            with self.driver.session(database=self.database) as session:
                
                # Detect actual node labels
                result = session.run("MATCH (n) RETURN DISTINCT labels(n) as labels, count(n) as count ORDER BY count DESC")
                node_info = {tuple(record['labels']): record['count'] for record in result}
                
                # Find faculty-like nodes
                faculty_label = None
                for labels, count in node_info.items():
                    if any(label.upper() in ['FACULTY', 'PERSON', 'RESEARCHER', 'AUTHOR'] for label in labels):
                        faculty_label = labels[0] if labels else None
                        break
                
                # Find keyword-like nodes  
                keyword_label = None
                for labels, count in node_info.items():
                    if any(label.upper() in ['KEYWORD', 'TOPIC', 'RESEARCH_AREA', 'FIELD'] for label in labels):
                        keyword_label = labels[0] if labels else None
                        break
                
                # Find institute-like nodes
                institute_label = None
                for labels, count in node_info.items():
                    if any(label.upper() in ['INSTITUTE', 'UNIVERSITY', 'INSTITUTION', 'ORGANIZATION'] for label in labels):
                        institute_label = labels[0] if labels else None
                        break
                
                print(f"Detected labels:")
                print(f"  Faculty-like: {faculty_label}")
                print(f"  Keyword-like: {keyword_label}")
                print(f"  Institute-like: {institute_label}")
                
                if not all([faculty_label, keyword_label, institute_label]):
                    print("❌ Cannot generate fixed query - missing required node types")
                    return
                
                # Detect relationship types
                result = session.run("MATCH ()-[r]->() RETURN DISTINCT type(r) as rel_type, count(r) as count")
                rel_types = [record['rel_type'] for record in result]
                
                # Find interest relationship
                interest_rel = None
                for rel in rel_types:
                    if any(keyword in rel.upper() for keyword in ['INTEREST', 'RESEARCH', 'WORK', 'STUDY']):
                        interest_rel = rel
                        break
                
                # Find affiliation relationship
                affiliation_rel = None
                for rel in rel_types:
                    if any(keyword in rel.upper() for keyword in ['AFFILIATION', 'WORK', 'EMPLOY', 'BELONG']):
                        affiliation_rel = rel
                        break
                
                print(f"Detected relationships:")
                print(f"  Interest-like: {interest_rel}")
                print(f"  Affiliation-like: {affiliation_rel}")
                
                if not all([interest_rel, affiliation_rel]):
                    print("❌ Cannot generate fixed query - missing required relationships")
                    return
                
                # Generate the fixed query
                fixed_query = f"""
MATCH (f:{faculty_label})-[:{interest_rel}]->(k:{keyword_label})<-[:{interest_rel}]-(f2:{faculty_label})
MATCH (f)-[:{affiliation_rel}]->(i1:{institute_label})
MATCH (f2)-[:{affiliation_rel}]->(i2:{institute_label})
WHERE i1 <> i2
WITH i1.name as university1, i2.name as university2, k.name as shared_keyword, count(*) as similarity_score
RETURN university1, university2, shared_keyword, similarity_score
ORDER BY similarity_score DESC
LIMIT 20;
                """
                
                print(f"\n✅ FIXED SIMILARITY QUERY:")
                print(fixed_query)
                
                # Test the fixed query
                print("\n🧪 TESTING FIXED QUERY:")
                result = session.run(fixed_query.strip())
                similarities = list(result)
                
                if similarities:
                    print(f"✅ Found {len(similarities)} similarities!")
                    for sim in similarities[:5]:
                        print(f"   • {sim['university1']} ↔ {sim['university2']}")
                        print(f"     Shared keyword: '{sim['shared_keyword']}'")
                        print(f"     Similarity score: {sim['similarity_score']}")
                else:
                    print("❌ Still no similarities found with corrected query")
                    print("   This suggests no faculty from different institutes share research interests")
                
        except Exception as e:
            print(f"Error generating fixed query: {e}")
            traceback.print_exc()
        finally:
            if self.driver:
                self.driver.close()

def main():
    diagnosis = Neo4jDiagnosis()
    diagnosis.diagnose_database()
    diagnosis.test_alternative_similarity_approaches()
    diagnosis.create_fixed_similarity_query()

if __name__ == "__main__":
    main()