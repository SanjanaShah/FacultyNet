# mysql_utils.py
import mysql.connector
from mysql.connector import errorcode

# Connect to the sql database
def db_connect():
    cnx = mysql.connector.connect(user='root', 
                                  password='test_root', 
                                  database='academicworld')
    return cnx

# Constraint, year should be >= 1900 -> Database technique 1
def add_year_check_constraint():
    db = db_connect()
    cursor = db.cursor()
    try:
        # Delete rows from publication, faculty publication, and publication keyword where year is < 1900
        cursor.execute("DELETE FROM publication WHERE year IS NULL OR year < 1900;")
        db.commit()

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

        # Check if constraint exists before adding it
        cursor.execute("""
            SELECT CONSTRAINT_NAME
                FROM information_schema.TABLE_CONSTRAINTS
                WHERE TABLE_SCHEMA = 'academicworld'
                    AND TABLE_NAME = 'publication'
                    AND CONSTRAINT_TYPE = 'CHECK'
                    AND CONSTRAINT_NAME = 'year_constraint';
        """)
        if not cursor.fetchone():
            cursor.execute("""
                ALTER TABLE publication
                ADD CONSTRAINT year_constraint CHECK (year >= 1900);
            """)
            db.commit()

    except mysql.connector.Error as err:
        print("Error:", err)
        # Transactions -> Database technique 2
        # db.commit and db.rollback
        db.rollback()
    finally:
        cursor.close()
        db.close()


# Get all publication years for dropdown (Widget 1 Helper)
def get_publication_years():
    years = []
    db = db_connect()
    cursor = db.cursor()
    sql_query = "SELECT DISTINCT year FROM publication WHERE year IS NOT NULL ORDER BY year DESC;"
    cursor.execute(sql_query)
    for row in cursor.fetchall():
        years += [row[0]]
    db.close()
    return years

# Get top 10 topics by publications with optional year filter (Widget 1)
def get_top_topics_by_publications_with_year(year = None):
    db = db_connect()
    cursor = db.cursor()
    
    if year is None:
        # All years
        cursor.execute("""
            SELECT k.name as topic, COUNT(DISTINCT p.id) as publication_count
                FROM keyword k
                JOIN publication_keyword pk ON k.id = pk.keyword_id
                JOIN publication p ON pk.publication_id = p.id
                GROUP BY k.id, k.name
                ORDER BY publication_count DESC
                LIMIT 10;
        """)
    else:
        # Specific year
        cursor.execute("""
            SELECT k.name as topic, COUNT(DISTINCT p.id) as publication_count
                FROM keyword k
                JOIN publication_keyword pk ON k.id = pk.keyword_id
                JOIN publication p ON pk.publication_id = p.id
                WHERE p.year = %s
                GROUP BY k.id, k.name
                ORDER BY publication_count DESC
                LIMIT 10;
        """, (year,))
    
    process_data = []
    for row in cursor.fetchall():
        process_data += [{'topic': row[0], 'publication_count': row[1]}]
    db.close()
    return process_data

# Get university faculty counts (Widget 2)
def get_university_faculty_counts():
    db = db_connect()
    cursor = db.cursor()
    cursor.execute("""
        SELECT u.name as university, COUNT(f.id) as faculty_count
            FROM university u
            LEFT JOIN faculty f ON u.id = f.university_id
            GROUP BY u.id, u.name
            ORDER BY faculty_count DESC
    """)
    process_data = []
    for row in cursor.fetchall():
        process_data += [{'university': row[0], 'faculty_count': row[1]}]
    db.close()
    return process_data

# Get faculty list for dropdown (Widget 3 Helper)
def get_faculty_list():
    db = db_connect()
    cursor = db.cursor()
    cursor.execute("""
        SELECT id, name 
            FROM faculty 
            WHERE name IS NOT NULL 
                AND name != '' 
                AND name != 'Name'
                AND CHAR_LENGTH(name) > 2
            ORDER BY name;
    """)
    process_data = []
    for row in cursor.fetchall():
        if row[1]:
            row[1].strip()
            process_data += [{'id': row[0], 'name': row[1]}]
    db.close()
    return process_data

# Get faculty's research interest (Widget 3 Helper)
def get_faculty_research_interest(faculty_id):
    db = db_connect()
    data_cursor = db.cursor(dictionary=True)
    # Prepared statements, prevents SQL insertion -> Database technique 3
    data_cursor.execute("SELECT research_interest FROM faculty WHERE id = %s;", (faculty_id,))
    result = data_cursor.fetchone()
    db.close()
    
    if result and 'research_interest' in result and result['research_interest']:
        interest = result['research_interest'].strip()
        return interest
    return "No Research Interest set"

# Update faculty research interest field (Widget 3)
def update_faculty_research_interest(faculty_id, new_interest):
    db = db_connect()
    cursor = db.cursor()
    
    clean_interest = new_interest.strip()
    if clean_interest.startswith('Research Area:'):
        clean_interest = clean_interest[14:].strip()
    
    # Database Technique 3 - Prepared Statements
    update_query = "UPDATE faculty SET research_interest = %s WHERE id = %s;"
    cursor.execute(update_query, (clean_interest, faculty_id))
    
    db.commit()
    db.close()
    print(f"Successfully updated research interest for faculty ID {faculty_id} to: {new_interest}")
    return True

# Get university list for dropdown (Widget 4 Helper)
def get_university_list():
    db = db_connect()
    cursor = db.cursor()
    cursor.execute("""
        SELECT id, name 
        FROM university 
        WHERE name IS NOT NULL 
            AND name != '' 
            AND name != 'Name'
            AND CHAR_LENGTH(name) > 2
        ORDER BY name;
    """)
    process_data = []
    for row in cursor.fetchall():
        if row[1]:
            row[1].strip()
        process_data += [{'id': row[0], 'name': row[1]}]
    db.close()
    return process_data

# Join university with faculty to get faculty's university (Widget 4 Helper)
def get_faculty_university(faculty_id):
    db = db_connect()
    cursor = db.cursor(dictionary = True)
    cursor.execute("""
        SELECT u.id, u.name 
        FROM university u
        JOIN faculty f ON u.id = f.university_id 
        WHERE f.id = %s;
    """, (faculty_id,))
    result = cursor.fetchone()
    db.close()
    
    if result:
        return result['name']
    return "No university set"

# Update faculty university (Widget 4)
def update_faculty_university(faculty_id, university_id):
    db = db_connect()
    data_cursor = db.cursor()
    data_cursor.execute("UPDATE faculty SET university_id = %s WHERE id = %s;", (university_id, faculty_id))
    db.commit()
    db.close()
    print(f"Successfully updated university for faculty ID {faculty_id} to: {university_id}")
    return True