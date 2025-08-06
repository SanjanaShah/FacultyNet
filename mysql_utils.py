# mysql
import mysql.connector
from mysql.connector import errorcode

# connects to the sql database
def db_connect():
    try:
        cnx = mysql.connector.connect(user='root', 
                                password='MyNewSecurePass123!', 
                                database='academicworld')
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("Something is wrong with your user name or password")
        elif err.errno == errorcode.ER_BAD_DB_ERROR:
            print("Database does not exist")
        else:
            print(err)
    else:
        print("Database Connection Successful!")
        return cnx

# Get all publication years for dropdown (Widget 1)
def get_publication_years():
    try:
        db = db_connect()
        data_cursor = db.cursor()
        sql_query = "SELECT DISTINCT year FROM publication WHERE year IS NOT NULL ORDER BY year DESC;"
        data_cursor.execute(sql_query)
        data = data_cursor.fetchall()
        years = [row[0] for row in data]
        db.close()
        return years
    except Exception as e:
        print(f"Error getting publication years: {e}")
        return []

# Get top 10 topics by publications with optional year filter (Widget 1)
def get_top_topics_by_publications_with_year(year=None):
    try:
        db = db_connect()
        data_cursor = db.cursor()
        
        if year is None:
            # All years
            sql_query = """
            SELECT k.name as topic, COUNT(DISTINCT p.id) as publication_count
            FROM keyword k
            JOIN publication_keyword pk ON k.id = pk.keyword_id
            JOIN publication p ON pk.publication_id = p.id
            GROUP BY k.id, k.name
            ORDER BY publication_count DESC
            LIMIT 10;
            """
            data_cursor.execute(sql_query)
        else:
            # Specific year
            sql_query = """
            SELECT k.name as topic, COUNT(DISTINCT p.id) as publication_count
            FROM keyword k
            JOIN publication_keyword pk ON k.id = pk.keyword_id
            JOIN publication p ON pk.publication_id = p.id
            WHERE p.year = %s
            GROUP BY k.id, k.name
            ORDER BY publication_count DESC
            LIMIT 10;
            """
            data_cursor.execute(sql_query, (year,))
        
        data = data_cursor.fetchall()
        process_data = [{'topic': row[0], 'publication_count': row[1]} for row in data]
        db.close()
        return process_data
        
    except Exception as e:
        print(f"Error getting top topics by publications with year: {e}")
        return []
# mysql
import mysql.connector
from mysql.connector import errorcode

# connects to the sql database
def db_connect():
    try:
        cnx = mysql.connector.connect(user='root', 
                                password='MyNewSecurePass123!', 
                                database='academicworld')
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("Something is wrong with your user name or password")
        elif err.errno == errorcode.ER_BAD_DB_ERROR:
            print("Database does not exist")
        else:
            print(err)
    else:
        print("Database Connection Successful!")
        return cnx

# Get all publication years for dropdown (Widget 1)
def get_publication_years():
    try:
        db = db_connect()
        data_cursor = db.cursor()
        sql_query = "SELECT DISTINCT year FROM publication WHERE year IS NOT NULL ORDER BY year DESC;"
        data_cursor.execute(sql_query)
        data = data_cursor.fetchall()
        years = [row[0] for row in data]
        db.close()
        return years
    except Exception as e:
        print(f"Error getting publication years: {e}")
        return []

# Get top 10 topics by publications with optional year filter (Widget 1)
def get_top_topics_by_publications_with_year(year=None):
    try:
        db = db_connect()
        data_cursor = db.cursor()
        
        if year is None:
            # All years
            sql_query = """
            SELECT k.name as topic, COUNT(DISTINCT p.id) as publication_count
            FROM keyword k
            JOIN publication_keyword pk ON k.id = pk.keyword_id
            JOIN publication p ON pk.publication_id = p.id
            GROUP BY k.id, k.name
            ORDER BY publication_count DESC
            LIMIT 10;
            """
            data_cursor.execute(sql_query)
        else:
            # Specific year
            sql_query = """
            SELECT k.name as topic, COUNT(DISTINCT p.id) as publication_count
            FROM keyword k
            JOIN publication_keyword pk ON k.id = pk.keyword_id
            JOIN publication p ON pk.publication_id = p.id
            WHERE p.year = %s
            GROUP BY k.id, k.name
            ORDER BY publication_count DESC
            LIMIT 10;
            """
            data_cursor.execute(sql_query, (year,))
        
        data = data_cursor.fetchall()
        process_data = [{'topic': row[0], 'publication_count': row[1]} for row in data]
        db.close()
        return process_data
        
    except Exception as e:
        print(f"Error getting top topics by publications with year: {e}")
        return []

# Get university faculty counts (Widget 2)
def get_university_faculty_counts():
    try:
        db = db_connect()
        data_cursor = db.cursor()
        sql_query = """
        SELECT u.name as university, COUNT(f.id) as faculty_count
        FROM university u
        LEFT JOIN faculty f ON u.id = f.university_id
        GROUP BY u.id, u.name
        ORDER BY faculty_count DESC
        LIMIT 15;
        """
        data_cursor.execute(sql_query)
        data = data_cursor.fetchall()
        # Reverse the order so highest faculty count appears at top of horizontal bar chart
        process_data = [{'university': row[0], 'faculty_count': row[1]} for row in reversed(data)]
        db.close()
        return process_data
    except Exception as e:
        print(f"Error getting university faculty counts: {e}")
        return []

# Get faculty list for dropdown (Widget 3)
def get_faculty_list():
    try:
        db = db_connect()
        data_cursor = db.cursor()
        sql_query = """
        SELECT id, name 
        FROM faculty 
        WHERE name IS NOT NULL 
        AND name != '' 
        AND name != 'Name'
        AND CHAR_LENGTH(name) > 2
        ORDER BY name;
        """
        data_cursor.execute(sql_query)
        data = data_cursor.fetchall()
        process_data = [{'id': row[0], 'name': row[1]} for row in data if row[1] and row[1].strip()]
        db.close()
        print(f"Loaded {len(process_data)} faculty members")
        return process_data
    except Exception as e:
        print(f"Error getting faculty list: {e}")
        return []

# Update faculty research interest field only (Widget 3)
def update_faculty_research_interest(faculty_id, new_interest):
    try:
        db = db_connect()
        data_cursor = db.cursor()
        
        # Update only the research_interest field in the faculty table
        update_query = "UPDATE faculty SET research_interest = %s WHERE id = %s;"
        data_cursor.execute(update_query, (new_interest, faculty_id))
        
        # Check if any row was actually updated
        if data_cursor.rowcount == 0:
            print(f"No faculty member found with ID {faculty_id}")
            db.close()
            return False
        
        db.commit()
        db.close()
        print(f"Successfully updated research interest for faculty ID {faculty_id} to: {new_interest}")
        return True
        
    except Exception as e:
        print(f"Error updating faculty research interest: {e}")
        if 'db' in locals():
            db.close()
        return False