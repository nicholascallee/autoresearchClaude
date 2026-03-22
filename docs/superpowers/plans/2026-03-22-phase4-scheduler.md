# Phase 4: Overnight Scheduler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable the autonomous research agent to run continuously overnight or over weekends with scheduled task execution, progress monitoring, and graceful shutdown.

**Architecture:**
- APScheduler for background task scheduling
- Configuration system for schedule definition (when to start/stop, pause intervals)
- Dashboard integration to display next scheduled run, total runtime, pause status
- Graceful shutdown on schedule or manual stop
- Session persistence (save/restore agent state across runs)
- Email/Slack notifications on completion (optional Phase 5)

**Tech Stack:** APScheduler, configuration YAML, session persistence JSON

---

### Task 1: APScheduler Integration

**Files:**
- Modify: `research.py` (add scheduler initialization)
- Create: `scheduler.py` (new scheduler management module)
- Modify: `config.yaml` (add scheduler section)

- [ ] **Step 1: Install APScheduler**

Run: `pip install apscheduler>=3.10.0`
Expected: apscheduler installed, importable

- [ ] **Step 2: Create scheduler.py module**

Create `scheduler.py` with:
```python
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, time
import yaml
import json

class ResearchScheduler:
    def __init__(self, config_path='config.yaml'):
        self.scheduler = BackgroundScheduler()
        self.config = self.load_config(config_path)
        self.is_paused = False
        self.total_runtime = 0
        self.start_time = None

    def load_config(self, config_path):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config.get('scheduler', {})

    def get_schedule_info(self):
        """Return current schedule information for dashboard."""
        return {
            'enabled': self.scheduler.running,
            'is_paused': self.is_paused,
            'total_runtime': self.total_runtime,
            'next_run_time': str(self.scheduler.get_jobs()[0].next_run_time) if self.scheduler.get_jobs() else None,
            'current_time': datetime.now().isoformat(),
            'jobs_count': len(self.scheduler.get_jobs())
        }

    def start(self):
        """Start the background scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            self.start_time = datetime.now()

    def pause(self):
        """Pause research tasks."""
        self.is_paused = True

    def resume(self):
        """Resume research tasks."""
        self.is_paused = False

    def stop(self):
        """Stop the scheduler gracefully."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
```

- [ ] **Step 3: Add scheduler configuration to config.yaml**

Add to config.yaml:
```yaml
scheduler:
  enabled: false
  mode: "daily"  # daily, hourly, continuous
  start_time: "22:00"  # 10 PM
  end_time: "06:00"    # 6 AM
  pause_interval: 300  # seconds between tasks
  max_duration: 28800  # 8 hours max
  notification:
    enabled: false
    type: "email"  # email, slack
    recipient: "user@example.com"
```

- [ ] **Step 4: Integrate scheduler into research.py**

Modify research.py main():
```python
from scheduler import ResearchScheduler

def main():
    # Load scheduler
    scheduler = ResearchScheduler()

    # Load autonomy level
    autonomy_level = config.get('autonomy', {}).get('level', 'semi')

    # Check if scheduler enabled
    if scheduler.config.get('enabled', False):
        print(f"[SCHEDULER] Starting research scheduler in {scheduler.config.get('mode')} mode")
        scheduler.start()

        # Schedule research tasks based on mode
        if scheduler.config.get('mode') == 'continuous':
            scheduler.scheduler.add_job(run_task_cycle, 'interval', seconds=30)
        elif scheduler.config.get('mode') == 'daily':
            start_time = time(*map(int, scheduler.config.get('start_time', '22:00').split(':')))
            end_time = time(*map(int, scheduler.config.get('end_time', '06:00').split(':')))
            scheduler.scheduler.add_job(run_task_cycle, 'cron', hour='22-23,0-5')

        # Keep scheduler running
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("[SCHEDULER] Graceful shutdown...")
            scheduler.stop()
    else:
        # Original single-run behavior
        run_task_cycle()

def run_task_cycle():
    """Single cycle of the research loop."""
    # Original research.py main loop logic here
    pass
```

- [ ] **Step 5: Test scheduler initialization**

Run: `python -c "from scheduler import ResearchScheduler; s = ResearchScheduler(); print('Scheduler OK')"`
Expected: "Scheduler OK" prints

- [ ] **Step 6: Test scheduler with continuous mode (short duration)**

Enable in config.yaml:
```yaml
scheduler:
  enabled: true
  mode: "continuous"
```

Run: `python research.py` (with timeout, e.g., `timeout 30s python research.py`)
Expected: Scheduler starts, runs tasks, gracefully shuts down after 30 seconds

- [ ] **Step 7: Commit**

```bash
git add scheduler.py research.py config.yaml
git commit -m "feat: add APScheduler integration for scheduled research"
```

---

### Task 2: Dashboard Scheduler Status Endpoint

**Files:**
- Modify: `dashboard.py` (add scheduler status endpoint)
- Modify: `dashboard/app.js` (fetch and display scheduler status)

- [ ] **Step 1: Add /api/scheduler endpoint to dashboard.py**

