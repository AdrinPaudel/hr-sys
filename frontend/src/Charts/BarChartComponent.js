import React from 'react';
import { Bar } from 'react-chartjs-2';
import { 
    Chart as ChartJS, 
    CategoryScale, 
    LinearScale, 
    BarElement, 
    Title, 
    Tooltip, 
    Legend 
} from 'chart.js';

// Register Chart.js components needed for the Bar Chart
ChartJS.register(
    CategoryScale, 
    LinearScale, 
    BarElement, 
    Title, 
    Tooltip, 
    Legend
);

const CHART_COLORS = [
    '#34495e', // Dark Blue-Gray
    '#16a085', // Teal
    '#7f8c8d', // Neutral Gray
    '#2ecc71', // Green
    '#e67e22', // Orange
    '#9b59b6', // Purple
    '#e74c3c', // Red
    '#3498db', // Light Blue
];

// 💡 FIX: Helper function now conditionally prepends '$' based on the column name.
const formatValue = (num, valueColumn) => {
    const isCurrency = valueColumn.includes('salary') || valueColumn.includes('usd');
    const formattedNum = Math.round(num).toLocaleString();
    return isCurrency ? `$${formattedNum}` : formattedNum;
};


const BarChartComponent = ({ chartData, labelColumn, valueColumn, grandTotal }) => {
    
    // 1. Prepare Data for Chart.js
    const data = {
        labels: chartData.map(d => d.label),
        datasets: [
            {
                label: valueColumn.toUpperCase().replace('_', ' '),
                data: chartData.map(d => d.value),
                // Use alternating or single color scheme for bars
                backgroundColor: chartData.map((_, index) => CHART_COLORS[index % CHART_COLORS.length]),
                borderColor: '#ffffff',
                borderWidth: 1,
            },
        ],
    };

    // 2. Define Chart Options
    const options = {
        responsive: true,
        plugins: {
            legend: {
                display: false, // Often hidden for single-dataset bar charts
            },
            tooltip: {
                callbacks: {
                    // Custom tooltip to show currency formatting
                    label: function(context) {
                        let label = context.dataset.label || '';
                        if (label) {
                            label += ': ';
                        }
                        const value = context.parsed.y;
                        // 💡 FIX: Use the new conditional formatter
                        label += `${formatValue(value, valueColumn)}`; 
                        return label;
                    }
                }
            },
            title: {
                display: false,
            }
        },
        maintainAspectRatio: false,
        scales: {
            y: {
                beginAtZero: true,
                title: {
                    display: true,
                    text: valueColumn.toUpperCase().replace('_', ' ')
                },
                ticks: {
                    // 💡 FIX: Format Y-axis ticks using the new conditional formatter
                    callback: function(value) {
                         // We need a helper for this that doesn't rely on being inside the component props
                         // For simplicity in this callback context, we'll check valueColumn via props outside.
                         const isCurrency = valueColumn.includes('salary') || valueColumn.includes('usd');
                         const formattedNum = value.toLocaleString();
                         return isCurrency ? `$${formattedNum}` : formattedNum;
                    }
                }
            },
            x: {
                title: {
                    display: true,
                    text: labelColumn.toUpperCase().replace('_', ' ')
                }
            }
        }
    };

    return (
        <div className="chart-wrapper">
            {/* 💡 FIX: Use the new conditional formatter */}
            <p className="chart-grand-total">
                Total {valueColumn.toUpperCase().replace('_', ' ')}: 
                <strong> {formatValue(grandTotal, valueColumn)}</strong>
            </p>
            <div style={{ position: 'relative', height: '400px', width: '100%' }}>
                <Bar data={data} options={options} />
            </div>
        </div>
    );
};

export default BarChartComponent;