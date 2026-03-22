/**
 * AutoResearch Dashboard - Frontend Application
 *
 * Provides real-time monitoring of autonomous research experiments via polling
 * Fetches data from Flask backend API endpoints at /api/*
 */

// ============================================================================
// Configuration
// ============================================================================

// Issue #1: Make API URL configurable instead of hardcoded
const API_BASE = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
    ? 'http://localhost:5000/api'
    : window.location.origin + '/api';

const REFRESH_INTERVAL = 3000; // 3 seconds

// Issue #3 & #6: Track refresh state to prevent overlapping requests
let isRefreshing = false;

// Issue #5: Track health of individual endpoints
let apiHealth = {
    trends: false,
    results: false,
    config: false,
    scheduler: false
};

// WebSocket management
let socket = null;
let isWebSocketConnected = false;

// ============================================================================
// API Functions
// ============================================================================

/**
 * Issue #2: Fetch with timeout to prevent indefinite hanging
 * @param {string} url - The URL to fetch
 * @param {number} timeout - Timeout in milliseconds (default: 5000)
 * @returns {Promise<Response>}
 */
async function fetchWithTimeout(url, timeout = 5000) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeout);
    try {
        const response = await fetch(url, { signal: controller.signal });
        clearTimeout(timeoutId);
        return response;
    } catch (error) {
        clearTimeout(timeoutId);
        throw error;
    }
}

// ============================================================================
// WebSocket Functions
// ============================================================================

/**
 * Initialize WebSocket connection with graceful fallback to polling
 */
function initWebSocket() {
    try {
        // Determine socket server URL
        const socketUrl = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
            ? 'http://localhost:5000'
            : window.location.origin;

        // Create socket connection with reconnection enabled
        socket = io(socketUrl, {
            reconnection: true,
            reconnectionDelay: 1000,
            reconnectionDelayMax: 5000,
            reconnectionAttempts: 5
        });

        // Connection successful
        socket.on('connect', () => {
            isWebSocketConnected = true;
            setOnlineIndicator();
        });

        // Disconnection handler
        socket.on('disconnect', (reason) => {
            isWebSocketConnected = false;
            // Polling will continue as fallback, so don't show offline
        });

        // Error handler
        socket.on('error', (error) => {
            console.error('WebSocket error:', error);
            isWebSocketConnected = false;
        });

        // Handle results updates from server
        socket.on('results_updated', (data) => {
            if (data.results) {
                updateResultsTable(data.results);
            }
            if (data.timestamp) {
                updateTimestamp(data.timestamp);
            }
        });

        // Handle trends updates from server
        socket.on('trends_updated', (data) => {
            if (typeof data.total !== 'undefined') {
                const totalElement = document.getElementById('total-count');
                if (totalElement) {
                    totalElement.textContent = data.total;
                }
            }
            if (typeof data.avg_score !== 'undefined') {
                const avgElement = document.getElementById('avg-score');
                if (avgElement) {
                    avgElement.textContent = parseFloat(data.avg_score).toFixed(4);
                }
            }
            if (data.timestamp) {
                updateTimestamp(data.timestamp);
            }
        });

        // Connection response (just acknowledge, no action needed)

    } catch (error) {
        console.error('WebSocket initialization failed, falling back to polling:', error);
        isWebSocketConnected = false;
        // Polling will continue automatically
    }
}

/**
 * Issue #5: Update API health status for individual endpoint
 */
function updateApiHealth(endpoint, status) {
    apiHealth[endpoint] = status;
    // Only show online if ALL endpoints are healthy
    if (apiHealth.trends && apiHealth.results && apiHealth.config) {
        setOnlineIndicator();
    } else {
        setOfflineIndicator();
    }
}

/**
 * Fetch trends and statistics from the backend
 * Issue #2: Uses fetchWithTimeout
 * Issue #4: Validates required fields before using
 * Issue #5: Updates health status
 */
