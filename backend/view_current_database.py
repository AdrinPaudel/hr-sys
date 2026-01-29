# File: backend/view_current_database.py

import os
from dotenv import load_dotenv
import mysql.connector

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
DB_CONFIG = {
    'user': os.getenv('MYSQL_USER'),
    'password': os.getenv('MYSQL_PASSWORD'),
    'host': os.getenv('MYSQL_HOST'),
    'database': os.getenv('MYSQL_DATABASE'),
    'port': int(os.getenv('MYSQL_PORT', 3306))
}

def view_data():
    """Connects to MySQL and prints the first 100 rows of the employees table."""
    conn = None
    try:
        print("Attempting to connect to MySQL to view data...")
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True) # Use dictionary=True to get column names
        
        # Select all data, but limit the output to the first 10 rows for brevity
        select_query = "SELECT * FROM employees LIMIT 100;" 
        cursor.execute(select_query)
        
        results = cursor.fetchall()
        
        if results:
            print("\n✅ Successfully retrieved data from the 'employees' table.")
            print(f"Total rows in table (based on insertion script): 150")
            print("-" * 50)
            print("First 100 records:")
            
            # Print column headers
            header = [key for key in results[0].keys()]
            print(" | ".join(header))
            print("-" * 50)
            
            # Print the data
            for row in results:
                # Simple printing of values, not perfectly aligned but shows the data
                print(" | ".join(str(v) for v in row.values()))
            print("-" * 50)
            
        else:
            print("❌ Query executed successfully, but no records were found in the 'employees' table.")

    except mysql.connector.Error as err:
        print(f"\n❌ Database Connection or Query Error: {err}")
        print("Please ensure your MySQL server is running and the credentials in your .env file are correct.")
    except Exception as e:
        print(f"\n❌ An unexpected error occurred: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()
            print("MySQL connection closed.")

if __name__ == "__main__":
    view_data()