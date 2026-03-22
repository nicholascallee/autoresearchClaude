# Overnight Scheduler Setup Guide

Comprehensive guide to setting up and running autonomous research experiments on a schedule. This feature allows you to run extended research sessions overnight, over weekends, or on a recurring schedule without manual intervention.

## Overview

The overnight scheduler enables you to:

- **Run research overnight**: Start experiments at 10 PM, stop at 6 AM, wake up to results
- **Schedule recurring tasks**: Run hourly checks, daily batches, or weekly marathons
- **Monitor progress**: Dashboard displays real-time status, metrics, and runtime
- **Graceful shutdown**: Stop safely with Ctrl+C, resume from saved state
- **Autonomous learning**: Agent applies modifications, trains models, evaluates results automatically

### What You Get

When you schedule an overnight run, the agent will:

1. Generate research tasks based on your configuration
2. Execute each task (training, evaluation, analysis)
3. Score and evaluate results automatically
4. Apply modifications if confidence is high enough
5. Log all results to `results.json` and `results.tsv`
6. Save session state so you can resume if interrupted
7. Display progress on the dashboard in real-time

### Prerequisites

Before you start:

- **APScheduler installed**: Required for scheduling. Included in `uv sync`
- **config.yaml accessible**: Must be in project root or accessible path
- **Session directory writable**: For saving `session.json` and results
- **8-16 GB RAM**: Typical for training runs (depends on model size)
- **NVIDIA GPU recommended**: For faster training (CPU runs supported but slower)

---

## Quick Start (3 Steps)

### Step 1: Enable Scheduler in config.yaml

Edit `config.yaml` and find the `scheduler` section:

```yaml
scheduler:
  enabled: true
  mode: continuous
  start_time: "22:00"
  end_time: "06:00"
  pause_interval: 300
  max_duration: 28800
  notification: null
```

Change `enabled: false` to `enabled: true`.

### Step 2: Set Your Time Window

Modify the time settings for your desired schedule:

```yaml
scheduler:
  enabled: true
  mode: daily              # Run once per day
  start_time: "22:00"      # 10 PM (24-hour format)
  end_time: "06:00"        # 6 AM
  max_duration: 28800      # 8 hours in seconds
```

### Step 3: Run the Research Loop

```bash
# Start the scheduled research
uv run research.py

# The scheduler will start automatically if enabled in config.yaml
# Watch the dashboard: http://localhost:5000
```

That's it! The agent will run according to your schedule.

---

## Configuration Options

### Scheduler Modes

The scheduler supports four execution modes:

#### **Continuous Mode**
Run tasks back-to-back as fast as possible, with a pause interval between each.

```yaml
scheduler:
  enabled: true
  mode: continuous
  pause_interval: 300      # 5 minutes between tasks
  max_duration: 28800      # Stop after 8 hours
```

**Use case**: Testing, rapid iteration, continuous learning loops

**Expected behavior**:
- Task 1 runs (5 min)
- Pause 5 min
- Task 2 runs (5 min)
- Pause 5 min
- ... repeats until max_duration reached

#### **Hourly Mode**
Run one task exactly once per hour.

```yaml
scheduler:
  enabled: true
  mode: hourly
  max_duration: 86400      # Run for 24 hours
```

**Use case**: Check-ins throughout the day, gradual data collection

**Expected behavior**:
- 1:00 PM: Task runs
- 2:00 PM: Task runs
- 3:00 PM: Task runs
- ... continues until max_duration

#### **Daily Mode**
Run once per day at a specific time.

```yaml
scheduler:
  enabled: true
  mode: daily
  start_time: "22:00"      # Always runs at 10 PM
  max_duration: 86400      # Run for up to 24 hours after starting
```

**Use case**: Nightly batch processing, overnight research

**Expected behavior**:
- First run: 10 PM sharp
- Second run: Next day at 10 PM
- ... continues on schedule

#### **Weekly Mode**
Run on specific days of the week.

```yaml
scheduler:
  enabled: true
  mode: weekly
  start_time: "18:00"      # Friday 6 PM
  days: [4, 5, 6]          # Thursday (4), Friday (5), Saturday (6)
  max_duration: 172800     # 48 hours
```

**Use case**: Weekend marathons, specific day batches

