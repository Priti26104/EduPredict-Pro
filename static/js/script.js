/* ============================================================
   COLLEGE PREDICTOR - FRONTEND LOGIC
   Handles form submission, API calls, and results visualization
============================================================ */

// ============================================================
// STATE MANAGEMENT
// ============================================================

let allPredictions = [];
let filteredPredictions = [];
let currentPage = 1;
const itemsPerPage = 20;
let probabilityChart = null;

// ============================================================
// DOM ELEMENTS
// ============================================================

const predictionForm = document.getElementById('predictionForm');
const percentileInput = document.getElementById('percentile');
const branchSelect = document.getElementById('branch');
const categorySelect = document.getElementById('category');
const seatTypeRadios = document.querySelectorAll('input[name="seat_type"]');
const predictBtn = document.getElementById('predictBtn');
const btnLoader = document.getElementById('btnLoader');
const formError = document.getElementById('formError');

const resultsPanel = document.getElementById('resultsPanel');
const tableSection = document.getElementById('tableSection');
const noResultsMessage = document.getElementById('noResultsMessage');
const globalError = document.getElementById('globalError');

const safeStat = document.getElementById('safeStat');
const moderateStat = document.getElementById('moderateStat');
const dreamStat = document.getElementById('dreamStat');

const resultsTable = document.getElementById('resultsTable');
const tableBody = document.getElementById('tableBody');
const paginationDiv = document.getElementById('pagination');

const searchInput = document.getElementById('searchInput');
const filterClassification = document.getElementById('filterClassification');

const probabilityChartCanvas = document.getElementById('probabilityChart');

// ============================================================
// INITIALIZATION
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🎓 College Predictor initialized');

    // Attach event listeners
    predictionForm.addEventListener('submit', handleFormSubmit);
    searchInput.addEventListener('input', handleSearch);
    filterClassification.addEventListener('change', handleFilterChange);

    // Load initial data
    loadBranches();
    loadCategories();
});

// ============================================================
// FORM HANDLING
// ============================================================

async function handleFormSubmit(event) {
    event.preventDefault();

    // Clear previous errors
    hideError();
    hideGlobalError();

    // Validate form
    const validation = validateForm();
    if (!validation.valid) {
        showError(validation.errors.join(', '));
        return;
    }

    // Get form data
    const percentile = parseFloat(percentileInput.value);
    const branch = branchSelect.value;
    const category = categorySelect.value;
    const seatType = document.querySelector('input[name="seat_type"]:checked').value;

    // Show loading state
    setLoading(true);

    try {
        // Make API request
        const response = await fetch('/api/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                percentile: percentile,
                branch: branch,
                category: category,
                seat_type: seatType
            })
        });

        const data = await response.json();

        if (response.ok && data.status === 'success') {
            // Success - display results
            displayResults(data);
        } else if (data.status === 'no_results') {
            // No results found
            showNoResults(data.message);
        } else {
            // Error
            showGlobalError(data.message || 'Prediction failed. Please try again.');
            console.error('API error:', data);
        }
    } catch (error) {
        showGlobalError('Error: Unable to connect to server. Please try again.');
        console.error('Fetch error:', error);
    } finally {
        setLoading(false);
    }
}

function validateForm() {
    const errors = [];

    const percentile = parseFloat(percentileInput.value);
    if (isNaN(percentile) || percentile < 0 || percentile > 100) {
        errors.push('Valid percentile (0-100) required');
    }

    if (!branchSelect.value) {
        errors.push('Branch selection required');
    }

    return {
        valid: errors.length === 0,
        errors: errors
    };
}

// ============================================================
// API CALLS
// ============================================================

async function loadBranches() {
    try {
        const response = await fetch('/api/branches');
        const data = await response.json();

        if (data.status === 'success' && data.branches) {
            // Branches already populated from template, but this is for reference
            console.log('✓ Branches loaded:', data.branches.length);
        }
    } catch (error) {
        console.error('Error loading branches:', error);
    }
}

async function loadCategories() {
    try {
        const response = await fetch('/api/categories');
        const data = await response.json();

        if (data.status === 'success' && data.categories) {
            console.log('✓ Categories loaded:', data.categories.length);
        }
    } catch (error) {
        console.error('Error loading categories:', error);
    }
}

// ============================================================
// RESULTS DISPLAY
// ============================================================

