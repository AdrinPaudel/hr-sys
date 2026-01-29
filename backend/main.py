import os
import re 
import json 
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware 
from pydantic import BaseModel
import mysql.connector
from openai import OpenAI
import uvicorn
import asyncio
from decimal import Decimal
from datetime import date, datetime

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
# Initialize FastAPI app
app = FastAPI(
    title="NL HR Query API",
    description="Converts Natural Language to SQL and retrieves HR records."
)

# --- CORS Configuration (Fixes Frontend Connection Issue) ---
origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"], 
)
# ------------------------------------------------------------


# Initialize OpenAI Client
openai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY") 
)

# Database credentials (from .env)
DB_CONFIG = {
    'user': os.getenv('MYSQL_USER'),
    'password': os.getenv('MYSQL_PASSWORD'),
    'host': os.getenv('MYSQL_HOST'),
    'database': os.getenv('MYSQL_DATABASE'),
    'port': int(os.getenv('MYSQL_PORT', 3306))
}

# --- Pydantic Schemas ---
class NaturalLanguageQuery(BaseModel):
    """Schema for the incoming request body."""
    query: str

# --- Database & Schema Helper Functions ---

def get_db_connection():
    """Establishes a connection to the MySQL database."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        print(f"\n|--- VAR TRACE: get_db_connection ---")
        print(f"|   conn: {conn!r}")
        print(f"|----------------------------------")
        return conn
    except mysql.connector.Error as err:
        print(f"Database Connection Error: {err}")
        raise HTTPException(status_code=500, detail="Could not connect to the database.")

def get_all_column_names(conn) -> list:
    """Dynamically fetches all column names from the 'employees' table."""
    columns = []
    try:
        cursor = conn.cursor()
        query = "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'employees' AND TABLE_SCHEMA = %s;"
        cursor.execute(query, (DB_CONFIG['database'],)) 
        columns = [row[0] for row in cursor.fetchall()]
        cursor.close()
    except Exception as e:
        print(f"Error fetching all column names from schema: {e}. Using fallback list.")
        return ['employee_id', 'first_name', 'last_name', 'department', 'role', 'manager_name', 'employment_status', 'hire_date', 'leave_type', 'salary_local', 'salary_usd']
    return columns


def get_data_distribution_context(conn) -> str:
    """Fetches sample values for ALL 11 columns to provide context to the LLM."""
    context = []
    all_columns = get_all_column_names(conn)
    skip_cols = [] 
    columns_to_sample = [col for col in all_columns if col not in skip_cols]
    
    try:
        cursor = conn.cursor()
        for col in columns_to_sample:
            query = f"SELECT DISTINCT {col} FROM employees WHERE {col} IS NOT NULL LIMIT 5;"
            cursor.execute(query)
            distinct_values = [str(row[0]) for row in cursor.fetchall()] 
            if distinct_values:
                context.append(f"-- Sample values for {col}: {distinct_values}")
        cursor.close()
    except Exception as e:
        print(f"Error fetching data distribution context: {e}")
        pass
        
    data_context = "\n".join(context)
    print(f"\n|--- VAR TRACE: get_data_distribution_context (FULL) ---")
    print(data_context)
    print(f"|----------------------------------------------------")
    return data_context


def get_employee_table_schema(conn): 
    """
    Manually defines the database schema and adds data context for the LLM prompt.
    """
    schema_text = """
    CREATE TABLE employees (
        employee_id INT PRIMARY KEY,
        first_name VARCHAR(100) NOT NULL,
        last_name VARCHAR(100) NOT NULL,
        department VARCHAR(50) NOT NULL,
        role VARCHAR(100) NOT NULL,
        manager_name VARCHAR(100) NOT NULL,
        employment_status VARCHAR(20) NOT NULL,
        hire_date DATE NOT NULL,
        leave_type VARCHAR(50) NULL,
        salary_local DECIMAL(10, 2) NOT NULL,
        salary_usd DECIMAL(10, 2) NOT NULL 
    );
    -- Note: Date functions like DATE_SUB(CURDATE(), INTERVAL X MONTH) can be used for date calculations.
    -- Constraint: Only retrieve data from the 'employees' table.
    """
    
    data_context = get_data_distribution_context(conn)
    schema = f"{schema_text}\n{data_context}"
    
    print(f"\n|--- VAR TRACE: get_employee_table_schema (FULL) ---")
    print("--- START SCHEMA ---")
    print(schema)
    print("--- END SCHEMA ---")
    print(f"|--------------------------------------------------")
    return schema


# --- LLM Interaction (Step 1: NL to SQL) ---

def nl_to_sql_sync(nl_query: str) -> str:
    """Synchronous function wrapper for the first LLM call."""
    
    # 1. Get database connection to retrieve data context
    conn = get_db_connection()
    try:
        schema = get_employee_table_schema(conn)
    finally:
        conn.close()
        
    # --- HEURISTIC LOGIC ---
    
    # 0. Check for aggregation keywords
    AGGREGATE_KEYWORDS = ['total', 'sum', 'count', 'average', 'max', 'min', 'by']
    is_aggregate_query = any(keyword in nl_query.lower() for keyword in AGGREGATE_KEYWORDS)
    
    # 1. Check for individual-targeting keywords
    INDIVIDUAL_KEYWORDS = ['salary of', 'pay for', 'who is', 'find', 'specific', 'show me', 'list']
    needs_name = any(keyword in nl_query.lower() for keyword in INDIVIDUAL_KEYWORDS)
            
    if not needs_name:
        words = nl_query.split()
        if len(words) > 1 and any(word[0].isupper() for word in words[1:]):
            needs_name = True
            
    # 2. Check for salary/currency keywords
    is_salary_query = any(keyword in nl_query.lower() for keyword in ['salary', 'pay', 'compensation'])
            
    # 3. Determine all critical fields required for the SELECT statement
    critical_columns = []
    
    # ONLY apply the heuristic if it is NOT an aggregate query
    if not is_aggregate_query:
        if needs_name:
            critical_columns.extend(['first_name', 'last_name'])
        if is_salary_query:
            critical_columns.extend(['salary_local', 'salary_usd'])

    # 4. Build the critical rule for the LLM
    name_salary_rule = ""
    if critical_columns:
        required_selects = ", ".join(sorted(list(set(critical_columns))))

        # Instruction guides LLM to include the specific fields for non-aggregate lookups
        name_salary_rule = f"""
    CRITICAL RULE: Since this is a lookup for individuals, if the query results in selecting a subset of columns (e.g., only 1-3), 
    you MUST ensure the SELECT clause also includes ALL of the following fields for identification and completeness: {required_selects}.
        """
        
    # --- END HEURISTIC LOGIC ---
        
    # SYSTEM PROMPT: Enforce Single-Line, Raw SQL
    system_prompt = f"""
    You are an expert SQL generator for a MySQL HR database. Your task is to convert a user's natural language query into a single, valid MySQL SELECT query.
    
    RULES:
    1. The query MUST be executable against the provided SCHEMA and be a SELECT statement.
    2. DO NOT include ANY explanatory text, comments, or markdown formatting (like ```sql). 
    3. The output MUST be ONLY the raw SQL query.
    4. Only use the 'employees' table.
    5. For date calculations (e.g., 'last 6 months'), use the MySQL function DATE_SUB(CURDATE(), INTERVAL X MONTH).
    {name_salary_rule}
    
    SCHEMA and CONTEXT:
    {schema}
    """
    
    print(f"\n|--- VAR TRACE: system_prompt (FULL) ---")
    print("--- START SYSTEM PROMPT ---")
    print(system_prompt)
    print("--- END SYSTEM PROMPT ---")
    print(f"|----------------------------------------")


    sql_query = ""
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": nl_query}
            ],
            temperature=0.0
        )
        
        raw_llm_output = (response.choices[0].message.content or "").strip()
        
        # --- AGGRESSIVE CLEANUP AND EXTRACTION ---
        sql_query = raw_llm_output
        sql_match = re.search(r"SELECT\s.*?;\s*```|SELECT\s.*", sql_query, re.DOTALL | re.IGNORECASE)

        if sql_match:
            sql_query = sql_match.group(0).replace('```sql', '').replace('```', '').strip()
            
            # Date calculation correction
            if re.search(r'last\s+(\d+)\s+months', nl_query, re.IGNORECASE):
                number_match = re.search(r'last\s+(\d+)\s+months', nl_query, re.IGNORECASE)
                number = number_match.group(1) if number_match else '6'
                correct_date_func = f"DATE_SUB(CURDATE(), INTERVAL {number} MONTH)"
                
                sql_query = re.sub(r'(>=|<=)\s*.*?(DATEADD|GETDATE|NOW|DATE_SUB|CURDATE)\s*\(.*?\)', 
                                   f'>= {correct_date_func}', 
                                   sql_query, 
                                   flags=re.IGNORECASE)

            # Final cleanup
            sql_query = " ".join(sql_query.split()).strip().rstrip(';')
            
        else:
            raise ValueError("LLM response did not contain a valid SQL SELECT query.")
        # --- END AGGRESSIVE CLEANUP ---

        print(f"\n|--- VAR TRACE: nl_to_sql (Post-LLM) ---")
        print(f"|   raw_llm_output (FULL): {raw_llm_output!r}")
        print(f"|   sql_query (cleaned): {sql_query}")
        print(f"|----------------------------------------")
        return sql_query
        
    except Exception as e:
        print(f"OpenAI API Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate SQL from the LLM.")

# --- LLM Interaction (Step 2: Summary Generation) ---

def convert_decimals_to_float(obj):
    """Recursively converts Decimal and date/datetime objects within dicts/lists to JSON-serializable types."""
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, (date, datetime)):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: convert_decimals_to_float(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_decimals_to_float(e) for e in obj]
    return obj