**Expected behavior**:
- Thursday 6 PM: Starts
- Friday 6 PM: Continues
- Saturday 6 PM: Continues
- Sunday 6 PM: Stops (not in days list)

### Time Settings

All times use **24-hour format** (HH:MM):

```yaml
scheduler:
  start_time: "22:00"      # 10 PM
  end_time: "06:00"        # 6 AM
```

Common times:
- `"06:00"` = 6 AM
- `"09:30"` = 9:30 AM
- `"12:00"` = Noon
- `"14:15"` = 2:15 PM
- `"18:00"` = 6 PM
- `"22:00"` = 10 PM
- `"23:59"` = 11:59 PM

### Runtime Limits

#### **max_duration**
Maximum total runtime in seconds.

```yaml
scheduler:
  max_duration: 28800      # 8 hours
```

Common durations:
- `3600` = 1 hour
- `7200` = 2 hours
- `28800` = 8 hours
- `43200` = 12 hours
- `86400` = 24 hours
- `172800` = 48 hours

When max_duration is reached, the scheduler stops gracefully.

#### **pause_interval**
Seconds to wait between tasks (continuous mode only).

```yaml
scheduler:
  pause_interval: 300      # 5 minutes
```

Use cases:
- `60` = 1 minute (minimal wait)
- `300` = 5 minutes (standard)
- `600` = 10 minutes (longer breaks)
- `1800` = 30 minutes (substantial pause)

### Notification Settings

**Phase 5 feature** (currently unused, reserved for future use):

```yaml
scheduler:
  notification: null
  # Future: notification: {type: "email", address: "you@example.com"}
```

---

## Scheduler Modes in Detail

### Example 1: Overnight Research (10 PM - 6 AM)

Run a focused 8-hour overnight research session:

```yaml
autonomy:
  level: full

scheduler:
  enabled: true
  mode: daily
  start_time: "22:00"      # 10 PM every night
  pause_interval: 300      # 5 min between tasks
  max_duration: 28800      # 8 hours (1 task per ~5 min = ~100 tasks)
  notification: null

modifications:
  auto_apply: true
  confidence_threshold: 0.70
  min_results_before_modification: 10
```

**Configuration breakdown**:
- Full autonomy: Agent applies modifications automatically
- Daily trigger: Runs at 10 PM every night
- 8-hour limit: Stops at 6 AM
- 5-min pause: Plenty of time for each experiment
- Auto-apply: Modifications applied when confident (70%+)

**Expected results**:
- ~100 experiments overnight (5 min per task + pause)
- Modifications applied to training code automatically
- Session state saved before shutdown
- Results logged to `results.json`

### Example 2: Hourly Check-In

Monitor progress throughout the business day:

```yaml
scheduler:
  enabled: true
  mode: hourly
  pause_interval: 0        # No pause between tasks
  max_duration: 36000      # 10 hours (9 AM - 7 PM)
  notification: null

logging:
  level: normal
  show_decisions: true
  show_suggestions: true
```

**Configuration breakdown**:
- Hourly triggers: Runs at 1:00, 2:00, 3:00, etc.
- No pause: Start next task immediately
- 10-hour window: Typical 9 AM - 7 PM work day
- Show decisions: Log all KEEP/DISCARD choices

**Expected results**:
- 10 check-in tasks spread across the day
- Dashboard updates every hour
- Detailed logs of agent decisions
- Moderate resource usage (one task per hour)

### Example 3: Weekend Marathon (Friday - Sunday)

Extended research over a long weekend:

```yaml
scheduler:
  enabled: true
  mode: weekly
  start_time: "18:00"      # 6 PM Friday
  days: [4, 5, 6]          # Thu, Fri, Sat
  pause_interval: 600      # 10 minutes between tasks
  max_duration: 259200     # 72 hours (3 days)
  notification: null

autonomy:
  level: full

modifications:
  auto_apply: true
  confidence_threshold: 0.65
  min_results_before_modification: 15
```

**Configuration breakdown**:
- Weekly mode: Only on Thursday, Friday, Saturday
- 6 PM start: Friday evening through Sunday evening
- 72-hour limit: Full long weekend
- 10-min pause: Substantial time per experiment
- Full autonomy: Modifications applied automatically