function displayResults(data) {
    console.log('📊 Displaying results...');

    allPredictions = data.predictions;
    filteredPredictions = [...allPredictions];
    currentPage = 1;

    // Update summary stats
    updateSummaryStats(data.summary);

    // Display distribution chart
    displayProbabilityChart(data.distribution);

    // Display table
    displayResultsTable();

    // Show results sections
    resultsPanel.style.display = 'block';
    tableSection.style.display = 'block';
    noResultsMessage.style.display = 'none';

    // Scroll to results
    setTimeout(() => {
        resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }, 100);
}

function updateSummaryStats(summary) {
    safeStat.textContent = summary.safe;
    moderateStat.textContent = summary.moderate;
    dreamStat.textContent = summary.dream;
}

function displayProbabilityChart(distribution) {
    const ctx = probabilityChartCanvas.getContext('2d');

    // Destroy existing chart if it exists
    if (probabilityChart) {
        probabilityChart.destroy();
    }

    // Get colors based on classification
    const colors = distribution.classifications.map(c => {
        if (c === 'SAFE') return 'rgba(16, 185, 129, 0.8)';
        if (c === 'MODERATE') return 'rgba(245, 158, 11, 0.8)';
        if (c === 'DREAM') return 'rgba(239, 68, 68, 0.8)';
        return 'rgba(124, 58, 237, 0.8)';
    });

    probabilityChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: distribution.colleges,
            datasets: [{
                label: 'Admission Probability (%)',
                data: distribution.probabilities,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 0,
                borderRadius: 6,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            indexAxis: 'y',
            plugins: {
                legend: {
                    labels: {
                        color: '#e5e7eb',
                        font: {
                            size: 12,
                            weight: 'bold'
                        }
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(10, 10, 21, 0.9)',
                    titleColor: '#e5e7eb',
                    bodyColor: '#d1d5db',
                    borderColor: '#374151',
                    borderWidth: 1,
                    padding: 12,
                    displayColors: false,
                    callbacks: {
                        label: function(context) {
                            return 'Probability: ' + context.parsed.x.toFixed(1) + '%';
                        }
                    }
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    max: 100,
                    grid: {
                        color: 'rgba(55, 65, 81, 0.2)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#9ca3af',
                        font: {
                            size: 11
                        },
                        callback: function(value) {
                            return value + '%';
                        }
                    }
                },
                y: {
                    grid: {
                        drawBorder: false,
                        display: false
                    },
                    ticks: {
                        color: '#9ca3af',
                        font: {
                            size: 11
                        }
                    }
                }
            }
        }
    });
}

function displayResultsTable() {
    const startIdx = (currentPage - 1) * itemsPerPage;
    const endIdx = startIdx + itemsPerPage;
    const pageItems = filteredPredictions.slice(startIdx, endIdx);

    // Clear table
    tableBody.innerHTML = '';

    // Populate table
    pageItems.forEach((pred, idx) => {
        const rowNum = startIdx + idx + 1;
        const row = document.createElement('tr');

        // Add classification class for color coding
        const classificationClass = pred.classification.toLowerCase() + '-row';
        row.classList.add(classificationClass);

        row.innerHTML = `
            <td>#${rowNum}</td>
            <td><strong>${escapeHtml(pred.college_name)}</strong></td>
            <td>${escapeHtml(pred.branch)}</td>
            <td>${pred.cutoff_percentile}%</td>
            <td>${pred.student_percentile}%</td>
            <td>
                <div style="display: flex; align-items: center; gap: 6px;">
                    <div class="probability-bar" style="width: 60px;">
                        <div class="probability-bar-fill" style="width: ${pred.probability}%"></div>
                    </div>
                    ${pred.probability.toFixed(1)}%
                </div>
            </td>
            <td>
                <span class="classification-badge badge-${pred.classification.toLowerCase()}">
                    ${pred.classification}
                </span>
            </td>
            <td>${pred.competitiveness_score}%</td>
            <td>${pred.branch_demand_index}%</td>
            <td><strong>${pred.recommendation_score}%</strong></td>
        `;

        tableBody.appendChild(row);
    });

    // Display pagination
    displayPagination();
}

