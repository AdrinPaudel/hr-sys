import React, { useState, useRef, useEffect, useMemo } from 'react';
import './App.css'; 
import PieChartComponent from './Charts/PieChartComponent'; 
import BarChartComponent from './Charts/BarChartComponent'; 

// API endpoint - configure based on your environment
// For local development: http://localhost:8000/query
// Update this to match your backend server address and port
const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/query';


// --- Component to render the database records in a responsive table ---
const ResultsTable = ({ records }) => {
    if (!records || records.length === 0) {
        return <p>No records found matching your query.</p>;
    }

    // Use the keys of the first record to generate table headers
    const columns = Object.keys(records[0]);

    return (
        <div className="table-container">
            <table>
                <thead>
                    <tr>
                        {columns.map(col => (
                            <th key={col}>{col.toUpperCase().replace('_', ' ')}</th>
                        ))}
                    </tr>
                </thead>
                <tbody>
                    {records.map((record, index) => (
                        <tr key={index}>
                            {columns.map(col => (
                                <td key={col}>{record[col] !== null ? record[col].toString() : '—'}</td>
                            ))}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};
// ----------------------------------------------------------------

// --- Helper function for Chart Eligibility (STRICTURE RULES) ---
const getChartEligibility = (records) => {
    // Rule 1: Need at least 3 data points
    if (!records || records.length < 3) return null; 

    const columns = Object.keys(records[0]);
    // Rule 2: Must have exactly two columns (e.g., Department, SUM(Salary))
    if (columns.length !== 2) return null; 

    // Rule 3: Define unacceptable columns for aggregation keys
    const UNACCEPTABLE_COLS = ['employee_id', 'hire_date', 'leave_type', 'first_name', 'last_name'];
    
    // Check for unacceptable columns in the result set
    if (columns.some(col => UNACCEPTABLE_COLS.includes(col))) {
        return null;
    }

    // Identify which column is the label (text) and which is the value (numeric)
    const [col1, col2] = columns;
    // Check type of first element in records for each column
    const isCol1Numeric = typeof records[0][col1] === 'number' || records[0][col1] instanceof Number;
    const isCol2Numeric = typeof records[0][col2] === 'number' || records[0][col2] instanceof Number;

    let labelCol, valueCol;

    // Check for one non-numeric (label) and one numeric (value)
    if (!isCol1Numeric && isCol2Numeric) {
        labelCol = col1;
        valueCol = col2;
    } else if (isCol1Numeric && !isCol2Numeric) {
        labelCol = col2;
        valueCol = col1;
    } else {
        return null; // Both numeric (e.g., avg salary, max salary) or both text
    }

    // --- Prepare Chart Data (Since it's pre-aggregated) ---
    let grandTotal = 0;
    records.forEach(record => {
        // Use parseFloat to ensure we're summing numbers
        grandTotal += parseFloat(record[valueCol]); 
    });

    const chartData = records.map(record => {
        const value = parseFloat(record[valueCol]);
        return {
            label: record[labelCol],
            value: value,
            percentage: (value / grandTotal) * 100
        };
    }).sort((a, b) => b.value - a.value);

    return {
        chartData,
        grandTotal,
        labelColumn: labelCol,
        valueColumn: valueCol
    };
};
// -----------------------------------------------------------


// --- Output Panel (to display each result) ---
const OutputPanel = React.forwardRef(({ query, sql, count, records, isError, errorMessage, extraDetailsText, defaultShowResults, onToggle }, ref) => {
    
    // State to manage the visibility of the results (table/graph). Initialized using the prop.
    const [showResults, setShowResults] = useState(defaultShowResults);
    
    // State for the selected output format
    const [outputFormat, setOutputFormat] = useState('Table'); 

    // Calculate chart eligibility only when records change
    const chartDataInfo = useMemo(() => getChartEligibility(records), [records]);
    const isChartable = !!chartDataInfo; 

    if (isError) {
        return (
            <div className="output-panel error-panel" ref={ref}>
                <h2>Query: <em>{query}</em></h2>
                <div className="error-message">Error: {errorMessage}</div>
            </div>
        );
    }
    
    // Helper to render the content based on selected format
    const renderContent = () => {
        // If data is not chartable OR format is set to Table, show the raw table
        if (outputFormat === 'Table' || !isChartable) {
            return <ResultsTable records={records} />;
        }
        
        // --- Chart Visualization ---
        // Destructure all required fields from chartDataInfo
        const { chartData, grandTotal, labelColumn, valueColumn } = chartDataInfo; 
        const chartTitle = `${labelColumn.toUpperCase().replace('_', ' ')} vs ${valueColumn.toUpperCase().replace('_', ' ')}`;
        
        if (outputFormat === 'PieChart') {
            return (
                <div className="chart-wrapper">
                    <h3 className="chart-title-summary">Pie Chart: {chartTitle}</h3>
                    <PieChartComponent 
                        chartData={chartData} 
                        grandTotal={grandTotal}
                        valueColumn={valueColumn}
                    />
                    <p className="chart-note">
                        *Visualization of pre-aggregated data from the database query.
                    </p>
                </div>
            );
        }

        if (outputFormat === 'BarChart') {
            return (
                <div className="chart-wrapper">
                    <h3 className="chart-title-summary">Bar Chart: {chartTitle}</h3>
                    <BarChartComponent 
                        chartData={chartData} 
                        labelColumn={labelColumn}
                        valueColumn={valueColumn}
                        grandTotal={grandTotal}
                    />
                    <p className="chart-note">
                        *Visualization of pre-aggregated data from the database query.
                    </p>
                </div>
            );
        }
        
        // Default to table if something goes wrong
        return <ResultsTable records={records} />;
    }

    // Handler for click on the main container (only runs if showResults is false)
    const handlePanelClick = () => {
        if (!showResults) {
            setShowResults(true);
            onToggle(true); 
        }
    };
    
    // Handler for the explicit toggle button
    const handleToggleClick = (e) => {
        e.stopPropagation();
        const newShowState = !showResults;
        setShowResults(newShowState);
        onToggle(newShowState);
    };


    return (
        // CONDITIONAL CLICK HANDLER: Only apply if results are hidden (collapsible).
        <div 
            className={`output-panel ${!showResults ? 'collapsible' : ''}`} 
            ref={ref}
            onClick={!showResults ? handlePanelClick : undefined}
        >
            
            {/* Row 1: Query Title */}
            <h2>Results for: <em>{query}</em></h2>
            
            <hr className="divider" /> 

            {/* Row 2: Extra Details Text and Toggle Button */}
            <div className="extra-details-row">
                {/* 💡 CHANGE: This is where the LLM summary text is now rendered */}
                <p className="extra-details-text-placeholder">
                    {extraDetailsText || "Summary generating..."} 
                </p>
                
                {/* Button is the EXPLICIT collapse/expand control */}
                <button 
                    className="extra-details-button" 
                    onClick={handleToggleClick} 
                >
                    ({showResults ? 'Collapse' : 'Expand'})
                </button>
            </div>
            
            <hr className="divider" /> 

            {/* Conditional Content Block */}
            {showResults && (
                <>
                    {/* Row 3: Records Count and Format Selector */}
                    <div className="format-control-row">
                        <p className="record-count">Records Found: {count}</p>
                        <div className="output-format-selector">
                            <span>Output: </span>
                            {['Table', 'PieChart', 'BarChart'].map(format => (
                                <button
                                    key={format}
                                    className={`format-button ${outputFormat === format ? 'active' : ''}`}
                                    onClick={(e) => {
                                        e.stopPropagation(); 
                                        setOutputFormat(format);
                                    }}
                                    // Disable chart buttons only if data is NOT chartable
                                    disabled={format !== 'Table' && !isChartable} 
                                >
                                    {format}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Row 4: The actual results content (Table/Chart) */}
                    {renderContent()}
                </>
            )}
        </div>
    );
});
// -----------------------------------------------------------


function App() {
  // State for the user's input query
  const [nlQuery, setNlQuery] = useState('');
  
  // State now stores an array of past results/errors (history)
  const [queryHistory, setQueryHistory] = useState([]); 

  // State for loading and errors
  const [isLoading, setIsLoading] = useState(false);
  
  // State for the *current* query's error, which will be logged to history
  const [currentError, setCurrentError] = useState(null); 
  
  // Ref to target the newest result's panel for targeted scrolling
  const lastResultRef = useRef(null);

  // NEW STATE: Stores the user's preference for new result visibility
  const [defaultShowResults, setDefaultShowResults] = useState(false); // Default to HIDDEN

  // NEW FUNCTION: Updates the preference state
  const handleTogglePreference = (isShown) => {
    setDefaultShowResults(isShown);
  }

  // Effect to scroll to the newest result whenever history is updated
  useEffect(() => {
    if (queryHistory.length > 0) {
        lastResultRef.current?.scrollIntoView({ 
            behavior: "smooth",
            block: "start" // Scrolls to the top of the element
        });
    }
  }, [queryHistory.length]);


  // --- API INTERACTION (The Link) ---
  const handleSubmit = async (e) => {
    e.preventDefault();
    setCurrentError(null);
    
    if (!nlQuery.trim()) {
      alert("Please enter a query.");
      return;
    }

    const currentQuery = nlQuery.trim();
    setIsLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query: currentQuery }),
      });

      const data = await response.json();

      if (!response.ok) {
        // Handle API errors
        const errorDetail = data.detail || `HTTP Error: ${response.status}`;
        setCurrentError(errorDetail);

        setQueryHistory(prevHistory => [...prevHistory, { 
            query: currentQuery, 
            isError: true, 
            errorMessage: errorDetail 
        }]);

      } else {
        // Success: Append the successful result to the history array (newest at bottom)
        setQueryHistory(prevHistory => [...prevHistory, { 
            ...data, 
            isError: false,
            // 💡 CRITICAL CHANGE: extraDetailsText now comes directly from the backend (data)
            extraDetailsText: data.extraDetailsText 
        }]);
        
        setNlQuery(''); 
      }

    } catch (err) {
      // Handle network errors 
      console.error("Fetch error:", err);
      const networkError = `Network Error: Could not reach the API at ${API_URL}. Is the backend running?`;
      setCurrentError(networkError);

      setQueryHistory(prevHistory => [...prevHistory, { 
          query: currentQuery, 
          isError: true, 
          errorMessage: networkError 
      }]);

    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="app-container">
      
      {/* 1. Header (Top) */}
      <header className="app-header">
        <h1>Natural Language HR Query Interface</h1>
      </header>

      {/* 2. Display Area (Middle) - History Scrollable Area */}
      <main className="results-display">
        
        {/* Welcome message shown only if history is empty */}
        {!isLoading && !currentError && queryHistory.length === 0 && (
            <p className="welcome-message">Ask a question about the HR database using natural language.</p>
        )}
        
        {/* Map over the history array (newest is last/bottom) */}
        {queryHistory.map((result, index) => (
            <OutputPanel
                key={index}
                // Assign the ref only to the last (newest) item
                ref={index === queryHistory.length - 1 ? lastResultRef : null} 
                query={result.query}
                sql={result.sql}
                count={result.count}
                records={result.records}
                isError={result.isError}
                errorMessage={result.errorMessage}
                extraDetailsText={result.extraDetailsText} 
                
                // PASS NEW PROPS
                defaultShowResults={defaultShowResults}
                onToggle={handleTogglePreference}
            />
        ))}

        {/* Loading message appears at the bottom of the history while waiting */}
        {isLoading && <p className="loading-message">Thinking... (Running NL-to-SQL + Summarization)</p>}
        
        {/* Current error message (briefly shown before being logged to history) */}
        {currentError && <div className="error-message">Error: {currentError}</div>}
      
      </main>

      {/* 3. Input Bar (Bottom) - Chat Style */}
      <form className="input-bar" onSubmit={handleSubmit}>
        <input
          type="text"
          value={nlQuery}
          onChange={(e) => setNlQuery(e.target.value)}
          placeholder="Type your HR query here (e.g., 'who are the sales managers?')"
          disabled={isLoading}
        />
        <button type="submit" disabled={isLoading} className="send-button">
          {isLoading ? '...' : '▶'}
        </button>
      </form>
    </div>
  );
}

export default App;