**Expected results**:
- ~400-500 experiments over weekend (600s per task + pause)
- Significant learning and improvement possible
- Model architecture likely modified several times
- Large dataset of results to analyze Monday morning

### Example 4: Continuous Testing Loop

Rapid iteration for debugging or rapid testing:

```yaml
scheduler:
  enabled: true
  mode: continuous
  pause_interval: 30       # 30 seconds only
  max_duration: 3600       # 1 hour max
  notification: null

modifications:
  auto_apply: false
  confidence_threshold: 0.75

logging:
  level: verbose           # Debug output
  show_decisions: true
```

**Configuration breakdown**:
- Continuous mode: Tasks run back-to-back
- Short pause: 30 seconds between experiments
- 1-hour max: Quick test runs
- No auto-apply: Review modifications before accepting
- Verbose logging: Debug output for troubleshooting

**Expected results**:
- ~6-8 rapid test cycles per hour
- Detailed debug logs for each step
- Quick feedback loop for testing
- Good for validating configuration changes

---

## Monitoring with Dashboard

The dashboard displays real-time scheduler status and research progress.

### Accessing the Dashboard

While the scheduler is running:

```bash
# Open in web browser
http://localhost:5000
```

The dashboard starts automatically with `research.py` and listens on port 5000.

### Dashboard Status Panel

The scheduler status panel shows:

```
STATUS: Running
MODE: daily
NEXT RUN: 2026-03-23 22:00:00
RUNTIME: 7:45 / 8:00
TASKS COMPLETED: 96
```

**Fields explained**:

- **STATUS**: Current state (Running, Paused, Stopped)
- **MODE**: Execution mode (continuous, hourly, daily, weekly)
- **NEXT RUN**: When the next task will execute
- **RUNTIME**: `current_elapsed / max_duration`
- **TASKS COMPLETED**: Total experiments executed

### Results Display

Results are displayed in a sortable table:

| Timestamp | Task ID | Category | Difficulty | Score | Status | Decision |
|-----------|---------|----------|------------|-------|--------|----------|
| 22:05:12 | TASK-001 | TRADING | 5 | 0.82 | COMPLETE | KEEP |
| 22:10:05 | TASK-002 | ANALYSIS | 7 | 0.61 | COMPLETE | DISCARD |
| 22:15:18 | TASK-003 | CODING | 4 | 0.91 | COMPLETE | KEEP |

### Monitoring Tips

- **Check every hour**: Even brief checks give you status confidence
- **Watch the score trend**: Scores should improve over time if learning works
- **Note modification points**: See when agent applies changes (dashboard highlights these)
- **Check for errors**: Red error rows need investigation
- **Monitor GPU usage**: Ensure tasks are utilizing resources fully

---

## Graceful Shutdown

Stop the scheduler safely at any time without losing data.

### Stopping with Keyboard Interrupt

```bash
# Press Ctrl+C in the terminal running research.py
^C

[SCHEDULER] Graceful shutdown initiated...
[SESSION] Session saved
[SCHEDULER] Graceful shutdown complete.
Process terminated.
```

The scheduler will:
1. Finish the current task (if running)
2. Save session state to `session.json`
3. Save results to `results.json`
4. Close the dashboard
5. Exit gracefully

### Stopping with Signal (Linux/Mac)

```bash
# Get the process ID
ps aux | grep research.py

# Send SIGTERM for graceful shutdown
kill -TERM <PID>
```

### What Gets Saved on Shutdown

When you stop the scheduler, these files are automatically saved:

- **session.json**: Current session state (task count, runtime, timestamps)
- **results.json**: All experiment results (append-only)
- **results.tsv**: Tab-separated results (append-only)
- **Database state**: Any agent state modifications

### Resuming After Shutdown

```bash
# Simply run research.py again
uv run research.py

# The scheduler will:
# 1. Load session.json (if it exists)
# 2. Resume from where it stopped
# 3. Show "[SESSION] Resuming from previous session"
```

**Important**: When the scheduler restarts:
- Task counter continues from where it left off
- Results are appended to existing files
- Previous session state is preserved
- No data is lost

---

## Session Management

The session system saves your progress across restarts and crashes.

### What Gets Saved in session.json

