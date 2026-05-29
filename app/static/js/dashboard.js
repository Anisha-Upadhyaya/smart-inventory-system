document.addEventListener('DOMContentLoaded', () => {
    // Select canvas contexts
    const salesCtx = document.getElementById('salesTrendChart');
    const categoryCtx = document.getElementById('categoryDistributionChart');

    if (!salesCtx || !categoryCtx) return;

    // Fetch JSON from analytics API endpoint
    fetch('/api/stats')
        .then(response => response.json())
        .then(data => {
            // Render Revenue Trend Chart (Line Chart)
            new Chart(salesCtx, {
                type: 'line',
                data: {
                    labels: data.months,
                    datasets: [{
                        label: 'Monthly Revenue ($)',
                        data: data.revenue,
                        borderColor: '#4361ee',
                        backgroundColor: 'rgba(67, 97, 238, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.3
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            grid: {
                                color: '#e9ecef'
                            }
                        },
                        x: {
                            grid: {
                                display: false
                            }
                        }
                    }
                }
            });

            // Render Category Distribution (Doughnut Chart)
            new Chart(categoryCtx, {
                type: 'doughnut',
                data: {
                    labels: data.categories,
                    datasets: [{
                        data: data.category_counts,
                        backgroundColor: [
                            '#4361ee',
                            '#3f37c9',
                            '#4cc9f0',
                            '#f72585',
                            '#7209b7',
                            '#ffb703'
                        ],
                        borderWidth: 2,
                        borderColor: '#ffffff'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                boxWidth: 12,
                                padding: 15,
                                font: {
                                    size: 11
                                }
                            }
                        }
                    }
                }
            });
        })
        .catch(err => console.error('Error fetching dashboard stats:', err));
});
