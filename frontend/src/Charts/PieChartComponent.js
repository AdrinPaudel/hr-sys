import React from 'react';
import { Pie } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';

// Register Chart.js components needed for the Pie Chart
ChartJS.register(ArcElement, Tooltip, Legend);

// Define a consistent set of colors for the chart slices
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


const PieChartComponent = ({ chartData, grandTotal, valueColumn }) => {
    // 1. Prepare Data for Chart.js
    const data = {
        labels: chartData.map(d => d.label),
        datasets: [
            {
                data: chartData.map(d => d.value),
                backgroundColor: CHART_COLORS.slice(0, chartData.length),
                borderColor: '#ffffff', // White border between slices
                borderWidth: 1,
            },
        ],
    };

    // 2. Define Chart Options
    const options = {
        responsive: true,
        plugins: {
            legend: {
                position: 'right', // Place legend on the side
                labels: {
                    // Use the data directly to calculate percentages and construct the final label text.
                    generateLabels: (chart) => {
                        const data = chart.data;
                        if (!data.labels || data.datasets.length === 0) return [];
                        
                        const dataset = data.datasets[0];
                        const total = dataset.data.reduce((sum, value) => sum + value, 0);

                        return data.labels.map((label, index) => {
                            const value = dataset.data[index];
                            const percentage = (value / total * 100).toFixed(1);
                            const backgroundColor = dataset.backgroundColor[index];
                            
                            return {
                                text: `${label}: (${percentage}%)`,
                                fillStyle: backgroundColor,
                                strokeStyle: dataset.borderColor,
                                lineWidth: dataset.borderWidth,
                                hidden: isNaN(value),
                                index: index
                            };
                        });
                    }
                }
            },
            tooltip: {
                callbacks: {
                    // Custom tooltip to show currency formatting
                    label: function(context) {
                        let label = context.label.split('(')[0].trim() || ''; // Get base label
                        const value = context.parsed;
                        // 💡 FIX: Use the new conditional formatter
                        label += `: ${formatValue(value, valueColumn)}`; 
                        return label;
                    }
                }
            },
            title: {
                display: false,
            }
        },
        // Aspect ratio for a square chart area
        maintainAspectRatio: false, 
    };

    return (
        <div className="chart-wrapper">
             {/* 💡 FIX: Use the new conditional formatter */}
            <p className="chart-grand-total">
                Total {valueColumn.toUpperCase().replace('_', ' ')}: 
                <strong> {formatValue(grandTotal, valueColumn)}</strong>
            </p>
            <div style={{ position: 'relative', height: '400px', width: '100%' }}>
                <Pie data={data} options={options} />
            </div>
        </div>
    );
};

export default PieChartComponent;