```python
@app.route('/api/scheduler', methods=['GET'])
def api_scheduler():
    """Return current scheduler status."""
    from scheduler import ResearchScheduler
    scheduler = ResearchScheduler()
    return jsonify(scheduler.get_schedule_info())
```

- [ ] **Step 2: Test endpoint**

Run: `python dashboard.py &`
Run: `curl http://localhost:5000/api/scheduler`
Expected: JSON response with scheduler status, next run time, etc.

- [ ] **Step 3: Update dashboard frontend**

Add new section to dashboard/index.html after stats panel:
```html
<section class="scheduler-panel">
    <h2>Scheduler Status</h2>
    <div id="scheduler-info">
        <div class="scheduler-item">
            <label>Status</label>
            <span id="scheduler-status">offline</span>
        </div>
        <div class="scheduler-item">
            <label>Next Run</label>
            <span id="next-run-time">--</span>
        </div>
        <div class="scheduler-item">
            <label>Runtime</label>
            <span id="runtime">0h 0m</span>
        </div>
    </div>
</div>
```

- [ ] **Step 4: Add scheduler fetch to app.js**

```javascript
async function fetchScheduler() {
    try {
        const response = await fetchWithTimeout(`${API_BASE}/scheduler`);
        if (!response.ok) throw new Error(`API error: ${response.status}`);
        const data = await response.json();
        updateSchedulerPanel(data);
    } catch (error) {
        console.error('Error fetching scheduler:', error);
    }
}

function updateSchedulerPanel(data) {
    document.getElementById('scheduler-status').textContent = data.enabled ? 'active' : 'inactive';
    document.getElementById('next-run-time').textContent = data.next_run_time || '--:--';
    const hours = Math.floor(data.total_runtime / 3600);
    const minutes = Math.floor((data.total_runtime % 3600) / 60);
    document.getElementById('runtime').textContent = `${hours}h ${minutes}m`;
}
```

- [ ] **Step 5: Add scheduler to polling refresh cycle**

Update the main polling loop in app.js:
```javascript
async function refreshDashboard() {
    if (isRefreshing) return;
    isRefreshing = true;
    try {
        await Promise.all([
            fetchTrends(),
            fetchResults(),
            fetchConfig(),
            fetchScheduler()  // Add this line
        ]);
    } finally {
        isRefreshing = false;
    }
}
```

- [ ] **Step 6: Add scheduler styling to style.css**

```css
.scheduler-panel {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 2rem;
    margin-bottom: 3rem;
}

#scheduler-info {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1.5rem;
}

.scheduler-item {
    padding: 1rem;
    border: 1px solid #30363d;
    border-radius: 6px;
}

.scheduler-item label {
    display: block;
    font-size: 0.875rem;
    color: #8b949e;
    margin-bottom: 0.5rem;
}

.scheduler-item span {
    font-size: 1.5rem;
    font-weight: 600;
    color: #58a6ff;
}
```

- [ ] **Step 7: Test scheduler status display**

Start dashboard: `python dashboard.py`
Open: `http://localhost:5000`
Check: Scheduler panel displays "inactive" (no scheduler running)
Check: Next Run shows "--"
Check: Runtime shows "0h 0m"

- [ ] **Step 8: Commit**

```bash
git add dashboard.py dashboard/index.html dashboard/app.js dashboard/style.css
git commit -m "feat: add scheduler status endpoint and dashboard panel"
```

---

### Task 3: Graceful Shutdown & Session Persistence

**Files:**
- Modify: `scheduler.py` (add session save/restore)
- Modify: `research.py` (integrate session management)
- Create: `session.py` (new session management module)

- [ ] **Step 1: Create session.py**

```python
import json
from datetime import datetime
from pathlib import Path

class SessionManager:
    def __init__(self, session_file='session.json'):
        self.session_file = session_file
        self.session = self.load_session()

    def load_session(self):
        """Load previous session state."""
        if Path(self.session_file).exists():
            with open(self.session_file, 'r') as f:
                return json.load(f)
        return {
            'started_at': datetime.now().isoformat(),
            'tasks_completed': 0,
            'total_runtime': 0,
            'paused_at': None
        }

    def save_session(self):
        """Save current session state."""
        self.session['last_saved'] = datetime.now().isoformat()
        with open(self.session_file, 'w') as f:
            json.dump(self.session, f, indent=2)

    def get_runtime(self):
        """Get total runtime since session start."""
        start = datetime.fromisoformat(self.session['started_at'])
        return (datetime.now() - start).total_seconds()
```

- [ ] **Step 2: Integrate session manager into research.py**

Modify run_task_cycle():
```python
from session import SessionManager

session = SessionManager()

def run_task_cycle():
    """Single cycle of research loop."""
    try:
        # Generate, execute, evaluate task
        # ... existing code ...

        # Update session
        session.session['tasks_completed'] += 1
        session.session['total_runtime'] = session.get_runtime()
        session.save_session()

    except KeyboardInterrupt:
        print("[SESSION] Saving session before exit...")
        session.save_session()
        raise
```

- [ ] **Step 3: Test session persistence**

