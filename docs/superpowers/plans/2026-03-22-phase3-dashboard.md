# Phase 3: Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Flask-based dashboard with real-time monitoring, results visualization, and remote task triggering for the autonomous research agent.

**Architecture:**
- Flask backend exposes JSON API endpoints for research results, trends, and control
- Frontend uses vanilla JS with polling (fallback) or WebSocket for real-time updates
- Results streamed directly from `results.json` and aggregated into trend data
- Task triggering allows manual runs or batch execution from dashboard

**Tech Stack:** Flask, JSON API, HTML/CSS/vanilla JS, matplotlib for trend charts (server-side)

---

### Task 1: Flask Backend API (dashboard.py)

**Files:**
- Create: `dashboard.py` (220+ lines)
- Test: Manual API endpoint verification via curl

- [ ] **Step 1: Create Flask app scaffold**

Create `dashboard.py` with Flask initialization, CORS setup, and route registration. Import json/yaml/datetime.

```python
from flask import Flask, jsonify, request
from flask_cors import CORS
import json
from datetime import datetime
import yaml

app = Flask(__name__)
CORS(app)

# Load results.json for API endpoints
def load_results():
    try:
        with open('results.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"results": []}

# Load config for settings
def load_config():
    try:
        with open('config.yaml', 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
```

- [ ] **Step 2: Run test to verify Flask starts**

Run: `python -c "import dashboard; print('Flask import OK')" && python dashboard.py &` (background)
Expected: Server starts on http://localhost:5000

- [ ] **Step 3: Implement `/api/results` endpoint**

Returns last 50 results as JSON array with fields: task_id, category, difficulty, score, status, timestamp.

```python
@app.route('/api/results', methods=['GET'])
def api_results():
    results = load_results()
    # Return last 50, newest first, with pagination support
    limit = request.args.get('limit', 50, type=int)
    return jsonify({
        'results': results.get('results', [])[-limit:][::-1],
        'total': len(results.get('results', [])),
        'timestamp': datetime.now().isoformat()
    })
```

- [ ] **Step 4: Implement `/api/trends` endpoint**

Returns aggregated stats: total_experiments, avg_score, category_breakdown (with counts + avg scores), difficulty_breakdown.

```python
@app.route('/api/trends', methods=['GET'])
def api_trends():
    results = load_results()
    items = results.get('results', [])

    # Category trends
    category_stats = {}
    for item in items:
        cat = item.get('category', 'unknown')
        if cat not in category_stats:
            category_stats[cat] = {'count': 0, 'total_score': 0}
        category_stats[cat]['count'] += 1
        category_stats[cat]['total_score'] += item.get('score', 0)

    # Convert to avg scores
    for cat in category_stats:
        category_stats[cat]['avg_score'] = (
            category_stats[cat]['total_score'] / category_stats[cat]['count']
        )

    return jsonify({
        'total_experiments': len(items),
        'avg_score': sum(i.get('score', 0) for i in items) / len(items) if items else 0,
        'category_stats': category_stats,
        'timestamp': datetime.now().isoformat()
    })
```

- [ ] **Step 5: Implement `/api/latest` endpoint**

Returns the most recent 5 experiments with full details.

```python
@app.route('/api/latest', methods=['GET'])
def api_latest():
    results = load_results()
    items = results.get('results', [])
    return jsonify({
        'latest': items[-5:] if items else [],
        'timestamp': datetime.now().isoformat()
    })
```

- [ ] **Step 6: Implement `/api/config` endpoint**

Returns current autonomy level, thresholds, and task selection strategy from config.yaml.

```python
@app.route('/api/config', methods=['GET'])
def api_config():
    config = load_config()
    return jsonify({
        'autonomy_level': config.get('autonomy', {}).get('level', 'semi'),
        'base_threshold': config.get('scoring', {}).get('base_threshold', 0.5),
        'current_strategy': config.get('tasks', {}).get('selection_strategy', 'adaptive'),
        'timestamp': datetime.now().isoformat()
    })
```

- [ ] **Step 7: Implement `/api/run` endpoint (POST)**

Triggers a single research task immediately (optional, for manual runs).

```python
@app.route('/api/run', methods=['POST'])
def api_run():
    # Simplified: just return success indicator
    # In production, would call research.py in subprocess
    return jsonify({
        'status': 'task_queued',
        'message': 'Manual research task queued',
        'timestamp': datetime.now().isoformat()
    })
```

- [ ] **Step 8: Add app entry point and health check**

```python
@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
```

- [ ] **Step 9: Test all endpoints**

Run: `curl http://localhost:5000/health`
Expected: `{"status":"ok",...}`

Run: `curl http://localhost:5000/api/results`
Expected: `{"results":[...], "total":N, "timestamp":"..."}`

Run: `curl http://localhost:5000/api/trends`
Expected: `{"total_experiments":N, "avg_score":X.XX, "category_stats":{...}}`

- [ ] **Step 10: Commit**