function displayPagination() {
    paginationDiv.innerHTML = '';

    const totalPages = Math.ceil(filteredPredictions.length / itemsPerPage);

    if (totalPages <= 1) return;

    // Previous button
    if (currentPage > 1) {
        const prevBtn = document.createElement('button');
        prevBtn.textContent = '← Previous';
        prevBtn.onclick = () => {
            currentPage--;
            displayResultsTable();
            resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        };
        paginationDiv.appendChild(prevBtn);
    }

    // Page numbers
    const maxVisible = 5;
    let startPage = Math.max(1, currentPage - Math.floor(maxVisible / 2));
    let endPage = Math.min(totalPages, startPage + maxVisible - 1);

    if (endPage - startPage < maxVisible - 1) {
        startPage = Math.max(1, endPage - maxVisible + 1);
    }

    for (let page = startPage; page <= endPage; page++) {
        const pageBtn = document.createElement('button');
        pageBtn.textContent = page;
        pageBtn.classList.toggle('active', page === currentPage);
        pageBtn.onclick = () => {
            currentPage = page;
            displayResultsTable();
            resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        };
        paginationDiv.appendChild(pageBtn);
    }

    // Next button
    if (currentPage < totalPages) {
        const nextBtn = document.createElement('button');
        nextBtn.textContent = 'Next →';
        nextBtn.onclick = () => {
            currentPage++;
            displayResultsTable();
            resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        };
        paginationDiv.appendChild(nextBtn);
    }
}

// ============================================================
// SEARCH & FILTER
// ============================================================

function handleSearch() {
    const query = searchInput.value.toLowerCase().trim();
    const classification = filterClassification.value;

    applyFilters(query, classification);
}

function handleFilterChange() {
    const query = searchInput.value.toLowerCase().trim();
    const classification = filterClassification.value;

    applyFilters(query, classification);
}

function applyFilters(searchQuery, classification) {
    filteredPredictions = allPredictions.filter(pred => {
        // Search filter
        const matchesSearch = searchQuery === '' ||
            pred.college_name.toLowerCase().includes(searchQuery) ||
            pred.branch.toLowerCase().includes(searchQuery);

        // Classification filter
        const matchesClassification = classification === '' ||
            pred.classification === classification;

        return matchesSearch && matchesClassification;
    });

    currentPage = 1;
    displayResultsTable();
}

// ============================================================
// ERROR HANDLING
// ============================================================

function showError(message) {
    formError.textContent = message;
    formError.style.display = 'block';
}

function hideError() {
    formError.style.display = 'none';
    formError.textContent = '';
}

function showGlobalError(message) {
    globalError.textContent = message;
    globalError.style.display = 'block';

    setTimeout(() => {
        hideGlobalError();
    }, 5000);
}

function hideGlobalError() {
    globalError.style.display = 'none';
}

function showNoResults(message) {
    document.getElementById('noResultsText').textContent = message ||
        'No colleges found matching your criteria. Try adjusting your percentile or branch selection.';

    noResultsMessage.style.display = 'block';
    resultsPanel.style.display = 'none';
    tableSection.style.display = 'none';

    noResultsMessage.scrollIntoView({ behavior: 'smooth' });
}

// ============================================================
// UI STATE
// ============================================================

function setLoading(isLoading) {
    if (isLoading) {
        predictBtn.disabled = true;
        predictBtn.querySelector('.btn-text').style.display = 'none';
        btnLoader.style.display = 'inline-flex';
    } else {
        predictBtn.disabled = false;
        predictBtn.querySelector('.btn-text').style.display = 'inline';
        btnLoader.style.display = 'none';
    }
}

// ============================================================
// UTILITY FUNCTIONS
// ============================================================

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Format large numbers with commas
function formatNumber(num) {
    return num.toLocaleString();
}

// Utility function to get color based on classification
function getClassificationColor(classification) {
    switch (classification) {
        case 'SAFE':
            return '#10b981';
        case 'MODERATE':
            return '#f59e0b';
        case 'DREAM':
            return '#ef4444';
        default:
            return '#6b7280';
    }
}

// ============================================================
// KEYBOARD SHORTCUTS
// ============================================================

document.addEventListener('keydown', function(event) {
    // Ctrl/Cmd + Enter to submit form
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
        const activeElement = document.activeElement;
        if (activeElement === percentileInput ||
            activeElement === branchSelect ||
            activeElement === categorySelect) {
            predictionForm.dispatchEvent(new Event('submit'));
        }
    }

    // Escape to clear errors
    if (event.key === 'Escape') {
        hideError();
        hideGlobalError();
    }
});

// ============================================================
// LOGGING
// ============================================================

console.log('%c🎓 College Predictor v1.0', 'color: #7c3aed; font-size: 16px; font-weight: bold;');
console.log('%cPowered by AI | Modern Dark Neon Dashboard', 'color: #a78bfa; font-size: 12px;');