async function fetchTrends() {
    try {
        const response = await fetchWithTimeout(`${API_BASE}/trends`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();

        // Issue #4: Validate required fields
        if (!data.category_stats || typeof data.category_stats !== 'object') {
            console.warn('Invalid category_stats from API, using empty object');
            data.category_stats = {};
        }
        if (typeof data.total_experiments !== 'number') {
            data.total_experiments = 0;
        }
        if (typeof data.avg_score !== 'number') {
            data.avg_score = 0;
        }

        updateStatsPanel(data);
        updateCategoryBreakdown(data.category_stats);
        updateApiHealth('trends', true);
        return data;
    } catch (error) {
        console.error('Error fetching trends:', error);
        updateApiHealth('trends', false);
        return null;
    }
}

/**
 * Fetch latest results from the backend
 * Issue #2: Uses fetchWithTimeout
 * Issue #4: Validates required fields before using
 * Issue #5: Updates health status
 */
async function fetchResults() {
    try {
        const response = await fetchWithTimeout(`${API_BASE}/results?limit=20`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();

        // Issue #4: Validate results array
        if (!Array.isArray(data.results)) {
            console.warn('Invalid results from API, using empty array');
            data.results = [];
        }

        updateResultsTable(data.results);
        updateApiHealth('results', true);
        return data;
    } catch (error) {
        console.error('Error fetching results:', error);
        updateApiHealth('results', false);
        return null;
    }
}

/**
 * Fetch configuration from the backend
 * Issue #2: Uses fetchWithTimeout
 * Issue #4: Validates required fields before using
 * Issue #5: Updates health status
 */
async function fetchConfig() {
    try {
        const response = await fetchWithTimeout(`${API_BASE}/config`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();

        // Issue #4: Validate autonomy_level field
        if (typeof data.autonomy_level !== 'string') {
            console.warn('Invalid autonomy_level from API, using default');
            data.autonomy_level = 'semi';
        }

        updateConfigDisplay(data);
        updateApiHealth('config', true);
        return data;
    } catch (error) {
        console.error('Error fetching config:', error);
        updateApiHealth('config', false);
        return null;
    }
}

/**
 * Fetch scheduler status from the backend
 * Issue #2: Uses fetchWithTimeout
 * Issue #4: Validates required fields before using
 * Issue #5: Updates health status
 */
async function fetchScheduler() {
    try {
        const response = await fetchWithTimeout(`${API_BASE}/scheduler`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();

        // Issue #4: Validate required fields
        if (typeof data.enabled !== 'boolean') {
            console.warn('Invalid scheduler data from API');
            data.enabled = false;
        }
        if (typeof data.total_runtime !== 'number') {
            data.total_runtime = 0;
        }
        if (typeof data.mode !== 'string') {
            data.mode = '--';
        }

        updateSchedulerPanel(data);
        updateApiHealth('scheduler', true);
        return data;
    } catch (error) {
        console.error('Error fetching scheduler:', error);
        updateApiHealth('scheduler', false);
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
 * Update the scheduler panel with scheduler status data
 */
function updateSchedulerPanel(data) {
    // Update scheduler status
    const statusElement = document.getElementById('scheduler-status');
    if (statusElement) {
        statusElement.textContent = data.enabled ? 'active' : 'inactive';
    }

    // Update scheduler mode
    const modeElement = document.getElementById('scheduler-mode');
    if (modeElement) {
        modeElement.textContent = data.mode || '--';
    }

    // Update next run time
    const nextRunElement = document.getElementById('next-run-time');
    if (nextRunElement) {
        if (data.next_job_time) {
            try {
                const nextRunDate = new Date(data.next_job_time);
                nextRunElement.textContent = nextRunDate.toLocaleTimeString();
            } catch (error) {
                nextRunElement.textContent = '--:--:--';
            }
        } else {
            nextRunElement.textContent = '--:--:--';
        }
    }

    // Update runtime (convert seconds to hours and minutes)
    const runtimeElement = document.getElementById('runtime');
    if (runtimeElement) {
        const totalSeconds = data.total_runtime || 0;
        const hours = Math.floor(totalSeconds / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        runtimeElement.textContent = `${hours}h ${minutes}m`;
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
                <div class="category-count">${formatNumber(count)}</div>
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

/**
 * Minor improvement: Format numbers with comma separators for readability
 */
function formatNumber(num) {
    return Math.floor(num).toLocaleString();
}

// ============================================================================
// Polling Loop
// ============================================================================

/**
 * Perform a complete refresh cycle
 * Issue #3: Prevents race conditions by tracking in-flight requests
 * Issue #6: Prevents request deduplication (handled by isRefreshing flag)
 */
async function refreshDashboard() {
    if (isRefreshing) {
        return; // Skip if refresh is already in progress
    }

    isRefreshing = true;
    try {
        // Fetch all data in parallel
        await Promise.all([
            fetchTrends(),
            fetchResults(),
            fetchConfig(),
            fetchScheduler()
        ]);
    } finally {
        isRefreshing = false;
    }
}

// ============================================================================
// Initialization
// ============================================================================

/**
 * Initialize the dashboard on page load
 */
function initializeDashboard() {
    // Attempt WebSocket connection first
    initWebSocket();

    // Perform initial load via polling
    refreshDashboard();

    // Set up polling interval as fallback
    // WebSocket will push updates when available, polling provides fallback
    setInterval(refreshDashboard, REFRESH_INTERVAL);
}

// Wait for DOM to be ready before initializing
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeDashboard);
} else {
    // DOM is already loaded
    initializeDashboard();
}