Run: `python research.py` (Ctrl+C after 5 seconds)
Check: session.json created with tasks_completed > 0
Run: `python research.py` again
Check: Session loads and tasks_completed continues from previous count

- [ ] **Step 4: Add graceful shutdown signal handling**

Add to research.py:
```python
import signal

def handle_shutdown(signum, frame):
    """Handle SIGTERM/SIGINT for graceful shutdown."""
    print(f"\n[SHUTDOWN] Received signal {signum}")
    print("[SHUTDOWN] Saving state...")
    session.save_session()
    if scheduler.scheduler.running:
        scheduler.stop()
    print("[SHUTDOWN] Complete. Exiting.")
    sys.exit(0)

# Register signal handlers
signal.signal(signal.SIGTERM, handle_shutdown)
signal.signal(signal.SIGINT, handle_shutdown)
```

- [ ] **Step 5: Test graceful shutdown**

Run: `python research.py`
Send: `kill -TERM <pid>` (or Ctrl+C)
Check: "Saving state" message appears
Check: session.json updated with latest stats
Check: Process exits cleanly

- [ ] **Step 6: Commit**

```bash
git add session.py research.py
git commit -m "feat: add session persistence and graceful shutdown"
```

---

### Task 4: Documentation - Overnight Scheduler Setup

**Files:**
- Create: `SCHEDULER.md` (user guide for overnight runs)

- [ ] **Step 1: Write SCHEDULER.md documentation**

```markdown
# Overnight Scheduler Setup Guide

## Overview

The autoresearch agent can run continuously overnight or over weekends using APScheduler. This guide covers setup, configuration, and monitoring.

## Quick Start

### 1. Enable Scheduler

Edit `config.yaml`:
```yaml
scheduler:
  enabled: true
  mode: "daily"
  start_time: "22:00"  # 10 PM
  end_time: "06:00"    # 6 AM
  max_duration: 28800  # 8 hours max
```

### 2. Start the Agent

```bash
python research.py
```

The scheduler will:
- Start research tasks at 22:00 (10 PM)
- Run continuously until 06:00 (6 AM)
- Stop automatically at end time
- Save session state regularly

### 3. Monitor via Dashboard

Open `http://localhost:5000` to see:
- Scheduler Status (active/inactive)
- Next Scheduled Run Time
- Total Runtime Since Start
- Current Experiment Results

## Configuration Options

### Scheduler Modes

**continuous** - Runs tasks as fast as possible
```yaml
mode: "continuous"
```

**hourly** - Runs once per hour
```yaml
mode: "hourly"
interval: 3600  # seconds
```

**daily** - Runs during specified time window
```yaml
mode: "daily"
start_time: "22:00"
end_time: "06:00"
```

**weekly** - Runs on specific days
```yaml
mode: "weekly"
days: [4, 5, 6]  # Thursday-Saturday
start_time: "20:00"
end_time: "08:00"
```

### Runtime Limits

Prevent runaway processes:
```yaml
max_duration: 28800  # 8 hours (28800 seconds)
max_tasks: 100      # Stop after 100 tasks
```

## Session Management

The agent saves session state in `session.json`:
```json
{
  "started_at": "2026-03-22T22:00:00",
  "tasks_completed": 245,
  "total_runtime": 28500,
  "last_saved": "2026-03-23T06:00:00"
}
```

**Graceful Shutdown:**
- Press Ctrl+C to stop cleanly
- Agent saves state before exiting
- Can resume from saved state

## Troubleshooting

### Scheduler won't start
- Check: `enabled: true` in config.yaml
- Check: APScheduler installed: `pip list | grep apscheduler`

### Agent stops unexpectedly
- Check: `max_duration` setting (may be too low)
- Check: System logs for errors
- Check: Disk space available

### Session not saved
- Check: File permissions on session.json
- Check: Disk space available

## Best Practices

1. **Test locally first**
   ```bash
   # Test with 1-minute duration
   max_duration: 60
   python research.py
   ```

2. **Monitor overnight runs**
   - Dashboard shows real-time status
   - Results saved to results.json
   - Session state saved every task

3. **Set reasonable limits**
   - max_duration: 8-12 hours typical
   - max_tasks: 100-500 typical
   - pause_interval: 5-10 seconds typical

4. **Archive results regularly**
   - Copy results.json before new run
   - Keep session.json for recovery
   - Review results daily
```

- [ ] **Step 2: Test documentation is clear**

Read through: Does setup make sense to a new user?
Does configuration section cover all modes?
Does troubleshooting help diagnose issues?

- [ ] **Step 3: Commit**

```bash
git add SCHEDULER.md
git commit -m "docs: add overnight scheduler setup guide"
```

---

## Success Criteria

- [ ] APScheduler integrated and running
- [ ] Scheduler modes work (continuous, daily, hourly, weekly)
- [ ] Dashboard shows scheduler status and next run time
- [ ] Session state persists across runs
- [ ] Graceful shutdown saves state
- [ ] Signal handling (SIGTERM, SIGINT) works
- [ ] Documentation clear and comprehensive
- [ ] Git history shows 4 clean commits with meaningful messages