def summarize_results_sync(nl_query: str, results: list) -> str:
    """Synchronous function for the second LLM call (summary)."""
    
    # 1. FIX: Process results to convert Decimal objects before JSON serialization
    clean_results = convert_decimals_to_float(results)

    # Ensure clean_results is a list so slicing/len are safe for type checkers and runtime
    if not isinstance(clean_results, (list, tuple)):
        clean_results = [clean_results]
    
    # 2. Convert the first few results (max 10) to a JSON string for the LLM context.
    max_records = 10
    json_results = json.dumps(clean_results[:max_records], indent=2)
    
    if len(clean_results) > max_records:
        json_results += f"\n... (truncated {len(clean_results) - max_records} more records)"
        
    system_prompt = """
    You are an HR data summarization expert. Your task is to take a user's original question and the corresponding raw database results, and generate a concise, descriptive summary.

    RULES:
    1. Focus on the core findings. For example, if the data is grouped by department, list the count or total for each group.
    2. The output MUST be a single paragraph, not a list, table, or code block.
    3. Keep it brief (2-3 sentences max) but ensure it answers the user's intent based on the data provided.
    4. Include specific numbers (counts, sums, percentages) derived from the provided results.
    """
    
    user_content = f"""
    Original User Question: {nl_query}

    --- RAW DATABASE RESULTS (JSON) ---
    Total Records Found: {len(results)}
    {json_results}
    """
    
    print(f"\n|--- VAR TRACE: summarize_results_with_llm (Input) ---")
    print(f"|   nl_query: {nl_query!r}")
    print(f"|   json_results (start): {json_results[:200]!r}...")
    print(f"|-----------------------------------------------------")


    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini", 
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=0.1 
        )
        
        summary = (response.choices[0].message.content or "").strip()
        print(f"\n|--- VAR TRACE: summarize_results_with_llm (Output) ---")
        print(f"|   summary: {summary!r}")
        return summary
        
    except Exception as e:
        print(f"OpenAI API Error during summarization: {e}")
        return f"LLM Summary Failed: Could not generate a summary due to an API error. The query was: {nl_query}"


