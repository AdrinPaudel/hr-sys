# HR System - Natural Language SQL Query Interface

A full-stack application that converts natural language queries into SQL and retrieves HR records from a MySQL database using OpenAI's API.

## Features

- **Natural Language Queries**: Convert plain English questions into SQL queries
- **Interactive Dashboard**: View results in tables and charts
- **Data Visualization**: Automatic pie and bar charts for aggregated data
- **Responsive UI**: Built with React for a modern user experience
- **FastAPI Backend**: Fast and efficient API server

## Prerequisites

- **Node.js** (v18+) - for frontend
- **Python** (3.9+) - for backend
- **MySQL** (5.7+) - for database
- **OpenAI API Key** - for LLM functionality

## Setup Instructions

### 1. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create a virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file from template
cp .env.example .env

# Edit .env with your credentials
# - MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, MYSQL_DATABASE
# - OPENAI_API_KEY (get from https://platform.openai.com/api-keys)
```

### 2. Database Setup

```bash
# Create MySQL database and table
mysql -u root -p < hrdatabase.sql

# Populate with mock data
python generate_mock_data.py

# Verify data was inserted
python view_current_database.py
```

### 3. Start Backend Server

```bash
python main.py
# Server runs on http://localhost:8000
```

### 4. Frontend Setup

```bash
# In a new terminal, navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Create .env file (optional, for custom API URL)
# REACT_APP_API_URL=http://localhost:8000/query

# Start development server
npm start
# Application opens on http://localhost:3000
```

## Environment Variables

### Backend (.env)

```
MYSQL_USER=your_mysql_user
MYSQL_PASSWORD=your_mysql_password
MYSQL_HOST=localhost
MYSQL_DATABASE=hr_database
MYSQL_PORT=3306
OPENAI_API_KEY=your_openai_api_key
```

### Frontend (.env)

```
REACT_APP_API_URL=http://localhost:8000/query
```

## Project Structure

```
├── backend/
│   ├── main.py                 # FastAPI server
│   ├── generate_mock_data.py  # Mock data generator
│   ├── view_current_database.py # Database viewer
│   ├── hrdatabase.sql         # Database schema
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Environment template
│   └── .env                    # Sensitive credentials (not in git)
│
├── frontend/
│   ├── src/
│   │   ├── App.js              # Main app component
│   │   ├── Charts/             # Chart components
│   │   └── ...
│   ├── package.json            # Node dependencies
│   └── .env                    # Frontend env (not in git)
│
└── .gitignore                  # Git ignore rules
```

## API Endpoints

### POST /query

Send a natural language query to the backend.

**Request:**
```json
{
  "query": "Show me the total salary by department"
}
```

**Response:**
```json
{
  "results": [
    {"department": "Engineering", "total_salary": 450000},
    {"department": "Finance", "total_salary": 320000}
  ]
}
```

## Usage Examples

- "List all employees in the Engineering department"
- "Show me employees hired in the last 6 months"
- "What is the average salary by role?"
- "How many employees are on leave?"
- "Display all active employees with their managers"

## Troubleshooting

**Database Connection Error**
- Ensure MySQL is running
- Check .env credentials match your MySQL setup
- Verify MySQL port (default 3306)

**OpenAI API Error**
- Verify OPENAI_API_KEY is correct
- Check your OpenAI account has available credits
- Ensure API key has necessary permissions

**Frontend Cannot Connect to Backend**
- Check backend server is running on http://localhost:8000
- Verify REACT_APP_API_URL in frontend .env matches backend URL
- Check CORS settings in backend (main.py)

## Important Security Notes

⚠️ **Never commit the following to version control:**
- `.env` file (contains API keys and passwords)
- `node_modules/` directory
- `__pycache__/` directory
- Any sensitive credentials

Always use `.env.example` as a template and keep actual credentials in `.env` (not tracked by git).

## License

[Add your license here]

## Support

[Add contact/support information]
