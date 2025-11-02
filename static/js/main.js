// Common utility functions
class EduPredictApp {
    constructor() {
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadInitialData();
    }

    setupEventListeners() {
        // Form submissions
        document.addEventListener('submit', (e) => {
            if (e.target.classList.contains('predictor-form')) {
                e.preventDefault();
                this.handleFormSubmit(e.target);
            }
        });

        // Dynamic form updates
        document.addEventListener('change', (e) => {
            if (e.target.name === 'cap_round') {
                this.loadFormData(e.target.value, e.target.dataset.type);
            }
        });
    }

    async loadFormData(capRound, type) {
        try {
            const response = await fetch(`/api/${type}_data`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ cap_round: capRound })
            });

            const data = await response.json();

            if (data.success) {
                this.updateFormOptions(data, type);
            } else {
                this.showAlert('Error loading data: ' + data.error, 'danger');
            }
        } catch (error) {
            this.showAlert('Network error: ' + error.message, 'danger');
        }
    }

    updateFormOptions(data, type) {
        // Update branch/course options
        const branchSelect = document.getElementById(`${type}-branch`);
        if (branchSelect) {
            branchSelect.innerHTML = data.branches.map(branch =>
                `<option value="${branch}">${branch}</option>`
            ).join('');
        }

        // Update city options
        const citySelect = document.getElementById(`${type}-cities`);
        if (citySelect) {
            citySelect.innerHTML = data.cities.map(city =>
                `<option value="${city}">${city}</option>`
            ).join('');
        }
    }

    async handleFormSubmit(form) {
        const formData = new FormData(form);
        const data = Object.fromEntries(formData);

        // Convert arrays for multiselect
        const multiSelects = form.querySelectorAll('select[multiple]');
        multiSelects.forEach(select => {
            data[select.name] = Array.from(select.selectedOptions).map(option => option.value);
        });

        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';

        try {
            const response = await fetch(form.dataset.endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (result.success) {
                this.displayResults(result, form.dataset.type);
            } else {
                this.showAlert('Error: ' + result.error, 'danger');
            }
        } catch (error) {
            this.showAlert('Network error: ' + error.message, 'danger');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fas fa-search"></i> Find Colleges';
        }
    }

    displayResults(result, type) {
        const resultsContainer = document.getElementById(`${type}-results`);
        if (!resultsContainer) return;

        if (result.count === 0) {
            resultsContainer.innerHTML = `
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle"></i>
                    No colleges found matching your criteria
                </div>
            `;
            return;
        }

        // Create chart
        this.createChart(result.data, type);

        // Create table
        const tableHtml = this.createTable(result.data, type);
        resultsContainer.innerHTML = tableHtml;

        // Show success message
        this.showAlert(`Found ${result.count} colleges matching your criteria`, 'success');
    }

    createChart(data, type) {
        const chartContainer = document.getElementById(`${type}-chart`);
        if (!chartContainer) return;

        const xValues = data.slice(0, 20).map(item => item.Institute);
        const yValues = data.slice(0, 20).map(item => item.Percentile || item.Rank);
        const colors = data.slice(0, 20).map((_, i) =>
            `hsl(${(i * 137.5) % 360}, 70%, 50%)`
        );

        const trace = type === 'engineering' ? {
            x: xValues,
            y: yValues,
            type: 'bar',
            marker: {
                color: colors
            }
        } : {
            x: xValues,
            y: yValues,
            mode: 'markers',
            type: 'scatter',
            marker: {
                size: 12,
                color: colors
            }
        };

        const layout = {
            title: `Top Colleges (${type})`,
            plot_bgcolor: 'rgba(0,0,0,0)',
            paper_bgcolor: 'rgba(0,0,0,0)',
            font: {
                color: '#2c3e50'
            },
            xaxis: {
                tickangle: -45
            }
        };

        Plotly.newPlot(chartContainer, [trace], layout);
    }

    createTable(data, type) {
            const headers = type === 'engineering' ? ['Institute', 'City', 'Percentile', 'Seat Type'] : ['Institute', 'City', 'Percentile', 'Rank'];

            const tableHeaders = headers.map(header => `<th>${header}</th>`).join('');

            const tableRows = data.map(item => `
            <tr>
                ${headers.map(header => 
                    `<td>${item[header.replace(' ', '_')] || item[header]}</td>`
                ).join('')}
            </tr>
        `).join('');

        return `
            <div class="results-section">
                <h4>College Results</h4>
                <div class="chart-container">
                    <div id="${type}-chart"></div>
                </div>
                <div class="data-table">
                    <table class="table table-striped">
                        <thead>
                            <tr>${tableHeaders}</tr>
                        </thead>
                        <tbody>${tableRows}</tbody>
                    </table>
                </div>
                <button class="btn btn-success mt-3" onclick="exportToCSV(${JSON.stringify(data)})">
                    <i class="fas fa-download"></i> Download Results
                </button>
            </div>
        `;
    }

    showAlert(message, type) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.querySelector('main').insertBefore(alertDiv, document.querySelector('main').firstChild);

        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }
}

// Export to CSV function
function exportToCSV(data, filename = 'results.csv') {
    if (!data.length) return;

    const headers = Object.keys(data[0]);
    const csvContent = [
        headers.join(','),
        ...data.map(row => 
            headers.map(header => 
                `"${(row[header] || '').toString().replace(/"/g, '""')}"`
            ).join(',')
        )
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.eduPredictApp = new EduPredictApp();
});