```json
{
  "started_at": "2026-03-22T22:00:00+00:00",
  "tasks_completed": 42,
  "total_runtime": 12600.5,
  "paused_at": null,
  "last_saved": "2026-03-22T23:31:45+00:00"
}
```

**Fields**:

- **started_at**: ISO 8601 timestamp when session began
- **tasks_completed**: Total tasks executed in this session
- **total_runtime**: Total seconds elapsed (accounting for pauses)
- **paused_at**: Timestamp when paused (null if running)
- **last_saved**: When the session was last written to disk

### Session File Location

```
project_root/
├── session.json          # Current session state
├── results.json          # All results (appended)
└── results.tsv           # Tab-separated results
```

### Recovery from Crashes

If the process crashes unexpectedly:

```bash
# Session file is already saved (every 30 seconds by default)
# Simply restart the process

uv run research.py

# Check the output:
# [SESSION] Resuming from previous session
# [SCHEDULER] Tasks completed so far: 42
```

The agent will:
1. Load the saved session
2. Resume scheduling from the exact point it stopped
3. Continue with the same results files (append, not overwrite)
4. Preserve all progress

### Manual Session Reset

To start completely fresh (delete all previous progress):

```bash
# Delete the session file
rm session.json

# Next run will create a new session
uv run research.py

# You'll see:
# [SESSION] New session started
```

**Warning**: This deletes session state but NOT results.json or results.tsv.

### Session Across Restarts

The session persists across restarts:

```bash
# Run 1: 8 PM - 10 PM (2 hours)
uv run research.py
# [SESSION] New session started
# ... after 2 hours ...
# Ctrl+C to stop
# [SESSION] Session saved

# Run 2: Next morning 9 AM
uv run research.py
# [SESSION] Resuming from previous session
# Tasks completed: 24
# Total runtime: 7200.0 seconds
```

---

## Troubleshooting

### Scheduler Won't Start

**Problem**: `[SCHEDULER] Scheduler is disabled in config. Skipping start.`

**Solution**: Enable the scheduler in config.yaml:
```yaml
scheduler:
  enabled: true
```

**Problem**: `ImportError: No module named 'apscheduler'`

**Solution**: Install dependencies:
```bash
uv sync
```

### Agent Stops Unexpectedly

**Problem**: Scheduler stops after a few tasks with no error message.

**Solution 1**: Check if max_duration was reached:
```bash
# Look in logs for:
# [SCHEDULER] Max duration exceeded. Stopping.

# Increase max_duration in config.yaml
scheduler:
  max_duration: 57600      # 16 hours instead of 8
```

**Solution 2**: Check for out-of-memory errors:
```bash
# Monitor available memory during run
watch -n 1 'free -h'

# If memory is low, reduce model size in train.py
# or reduce batch size
```

**Solution 3**: Check system logs for crashes:
```bash
# On Linux/Mac:
dmesg | tail -20

# On Windows:
# Check Event Viewer > Windows Logs > System
```

### Session Not Saving

**Problem**: session.json is not being updated, losing progress.

**Solution 1**: Check file permissions:
```bash
# Verify the project directory is writable
ls -ld .

# Should show write permission (w) for user
# If not: chmod u+w .
```

**Solution 2**: Check disk space:
```bash
# Verify at least 1 GB free space
df -h .

# If low on space, clean up old results
rm -f results.json.bak
```

**Solution 3**: Check for errors in logs:
```bash
# Run with verbose logging
logging:
  level: verbose

# Look for IOError messages about file writes
```

### Dashboard Shows No Updates

**Problem**: Dashboard at http://localhost:5000 shows "No results yet"

**Solution 1**: Check that Flask is running:
```bash
# The dashboard should start with research.py
# Look for: [DASHBOARD] Dashboard started on http://localhost:5000

# If you don't see this, Flask may not have started
```

**Solution 2**: Try accessing from localhost (not 127.0.0.1):
```bash
# Open in browser:
http://localhost:5000

# Not:
http://127.0.0.1:5000
```

**Solution 3**: Check for port conflicts:
```bash
# See what's using port 5000
lsof -i :5000    # On Linux/Mac

# If something else uses it, specify a different port in config
dashboard:
  port: 5001
```

### Wrong Schedule Executing

**Problem**: Tasks run at the wrong time or wrong frequency.

