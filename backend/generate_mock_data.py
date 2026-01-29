import os
from dotenv import load_dotenv
import mysql.connector
from faker import Faker
import random
from datetime import datetime, timedelta

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
# Use .env credentials for connection
DB_CONFIG = {
    'user': os.getenv('MYSQL_USER'),
    'password': os.getenv('MYSQL_PASSWORD'),
    'host': os.getenv('MYSQL_HOST'),
    'database': os.getenv('MYSQL_DATABASE'),
    'port': os.getenv('MYSQL_PORT', 3306)
}

fake = Faker()
NUM_RECORDS = 150

def generate_employee_data():
    """Generates a single dictionary of mock employee data."""
    
    # Define common categories
    departments = ['Engineering', 'Finance', 'Marketing', 'Sales', 'HR', 'Operations']
    roles = {
        'Engineering': ['Software Engineer', 'DevOps Engineer', 'Lead Architect'],
        'Finance': ['Financial Analyst', 'Accountant', 'Controller'],
        'Marketing': ['Marketing Specialist', 'Content Manager', 'Brand Strategist'],
        'Sales': ['Account Executive', 'Sales Manager', 'SDR'],
        'HR': ['HR Manager', 'Recruiter', 'Benefits Specialist'],
        'Operations': ['Project Manager', 'Logistics Coordinator']
    }
    
    # Manager names (must be consistent for Query 4)
    managers = ['John Doe', 'Brenda Lee', 'David Chen', 'Sarah Miller']
    
    department = random.choice(departments)
    role = random.choice(roles.get(department, roles['Operations']))
    
    # Determine salary based on role complexity
    base_salary_usd = random.randint(70000, 150000)
    if 'Manager' in role or 'Lead' in role or 'Architect' in role:
        base_salary_usd = random.randint(110000, 180000)
    
    # Generate random hire date (including some recent hires for Query 1)
    # 20% chance of being hired in the last 6 months
    if random.random() < 0.2: 
        hire_date = fake.date_between(start_date=f'-{random.randint(1, 6)}M', end_date='today')
    else:
        hire_date = fake.date_between(start_date='-5y', end_date='-7M')

    # Determine employment status and leave type (for Query 3)
    employment_status = 'Active'
    leave_type = None
    if random.random() < 0.1: # 10% chance of being on leave or terminated
        status_choice = random.choice(['On Leave', 'Terminated'])
        employment_status = status_choice
        if employment_status == 'On Leave':
            leave_type = random.choice(['Parental', 'Sick', 'Sabbatical'])
    
    # Ensure some high earners/key managers for testing
    manager_name = random.choice(managers)
    if department == 'Engineering' and base_salary_usd > 140000:
        manager_name = 'Brenda Lee'
    elif department == 'HR' and random.random() < 0.2:
        manager_name = 'John Doe'


    return (
        fake.first_name(),
        fake.last_name(),
        department,
        role,
        manager_name,
        employment_status,
        hire_date.strftime('%Y-%m-%d'),
        leave_type,
        base_salary_usd * 0.8, # Mock local salary slightly lower
        base_salary_usd,
    )

def populate_database():
    """Connects to MySQL using explicit TCP/IP parameters and inserts all generated records."""
    print("Attempting to connect to MySQL...")
    conn = None
    try:
        # --- FIX: Explicitly use TCP/IP connection parameters to avoid named pipe error ---
        conn = mysql.connector.connect(
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            host=DB_CONFIG['host'],
            database=DB_CONFIG['database'],
            # Ensure the port is treated as an integer for the connector
            port=int(DB_CONFIG['port']), 
            connection_timeout=5,
        )
        # --- End FIX ---
        
        cursor = conn.cursor()
        
        # SQL INSERT statement matching the employees table structure
        insert_query = """
        INSERT INTO employees (
            first_name, last_name, department, role, manager_name, 
            employment_status, hire_date, leave_type, salary_local, salary_usd
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        print("Generating and inserting mock data...")
        
        # Use executemany for efficient insertion
        employee_records = [generate_employee_data() for _ in range(NUM_RECORDS)]
        
        # First, empty the table to prevent duplicate primary key errors
        cursor.execute("DELETE FROM employees")
        
        cursor.executemany(insert_query, employee_records)
        conn.commit()
        
        print(f"Successfully inserted {cursor.rowcount} employee records into '{DB_CONFIG['database']}'.")

    except mysql.connector.Error as err:
        print(f"Database connection or execution error: {err}")
        print("Please ensure your MySQL server service is actively running and your .env file credentials are correct.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()
            print("MySQL connection closed.")

if __name__ == "__main__":
    populate_database()