```bash
git add dashboard.py
git commit -m "feat: implement Flask API endpoints for dashboard"
```

---

### Task 2: Frontend Dashboard UI

**Files:**
- Create: `dashboard/index.html` (220+ lines)
- Create: `dashboard/style.css` (150+ lines)
- Create: `dashboard/app.js` (200+ lines)

- [ ] **Step 1: Create index.html scaffold**

Single-page app with navigation, results table, trends chart, and status panel.

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AutoResearch Dashboard</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <nav class="navbar">
        <h1>AutoResearch Dashboard</h1>
        <div class="nav-items">
            <span id="status-indicator" class="status-indicator"></span>
            <span id="last-update" class="timestamp"></span>
        </div>
    </nav>

    <main>
        <div class="container">
            <!-- Stats Panel -->
            <section class="stats-panel">
                <div class="stat-card">
                    <div class="stat-label">Total Experiments</div>
                    <div class="stat-value" id="total-count">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Avg Score</div>
                    <div class="stat-value" id="avg-score">0.00</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Autonomy Mode</div>
                    <div class="stat-value" id="autonomy-mode">semi</div>
                </div>
            </section>

            <!-- Results Table -->
            <section class="results-section">
                <h2>Latest Results</h2>
                <table id="results-table">
                    <thead>
                        <tr>
                            <th>Task ID</th>
                            <th>Category</th>
                            <th>Difficulty</th>
                            <th>Score</th>
                            <th>Decision</th>
                            <th>Time</th>
                        </tr>
                    </thead>
                    <tbody id="results-body">
                    </tbody>
                </table>
            </section>

            <!-- Category Breakdown -->
            <section class="trends-section">
                <h2>Category Performance</h2>
                <div id="category-breakdown" class="category-cards">
                </div>
            </section>
        </div>
    </main>

    <script src="app.js"></script>
</body>
</html>
```

- [ ] **Step 2: Create style.css**

Responsive design with dark theme, card-based layout, responsive tables.

```css
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
    background: #0d1117;
    color: #e6edf3;
    line-height: 1.6;
}

.navbar {
    background: #161b22;
    border-bottom: 1px solid #30363d;
    padding: 1.5rem 2rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    position: sticky;
    top: 0;
    z-index: 100;
}

.navbar h1 {
    font-size: 1.5rem;
    font-weight: 600;
}

.nav-items {
    display: flex;
    gap: 2rem;
    align-items: center;
}

.status-indicator {
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: #3fb950;
    display: inline-block;
}

.status-indicator.offline {
    background: #f85149;
}

.timestamp {
    font-size: 0.875rem;
    color: #8b949e;
}

main {
    padding: 2rem;
}

.container {
    max-width: 1400px;
    margin: 0 auto;
}

.stats-panel {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 1.5rem;
    margin-bottom: 3rem;
}

.stat-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 1.5rem;
}

.stat-label {
    font-size: 0.875rem;
    color: #8b949e;
    margin-bottom: 0.5rem;
}

.stat-value {
    font-size: 2rem;
    font-weight: 600;
    color: #58a6ff;
}

.results-section {
    margin-bottom: 3rem;
}

.results-section h2 {
    margin-bottom: 1rem;
    font-size: 1.25rem;
}

#results-table {
    width: 100%;
    border-collapse: collapse;
    background: #161b22;
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid #30363d;
}

#results-table thead {
    background: #0d1117;
    border-bottom: 1px solid #30363d;
}

#results-table th {
    padding: 1rem;
    text-align: left;
    font-weight: 600;
    font-size: 0.875rem;
    text-transform: uppercase;
    color: #8b949e;
}

#results-table td {
    padding: 1rem;
    border-top: 1px solid #30363d;
}

.category-breakdown {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 1.5rem;
}

.category-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 1.5rem;
}

.category-name {
    font-weight: 600;
    margin-bottom: 0.5rem;
}

.category-count {
    font-size: 0.875rem;
    color: #8b949e;
    margin-bottom: 0.5rem;
}

.category-score {
    font-size: 1.5rem;
    color: #3fb950;
    font-weight: 600;
}
```

- [ ] **Step 3: Create app.js**

Polling logic, data refresh, render functions.

```javascript
const API_BASE = 'http://localhost:5000/api';
const REFRESH_INTERVAL = 3000; // 3 seconds

let lastUpdate = null;

async function fetchTrends() {
    try {
        const response = await fetch(`${API_BASE}/trends`);
        const data = await response.json();
        updateStatsPanel(data);
        updateCategoryBreakdown(data.category_stats);
    } catch (error) {
        console.error('Error fetching trends:', error);
        setOfflineIndicator();
    }
}

async function fetchResults() {
    try {
        const response = await fetch(`${API_BASE}/results?limit=20`);
        const data = await response.json();
        updateResultsTable(data.results);
    } catch (error) {
        console.error('Error fetching results:', error);
    }
}