**Solution 1**: Verify time format (24-hour):
```yaml
# Wrong:
start_time: "10:00 PM"   # Doesn't work

# Correct:
start_time: "22:00"      # 10 PM in 24-hour format
```

**Solution 2**: Check mode is correct:
```bash
# Verify in logs:
# [SCHEDULER] Mode: daily

# If wrong mode is shown, check config.yaml
scheduler:
  mode: daily              # Not "Daily" or "DAILY"
```

**Solution 3**: Check cron format for weekly mode:
```yaml
# Correct format:
scheduler:
  mode: weekly
  days: [4, 5, 6]         # Thursday (4), Friday (5), Saturday (6)
  # Monday=0, Tuesday=1, ..., Sunday=6

# Python days of week:
# 0=Monday, 1=Tuesday, 2=Wednesday, 3=Thursday
# 4=Friday, 5=Saturday, 6=Sunday
```

### High Memory Usage

**Problem**: RAM usage increases over time, eventually crashes.

**Solution 1**: Reduce model complexity:
```python
# In train.py:
DEPTH = 6                # Reduce from 8 or 10
```

**Solution 2**: Clear results file periodically:
```bash
# Archive old results
cp results.json results.json.bak
# Keep only recent results
python -c "
import json
data = json.load(open('results.json'))
# Keep only last 100 results
recent = data[-100:]
json.dump(recent, open('results.json', 'w'))
"
```

**Solution 3**: Set lower max_duration:
```yaml
scheduler:
  max_duration: 14400      # 4 hours instead of 8
```

### Agent Never Applies Modifications

**Problem**: Dashboard shows suggestions, but modifications never applied.

**Solution 1**: Enable auto_apply:
```yaml
modifications:
  auto_apply: true
  confidence_threshold: 0.70
```

**Solution 2**: Lower confidence threshold:
```yaml
modifications:
  confidence_threshold: 0.60      # Less strict
  min_results_before_modification: 10
```

**Solution 3**: Check that enough tasks have run:
```yaml
modifications:
  min_results_before_modification: 5   # Lower the bar
```

---

## Best Practices

### Before Your First Overnight Run

1. **Test locally with short duration**:
   ```yaml
   scheduler:
     enabled: true
     mode: continuous
     max_duration: 600           # 10 minutes only
     pause_interval: 30
   ```
   Run this and watch the dashboard to verify everything works.

2. **Monitor resource usage**:
   ```bash
   # In another terminal:
   watch -n 1 'nvidia-smi'       # GPU usage
   watch -n 1 'free -h'          # Memory usage
   ```

3. **Verify results are being saved**:
   ```bash
   # Check these files exist and are growing:
   ls -lah results.json results.tsv session.json
   ```

4. **Review a few results manually**:
   ```bash
   # Check results.json format
   python -c "import json; print(json.dumps(json.load(open('results.json'))[0], indent=2))"
   ```

### Monitoring Overnight Runs

1. **Check in every hour** if possible:
   - Open dashboard in browser
   - Verify tasks are progressing
   - Look for any error messages

2. **Monitor key metrics**:
   - Task completion rate (should be stable)
   - Score trend (should improve slowly)
   - Memory usage (should be stable or gradually increase)
   - GPU utilization (should be high)

3. **Set phone reminders** for key milestones:
   - Halfway through (e.g., 1 AM for 10 PM - 6 AM run)
   - Near the end (e.g., 5:45 AM)

### Session Management Best Practices

1. **Archive results daily**:
   ```bash
   # After overnight run completes:
   cp results.json results-2026-03-22.json
   cp results.tsv results-2026-03-22.tsv
   # This prevents the files from becoming huge
   ```

2. **Reset session weekly**:
   ```bash
   # After a week of runs:
   rm session.json
   # Creates a clean session for the next week
   ```

3. **Verify session persistence**:
   ```bash
   # After stopping and restarting:
   cat session.json | python -m json.tool
   # Verify tasks_completed increased
   ```

### Configuration Best Practices

1. **Start conservative**:
   ```yaml
   scheduler:
     max_duration: 14400          # 4 hours (not 8 or 12)
     pause_interval: 600          # 10 min (not 5)
   ```

