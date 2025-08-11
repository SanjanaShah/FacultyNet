# Collaboration Tool for Faculty Across Universities

## Purpose
This project is a web application that allows users to explore and analyze faculty collaboration patterns across universities. It provides a user-friendly interface for visualizing and understanding the relationships between faculty members and their research interests.

The target users are faculty members of universities who are interested in understanding the collaboration patterns of their faculty members and their research interests. This will hopefully lead to better collaboration and research opportunities.

The objective of this project is to allow faculty members to edit their own research interests and understand which faculties and universities best align with their research interests.

## Demo
[LINK]

## Installation
To run this project, you will need to have Python installed on your system. You will also need to have a MySQL database and a MongoDB database set up. The project uses Dash, Plotly, and Dash Bootstrap Components for the frontend, and NetworkX for the backend.

To install the required dependencies, run the following commands:

```bash
pip install uv
uv pip install flask dash dash-bootstrap-components plotly networkx mysql-connector-python pymongo neo4j pandas traceback
```

To run the application, run the following command:
```bash
python app.py
```

## Usage
The application will be available at http://localhost:8050. Once you navigate to the page, the dashboard is somewhat self-explanatory. Below is an image of the dashboard:

![Dashboard](readme_images/dashboard.jpg)

## Design
The design of the application is a dashboard with 7 widgets. The widgets and the databases they use are:

1. Top 10 Topics by Publications with Year Filter (MySQL)
2. University Faculty Distribution (MySQL)
3. Update Faculty Research Interest (MySQL)
4. Update Faculty University (MySQL)
5. Top Faculty by Keyword (MongoDB)
6. Keyword Popularity Across Univerisities (MongoDB)
7. University Collaboration Network (Neo4j)

The application uses utility functions to interact with the databases. These functions are in the mysql_utils.py, mongodb_utils.py, and neo4j_utils.py files for access to MySQL, MongoDB, and Neo4j databases respectively. The functions are called in the callbacks in the app.py file, which contains all logic around display, organization, and calling of the utility functions.

## Implementation
The application is built using Dash, Plotly, and Dash Bootstrap Components for the frontend, and NetworkX for the backend. 

Our process for implementing the application began with designing a rough idea of each widget in the dashboard on paper, followed by an understanding of what database calls need to be made for each widget. We then implemented the database calls in the utility functions (testing along the way), and then implemented the callbacks in the app.py file, along with the elements to display the data in the frontend. We then tested the application and made necessary adjustments.

## Database Techniques
1. Constraint (MySQL).
We've implemented a CHECK constraint to ensure publication years are >= 1900.
Location: `mysql_utils.py` in the `add_year_check_constraint()` function
```python
cursor.execute("""
    ALTER TABLE publication
    ADD CONSTRAINT year_constraint CHECK (year >= 1900);
""")
```
2. Transaction (MySQL).
We're using transactions with explicit commit/rollback for data integrity.
Location: `mysql_utils.py` in the `add_year_check_constraint()` function
```python
try:
    db.commit()
except mysql.connector.Error as err:
    print("Error:", err)
    db.rollback()
```

3. Prepared Statements (MySQL).
We're using parameterized queries to prevent SQL injection.
Example from `mysql_utils.py`:
```python
cursor.execute("""
    SELECT research_interest FROM faculty WHERE id = %s;
""", (faculty_id,))
```

## Contributions

### Aadithya:
1. Tasks Done
    - Implemented the database calls in the utility functions for MySQL and parts of MongoDB, along with testing.
    - Implemented the callbacks in the app.py file, along with the elements to display the data in the frontend for Widgets 1, 2, 3, and 4.
    - Wrote README and filmed demo.
2. Time Spent
    - 15 hours

### Sanjana:
1. Tasks Done
    - Crafted paper designs of each widget, and ensured requirements were met.
    - Implemented the database calls in the utility functions for parts of MongoDB and Neo4j, along with testing.
    - Implemented the callbacks in the app.py file, along with the elements to display the data in the frontend for Widgets 5, 6, and 7.
2. Time Spent
    - 15 hours
