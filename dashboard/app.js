/**
 * AutoResearch Dashboard - Frontend Application
 *
 * Provides real-time monitoring of autonomous research experiments via polling
 * Fetches data from Flask backend API endpoints at /api/*
 */

// ============================================================================
// Configuration
// ============================================================================

const API_BASE = 'http://localhost:5000/api';
const REFRESH_INTERVAL = 3000; // 3 seconds
let lastOnlineCheck = null;

// ============================================================================
// API Functions
// ============================================================================

/**
 * Fetch trends and statistics from the backend
 */
async function fetchTrends() {
    try {
        const response = await fetch(`${API_BASE}/trends`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        updateStatsPanel(data);
        updateCategoryBreakdown(data.category_stats);
        setOnlineIndicator();
        return data;
    } catch (error) {
        console.error('Error fetching trends:', error);
        setOfflineIndicator();
        return null;
    }
}

/**
 * Fetch latest results from the backend
 */
async function fetchResults() {
    try {
        const response = await fetch(`${API_BASE}/results?limit=20`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        updateResultsTable(data.results);
        setOnlineIndicator();
        return data;
    } catch (error) {
        console.error('Error fetching results:', error);
        setOfflineIndicator();
        return null;
    }
}

/**
 * Fetch configuration from the backend
 */
async function fetchConfig() {
    try {
        const response = await fetch(`${API_BASE}/config`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        updateConfigDisplay(data);
        setOnlineIndicator();
        return data;
    } catch (error) {
        console.error('Error fetching config:', error);
        setOfflineIndicator();
        return null;
    }
}

// ============================================================================
// DOM Update Functions
// ============================================================================

/**
 * Update the stats panel with data from /api/trends
 */
function updateStatsPanel(data) {
    // Update total experiments count
    const totalElement = document.getElementById('total-count');
    if (totalElement) {
        totalElement.textContent = data.total_experiments || 0;
    }

    // Update average score
    const avgElement = document.getElementById('avg-score');
    if (avgElement) {
        const avgScore = data.avg_score || 0;
        avgElement.textContent = avgScore.toFixed(4);
    }

    // Update last update timestamp
    updateTimestamp(data.timestamp);
}

/**
 * Update the configuration display (autonomy mode)
 */
function updateConfigDisplay(data) {
    const autonomyElement = document.getElementById('autonomy-mode');
    if (autonomyElement) {
        autonomyElement.textContent = (data.autonomy_level || 'semi').toUpperCase();
    }
}

/**
 * Update the results table with latest results
 */
function updateResultsTable(results) {
    const tbody = document.getElementById('results-body');
    const emptyMessage = document.getElementById('empty-message');

    if (!tbody) return;

    // Show/hide empty message
    if (!results || results.length === 0) {
        emptyMessage.style.display = 'block';
        tbody.innerHTML = '';
        return;
    }

    emptyMessage.style.display = 'none';

    // Render table rows
    const rows = results.map(result => {
        const taskId = result.task_id || 'unknown';
        const category = (result.task_category || 'unknown').toUpperCase();
        const difficulty = result.task_difficulty || 0;
        const score = result.success_score || 0;
        const decision = (result.decision || 'UNKNOWN').toUpperCase();
        const executionTime = (result.execution_time || 0).toFixed(2);

        // Determine score color class
        let scoreClass = '';
        if (score < 0.33) scoreClass = 'low';
        else if (score < 0.67) scoreClass = 'medium';

        // Determine decision color class
        let decisionClass = '';
        if (decision === 'KEEP') decisionClass = 'keep';
        else if (decision === 'DISCARD') decisionClass = 'discard';

        return `
            <tr>
                <td class="task-id">${escapeHtml(taskId.substring(0, 12))}</td>
                <td class="category">${escapeHtml(category)}</td>
                <td class="difficulty">${difficulty}</td>
                <td class="score ${scoreClass}">${score.toFixed(4)}</td>
                <td class="decision ${decisionClass}">${escapeHtml(decision)}</td>
                <td class="time">${executionTime}s</td>
            </tr>
        `;
    }).join('');

    tbody.innerHTML = rows;
}

/**
 * Update the category breakdown section
 */
function updateCategoryBreakdown(categoryStats) {
    const container = document.getElementById('category-breakdown');
    const emptyMessage = document.getElementById('empty-categories-message');

    if (!container) return;

    // Check if there are any categories
    const categories = Object.keys(categoryStats || {});

    if (categories.length === 0) {
        emptyMessage.style.display = 'block';
        container.innerHTML = '';
        return;
    }

    emptyMessage.style.display = 'none';

    // Render category cards
    const cards = categories.map(category => {
        const stats = categoryStats[category];
        const count = stats.count || 0;
        const avgScore = stats.avg_score || 0;

        return `
            <div class="category-card">
                <div class="category-name">${escapeHtml(category)}</div>
                <div class="category-count">${count}</div>
                <div class="category-count-label">Experiments</div>
                <div class="category-avg-label">Average Score</div>
                <div class="category-avg">${avgScore.toFixed(4)}</div>
            </div>
        `;
    }).join('');

    container.innerHTML = cards;
}

/**
 * Update the last update timestamp
 */
function updateTimestamp(isoTimestamp) {
    const timeElement = document.getElementById('last-update-time');
    if (!timeElement) return;

    try {
        const date = new Date(isoTimestamp);
        timeElement.textContent = date.toLocaleTimeString();
    } catch (error) {
        console.error('Error parsing timestamp:', error);
        timeElement.textContent = 'ERROR';
    }
}

/**
 * Set online status indicator
 */
function setOnlineIndicator() {
    const dot = document.getElementById('status-dot');
    const text = document.getElementById('status-text');

    if (dot) {
        dot.classList.remove('offline');
        dot.classList.add('online');
    }

    if (text) {
        text.textContent = 'Online';
    }

    lastOnlineCheck = Date.now();
}

/**
 * Set offline status indicator
 */
function setOfflineIndicator() {
    const dot = document.getElementById('status-dot');
    const text = document.getElementById('status-text');

    if (dot) {
        dot.classList.remove('online');
        dot.classList.add('offline');
    }

    if (text) {
        text.textContent = 'Offline';
    }
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Escape HTML special characters to prevent XSS
 */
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

// ============================================================================
// Polling Loop
// ============================================================================

/**
 * Perform a complete refresh cycle
 */
async function refreshDashboard() {
    console.log('[Dashboard] Refresh cycle started');

    // Fetch all data in parallel
    await Promise.all([
        fetchTrends(),
        fetchResults(),
        fetchConfig()
    ]);

    console.log('[Dashboard] Refresh cycle completed');
}

// ============================================================================
// Initialization
// ============================================================================

/**
 * Initialize the dashboard on page load
 */
function initializeDashboard() {
    console.log('[Dashboard] Initializing...');

    // Perform initial load
    refreshDashboard();

    // Set up polling interval
    setInterval(refreshDashboard, REFRESH_INTERVAL);

    console.log(`[Dashboard] Polling started (interval: ${REFRESH_INTERVAL}ms)`);
}

// Wait for DOM to be ready before initializing
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeDashboard);
} else {
    // DOM is already loaded
    initializeDashboard();
}