2. **Use appropriate autonomy levels**:
   ```yaml
   # For overnight (unattended):
   autonomy:
     level: full
   modifications:
     auto_apply: true

   # For hourly check-ins (attended):
   autonomy:
     level: semi
   modifications:
     auto_apply: false
   ```

3. **Tune scoring thresholds by category**:
   ```yaml
   scoring:
     base_threshold: 0.50
     category_adjustments:
       TRADING: 0.10      # Stricter for financial
       CODING: 0.00       # Standard for code
       ANALYSIS: -0.05    # More forgiving for analysis
   ```

### Performance Tips

1. **Batch operations reduce overhead**:
   ```yaml
   # Instead of continuous with 300s pause:
   scheduler:
     mode: continuous
     pause_interval: 600          # 10 min (fewer context switches)
     max_duration: 28800          # Fewer total tasks

   # Results in better GPU utilization
   ```

2. **Disable unnecessary logging**:
   ```yaml
   logging:
     level: quiet                 # Not verbose during overnight
     show_decisions: false        # Less I/O
     show_suggestions: false
   ```

3. **Pre-download datasets**:
   ```bash
   # Before running overnight:
   uv run prepare.py
   # This downloads data and prepares tokenizer
   # Prevents network delays during overnight run
   ```

---

## Example Scenarios

### Scenario 1: Overnight Research Run (Typical)

**Goal**: Run autonomous research from 10 PM to 6 AM

**config.yaml**:
```yaml
autonomy:
  level: full

scheduler:
  enabled: true
  mode: daily
  start_time: "22:00"
  pause_interval: 300
  max_duration: 28800

modifications:
  auto_apply: true
  confidence_threshold: 0.70
  min_results_before_modification: 20

logging:
  level: normal
  show_decisions: true
```

**Steps**:
1. Edit config.yaml with settings above
2. Run `uv run research.py` at 9 PM
3. Scheduler starts at 10 PM automatically
4. Check dashboard occasionally (optional)
5. Process runs until 6 AM, then stops
6. Review results.json and results.tsv in morning

**Expected result**: 80-120 experiments, several improvements to model

---

### Scenario 2: Weekend Marathon (Extended)

**Goal**: Run for 48 hours Friday evening through Sunday

**config.yaml**:
```yaml
autonomy:
  level: full

scheduler:
  enabled: true
  mode: weekly
  start_time: "18:00"
  days: [4, 5]           # Friday, Saturday only
  pause_interval: 600
  max_duration: 172800   # 48 hours

modifications:
  auto_apply: true
  confidence_threshold: 0.65
  min_results_before_modification: 15

scoring:
  base_threshold: 0.55   # Slightly higher standard
  difficulty_adjustments:
    hard: -0.15          # More forgiving on hard tasks
```

**Steps**:
1. Edit config.yaml (set days to [4,5] for Fri-Sat)
2. Schedule with `at` command or cron:
   ```bash
   # On Friday afternoon, start the run
   uv run research.py &
   ```
3. Let it run through Saturday evening (48 hours total)
4. View results Sunday morning

**Expected result**: 300-500 experiments, significant model improvements

---

### Scenario 3: Business Day Check-Ins (Hourly)

**Goal**: Monitor research progress hourly during work day

**config.yaml**:
```yaml
autonomy:
  level: semi

scheduler:
  enabled: true
  mode: hourly
  pause_interval: 0
  max_duration: 36000    # 10 hours

modifications:
  auto_apply: false      # Review suggestions
  confidence_threshold: 0.75

logging:
  level: normal
  show_decisions: true
  show_suggestions: true
```

**Steps**:
1. Start in morning: `uv run research.py`
2. Scheduler runs automatically every hour
3. Check dashboard every 1-2 hours
4. Review agent suggestions and approve/reject
5. Process stops after 10 hours

**Expected result**: 10 check-in tasks with agent suggestions

---

### Scenario 4: Continuous Testing (Development)

**Goal**: Rapid iteration while debugging

**config.yaml**:
```yaml
autonomy:
  level: semi

scheduler:
  enabled: true
  mode: continuous
  pause_interval: 30     # Very short
  max_duration: 3600     # 1 hour max

modifications:
  auto_apply: false
  confidence_threshold: 0.75

logging:
  level: verbose         # Debug output
  show_decisions: true
  show_suggestions: true
```