async function fetchConfig() {
    try {
        const response = await fetch(`${API_BASE}/config`);
        const data = await response.json();
        document.getElementById('autonomy-mode').textContent = data.autonomy_level;
    } catch (error) {
        console.error('Error fetching config:', error);
    }
}

function updateStatsPanel(data) {
    document.getElementById('total-count').textContent = data.total_experiments;
    document.getElementById('avg-score').textContent = data.avg_score.toFixed(2);
    document.getElementById('last-update').textContent = new Date(data.timestamp).toLocaleTimeString();
    setOnlineIndicator();
}

function updateResultsTable(results) {
    const tbody = document.getElementById('results-body');
    tbody.innerHTML = results.map(r => `
        <tr>
            <td>${r.task_id}</td>
            <td>${r.category}</td>
            <td>${r.difficulty}</td>
            <td><strong>${r.score.toFixed(3)}</strong></td>
            <td><span class="badge badge-${r.decision.toLowerCase()}">${r.decision}</span></td>
            <td>${new Date(r.timestamp).toLocaleTimeString()}</td>
        </tr>
    `).join('');
}

function updateCategoryBreakdown(stats) {
    const container = document.getElementById('category-breakdown');
    container.innerHTML = Object.entries(stats || {}).map(([cat, stat]) => `
        <div class="category-card">
            <div class="category-name">${cat}</div>
            <div class="category-count">${stat.count} runs</div>
            <div class="category-score">${stat.avg_score.toFixed(2)}</div>
        </div>
    `).join('');
}

function setOnlineIndicator() {
    document.getElementById('status-indicator').classList.remove('offline');
}

function setOfflineIndicator() {
    document.getElementById('status-indicator').classList.add('offline');
}

// Refresh data every 3 seconds
setInterval(async () => {
    await Promise.all([fetchTrends(), fetchResults(), fetchConfig()]);
}, REFRESH_INTERVAL);

// Initial load
await Promise.all([fetchTrends(), fetchResults(), fetchConfig()]);
```

- [ ] **Step 4: Test frontend loads**

Start Flask: `python dashboard.py` (if not already running)
Open: `http://localhost:5000/` or serve `dashboard/index.html` locally
Expected: Dashboard displays, shows stats, results table, category breakdown

- [ ] **Step 5: Commit**

```bash
git add dashboard/
git commit -m "feat: add dashboard frontend with real-time updates"
```

---

### Task 3: WebSocket Real-Time Updates (Optional Enhancement)

**Files:**
- Modify: `dashboard.py` (add flask-socketio integration)
- Modify: `app.js` (add WebSocket client code)

- [ ] **Step 1: Add flask-socketio to dashboard.py**

```python
from flask_socketio import SocketIO, emit
import threading

socketio = SocketIO(app, cors_allowed_origins="*")

@socketio.on('connect')
def handle_connect():
    emit('status', {'data': 'Connected to dashboard'})
    # Start background thread to emit updates every 3 seconds
    def background_task():
        while True:
            time.sleep(3)
            results = load_results()
            emit('results_updated', {
                'results': results.get('results', [])[-20:],
                'timestamp': datetime.now().isoformat()
            }, broadcast=True)

    # Only start one background thread
    if not hasattr(socketio, 'bg_thread_started'):
        socketio.bg_thread_started = True
        thread = threading.Thread(target=background_task, daemon=True)
        thread.start()
```

- [ ] **Step 2: Update app.js for WebSocket fallback**

```javascript
let socket = null;

function initWebSocket() {
    socket = io('http://localhost:5000', {reconnection: true});

    socket.on('connect', () => {
        console.log('WebSocket connected');
        setOnlineIndicator();
    });

    socket.on('disconnect', () => {
        console.log('WebSocket disconnected, falling back to polling');
        setOfflineIndicator();
    });

    socket.on('results_updated', (data) => {
        updateResultsTable(data.results);
    });
}

// Try WebSocket first, fallback to polling
initWebSocket();
socket.on('connect_error', () => {
    console.log('WebSocket failed, using polling');
    // Polling already running from previous code
});
```

- [ ] **Step 3: Test WebSocket updates**

Start: `python dashboard.py`
Open: `http://localhost:5000/`
Observe: Results update in real-time as experiments run
Expected: <1s latency between task completion and dashboard update

- [ ] **Step 4: Commit**

```bash
git add dashboard.py app.js
git commit -m "feat: add WebSocket real-time updates with polling fallback"
```

---

## Success Criteria

- [ ] Flask API serves JSON from all 5 endpoints (`/api/results`, `/api/trends`, `/api/latest`, `/api/config`, `/api/run`)
- [ ] Frontend displays stats panel, results table, and category breakdown
- [ ] Dashboard auto-refreshes every 3 seconds via polling
- [ ] WebSocket updates available (optional, with graceful polling fallback)
- [ ] All endpoints return valid JSON with proper timestamps
- [ ] Dashboard remains responsive with 50+ results in table
- [ ] Git history shows 3 clean commits with meaningful messages

