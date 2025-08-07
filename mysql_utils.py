# mysql
import mysql.connector
from mysql.connector import errorcode

# Connect to the sql database
def db_connect():
    try:
        cnx = mysql.connector.connect(user='root', 
                                      password='MyNewSecurePass123!', 
                                      database='academicworld')
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("Access Denied (Username/Password Error)")
        elif err.errno == errorcode.ER_BAD_DB_ERROR:
            print("Bad Database (Does Not Exist)")
        else:
            print(err)
    else:
        print("Database Connection Successful!")
        return cnx

# Constraint, year should be >= 1900
def add_year_check_constraint():
    db = db_connect()
    cursor = db.cursor()
    try:
        # Delete dependent rows
        cursor.execute("""
            DELETE fp FROM faculty_publication fp
            JOIN publication p ON fp.publication_Id = p.ID
            WHERE p.year IS NULL OR p.year < 1900;
        """)
        db.commit()

        cursor.execute("""
            DELETE pk FROM publication_keyword pk
            JOIN publication p ON pk.publication_id = p.ID
            WHERE p.year IS NULL OR p.year < 1900;
        """)
        db.commit()

        cursor.execute("DELETE FROM publication WHERE year IS NULL OR year < 1900;")
        db.commit()

        # Check if constraint exists before adding it
        cursor.execute("""
            SELECT CONSTRAINT_NAME
                FROM information_schema.TABLE_CONSTRAINTS
                WHERE TABLE_SCHEMA = 'academicworld'
                    AND TABLE_NAME = 'publication'
                    AND CONSTRAINT_TYPE = 'CHECK'
                    AND CONSTRAINT_NAME = 'year_constraint';
        """)
        exists = cursor.fetchone()
        if not exists:
            cursor.execute("""
                ALTER TABLE publication
                ADD CONSTRAINT year_constraint CHECK (year >= 1900);
            """)
            db.commit()

    except mysql.connector.Error as err:
        print("Error:", err)
        db.rollback()
    finally:
        cursor.close()
        db.close()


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
        return process_data
    except Exception as e:
        print(f"Error getting faculty list: {e}")
        return []

# Update faculty research interest field (Widget 3)
def update_faculty_research_interest(faculty_id, new_interest):
    try:
        db = db_connect()
        data_cursor = db.cursor()
        
        # Update the research_interest field in the faculty table
        update_query = "UPDATE faculty SET research_interest = %s WHERE id = %s;"
        data_cursor.execute(update_query, (new_interest, faculty_id))
        
        db.commit()
        db.close()
        print(f"Successfully updated research interest for faculty ID {faculty_id} to: {new_interest}")
        return True
        
    except Exception as e:
        print(f"Error updating faculty research interest: {e}")
        if 'db' in locals():
            db.close()
        return False