**Steps**:
1. Make a change to train.py or program.md
2. Start: `uv run research.py`
3. Watch real-time results in terminal
4. After 1 hour, review results
5. Make next iteration of changes

**Expected result**: 10-15 rapid test cycles, good for validation

---

## Environment Variables

Override configuration with environment variables:

```bash
# Set max duration (in seconds)
RESEARCH_MAX_DURATION=14400 uv run research.py

# Set scheduler mode
RESEARCH_MODE=daily uv run research.py

# Set logging level
RESEARCH_LOG_LEVEL=verbose uv run research.py

# Set start time (HH:MM format)
RESEARCH_START_TIME=23:00 uv run research.py
```

---

## Integration with CI/CD

Schedule nightly research runs with cron or CI systems:

### Cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add this line to run nightly at 10 PM:
0 22 * * * cd /path/to/autoresearch && uv run research.py

# Run weekly on Friday at 6 PM:
0 18 * * 5 cd /path/to/autoresearch && uv run research.py
```

### GitHub Actions

```yaml
# .github/workflows/research.yml
name: Nightly Research
on:
  schedule:
    - cron: '0 22 * * *'  # 10 PM daily

jobs:
  research:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
      - run: pip install uv && uv sync
      - run: uv run research.py
      - uses: actions/upload-artifact@v3
        with:
          name: results
          path: results.json
```

---

## Frequently Asked Questions

### Q: Can I stop and restart the scheduler during a run?

**A**: Yes! Use Ctrl+C to stop gracefully. The session saves automatically. Restart with `uv run research.py` and it resumes from where it stopped.

### Q: How many tasks can I run overnight?

**A**: Typically 80-150 tasks in an 8-hour window (5 min per task). This depends on:
- Model size
- Training dataset size
- GPU speed
- Task complexity

### Q: Can I change config.yaml while the scheduler is running?

**A**: Changes take effect on the next task execution. Some settings (like `enabled: false`) may not take effect until restart.

### Q: What if the process crashes or the power goes out?

**A**: Session state is saved regularly (every 30 seconds). Restart with `uv run research.py` and it resumes from where it crashed. No data loss.

### Q: How do I know if modifications are being applied?

**A**: Check the dashboard (look for highlighted rows when modifications run) or check `train.py` git diff to see changes.

### Q: Can I run multiple schedulers simultaneously?

**A**: Not recommended. Multiple processes writing to the same results.json can cause conflicts. Use a single scheduler instance.

### Q: How do I export results for analysis?

**A**: Results are already saved in two formats:
- `results.json`: Full structured data (Python dict)
- `results.tsv`: Tab-separated values (Excel/spreadsheet)

Load with:
```python
import json
import pandas as pd

# JSON format:
with open('results.json') as f:
    data = json.load(f)

# TSV format:
df = pd.read_csv('results.tsv', sep='\t')
```

### Q: Can I use a remote database instead of local files?

**A**: Not currently. This is a future Phase 5 feature. For now, results.json and session.json are local files.

---

## Troubleshooting Checklist

Before asking for help, verify:

- [ ] `scheduler.enabled: true` in config.yaml
- [ ] Time format is HH:MM in 24-hour format
- [ ] `max_duration` is reasonable (not too short)
- [ ] Dependencies installed: `uv sync`
- [ ] Project directory is writable
- [ ] At least 1 GB disk space free
- [ ] NVIDIA GPU available (or CPU mode enabled)
- [ ] No other process on port 5000 (dashboard)
- [ ] APScheduler version >= 3.10

---

## Getting Help

If you encounter issues:

1. **Check the logs**: Look at console output during execution
2. **Review config.yaml**: Verify all settings are valid YAML
3. **Check session.json**: Verify it exists and is being updated
4. **Monitor resources**: Watch GPU/CPU/memory during run
5. **Try a minimal config**: Disable most settings, enable only scheduler
6. **Ask in the community**: Link to your config (with credentials removed)

---

## See Also

- **CONFIG_GUIDE.md**: Detailed configuration reference
- **README.md**: Project overview
- **scheduler.py**: Scheduler implementation details
- **session.py**: Session management implementation
- **research.py**: Main research loop

---

**Last updated**: March 22, 2026
**Version**: 1.0 (Phase 4 - Overnight Scheduler)