# --- API Endpoint (FINAL ASYNCHRONOUS IMPLEMENTATION) ---

@app.post("/query")
async def process_query(nl_query_data: NaturalLanguageQuery):
    """
    Accepts a natural language query, converts it to SQL, 
    executes the SQL, and returns the results with an LLM summary.
    """
    print("\n" + "#"*80)
    print("# API ENDPOINT: /query received request.")
    
    nl_query = (nl_query_data.query or "").strip()
    print(f"\n|--- VAR TRACE: process_query (Input) ---")
    print(f"|   nl_query (Stripped): {nl_query!r}")
    print(f"|-----------------------------------------")

    # 1. Convert NL to SQL (Step 1 - Run in thread pool)
    sql_query = await asyncio.to_thread(nl_to_sql_sync, nl_query)
    print(f"\n|--- VAR TRACE: process_query (SQL Output) ---")
    print(f"|   sql_query: {sql_query!r}")
    print(f"|---------------------------------------------")


    # 2. Execute SQL against the database (IO bound)
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True) 
    results = []
    
    try:
        cursor.execute(sql_query)
        results = cursor.fetchall()
        
    except mysql.connector.Error as err:
        print(f"SQL Execution Error: {err}")
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid SQL or Database Error. Executed SQL: {sql_query}"
        )
    finally:
        cursor.close()
        conn.close()
        print(f"|--- VAR TRACE: process_query (Execution Final) ---")
        print(f"|   conn closed.")
        print(f"|--------------------------------------")

    
    # 3. Generate Summary (Step 2 - Run in thread pool)
    llm_summary_text = await asyncio.to_thread(summarize_results_sync, nl_query, results)

    # 4. Return Final Response
    print(f"|   results (count): {len(results)}")
    
    response = {
        "query": nl_query,
        "sql": sql_query,
        "count": len(results),
        "records": results,
        "extraDetailsText": llm_summary_text 
    }

    print("#"*80)
    return response

# --- Health Check Endpoint ---

@app.get("/")
def read_root():
    return {"status": "NL HR Query API is running", "version": "1.0"}

# --- Execution Entry ---
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)