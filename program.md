# autoresearch — Phase 1: Autonomous Research Agent

## Overview

autoresearch is a system that autonomously runs research tasks using Claude Code CLI, collecting results and metrics for analysis. It generates diverse research challenges across seven different categories, submits them to Claude Code, evaluates the responses, and logs results to both JSON and TSV formats. No GPU required — this is a pure research orchestration system.

## Task Categories

autoresearch includes 7 diverse research categories:

1. **CODING_TASKS** — Algorithm & data structure challenges
   Implement algorithms, analyze complexity, solve coding problems.

2. **ANALYSIS_TASKS** — Code review, debugging, complexity analysis
   Review code quality, identify bugs, optimize performance.

3. **DESIGN_TASKS** — System design & architecture challenges
   Design scalable systems, architect solutions, evaluate trade-offs.

4. **REASONING_TASKS** — Theoretical computer science concepts
   Explore proofs, analyze theory, solve abstract problems.

5. **TRADING_TASKS** — Quantitative trading analysis
   Analyze trading strategies, backtest approaches, evaluate market mechanics.

6. **INVESTING_TASKS** — Investment analysis and valuation
   Analyze financial statements, calculate valuations, evaluate investments.

7. **MARKETING_TASKS** — Go-to-market & marketing strategy
   Develop marketing plans, segment audiences, design campaigns.

## Difficulty Scale (1-10)

Tasks are rated on a 1-10 difficulty scale:

- **1-3: Easy** — Beginner-friendly tasks. Basic implementations, fundamental concepts, straightforward analysis.
- **4-7: Medium** — Intermediate complexity. Non-trivial algorithms, moderate system design, deeper analysis.
- **8-10: Hard** — Advanced challenges. Complex algorithms, large-scale system design, cutting-edge techniques.

## The Core Loop

The autoresearch system runs an autonomous loop:

```
┌─────────────────────────────────────────┐
│ 1. Generate random research task        │
│    (from task pool)                     │
└────────────┬────────────────────────────┘
             │
┌────────────▼─────────────────────────────┐
│ 2. Run Claude Code CLI with task prompt  │
│    (subprocess call with timeout)        │
└────────────┬─────────────────────────────┘
             │
┌────────────▼──────────────────────────────┐
│ 3. Evaluate output                        │
│    (success_score 0.0–1.0)                │
└────────────┬───────────────────────────────┘
             │
┌────────────▼──────────────────────────────────┐
│ 4. Log results to results.json                │
│    & results.tsv                             │
└────────────┬───────────────────────────────────┘
             │
┌────────────▼──────────────────────────────────┐
│ 5. (Optional) Auto-commit to git with score  │
│    in commit message                         │
└──────────────────────────────────────────────┘
```

### Results Format

Results are logged to two files:

**results.json** — Full record with all metadata
```json
[
  {
    "task_id": "exp_1711152600",
    "task_category": "coding",
    "task_difficulty": 5,
    "timestamp": "2026-03-22T15:30:00+00:00",
    "execution_time": 12.345,
    "max_time_budget": 300,
    "claude_output": "...",
    "output_length": 2048,
    "success_score": 0.85,
    "status": "COMPLETE"
  }
]
```

**results.tsv** — Tab-separated for easy analysis in Excel/R
```
timestamp	task_id	category	difficulty	score	status	error_or_note
2026-03-22T15:30:00	exp_1711152600	coding	5	0.85	COMPLETE
```

## How to Run

### Single Research Iteration

Run one autonomous research task:

```bash
uv run research.py
```

Output:
```
Running task: exp_1711152600  [coding / difficulty 5]
Time budget : 300s
---
[COMPLETE] exp_1711152600 | category=coding | difficulty=5 | score=0.8500 | time=12.3s | output_len=2048
Results saved -> results.json / results.tsv
```

### Run Continuously (Recommended)

Run the loop multiple times in a shell:

```bash
# Run 10 experiments
for i in {1..10}; do uv run research.py; done

# Or run indefinitely until interrupted
while true; do uv run research.py; sleep 2; done
```

### Pick a Specific Difficulty

Select tasks at a particular difficulty level:

```bash
python3 -c "
from tasks import get_task_by_difficulty
from research import run_claude_task, ResearchResult
import evaluation
import json
from datetime import datetime, timezone

# Get a task at difficulty 8 (hard)
task = get_task_by_difficulty(difficulty=8)
print(f'Generated task: {task.task_id} [{task.category} / diff {task.difficulty}]')

# Run it
output, elapsed = run_claude_task(task.to_claude_prompt(), timeout_seconds=task.max_time_seconds)
score = evaluation.evaluate_output(output, task.category, task.difficulty)

# Log result
result = ResearchResult(
    task_id=task.task_id,
    task_category=task.category,
    task_difficulty=task.difficulty,
    timestamp=datetime.now(tz=timezone.utc).isoformat(timespec='seconds'),
    execution_time=elapsed,
    max_time_budget=task.max_time_seconds,
    claude_output=output[:1000],
    output_length=len(output),
    success_score=score,
    error=None,
    status='COMPLETE' if not output.startswith('[ERROR') else 'ERROR',
)
print(f'Score: {score:.4f}')
"
```

### View Results

**JSON results** (full detail):
```bash
cat results.json | python3 -m json.tool | head -50
```

**TSV results** (quick summary):
```bash
cat results.tsv
```

**Count completions**:
```bash
grep COMPLETE results.tsv | wc -l
```

**Average score**:
```bash
python3 -c "
import json
results = json.load(open('results.json'))
complete = [r for r in results if r['status'] == 'COMPLETE']
print(f'Average score: {sum(r[\"success_score\"] for r in complete) / len(complete):.4f}')
"
```

### Git Integration (Optional)

You can auto-commit results to git:

```bash
#!/bin/bash
while true; do
  uv run research.py
  last_score=$(tail -1 results.tsv | awk -F'\t' '{print $5}')
  git add results.json results.tsv
  git commit -m "research: exp completed with score=$last_score" || true
  sleep 2
done
```

This creates a git history of experiments:
```bash
git log --oneline
# 7a1b2c3 research: exp completed with score=0.7250
# 8b2c3d4 research: exp completed with score=0.6800
# 9c3d4e5 research: exp completed with score=0.8100
```

## Configuration

Adjust task difficulty or time budget in `tasks.py`:

```python
# In tasks.py, modify a task definition:
ResearchTask(
    task_id="coding-001",
    category=CATEGORY_CODING,
    prompt="...",
    success_criteria=[...],
    difficulty=5,        # Change difficulty
    max_time_seconds=300  # Change time budget (default 5 min)
)
```

## Next Steps (Future Phases)

- **Phase 2**: Autonomous learning — agent learns which categories/difficulty levels work best, adapts strategy
- **Phase 3**: Dashboard — monitor live experiments at http://localhost:5000
- **Phase 4**: Overnight scheduler — run experiments on a fixed schedule
- **Phase 5**: Automated reporting — email summaries, trend analysis
- **Phase 6**: Production hardening — error recovery, monitoring, distributed execution

## Troubleshooting

**"claude CLI not found"**
```bash
# Install Claude Code CLI
npm install -g @anthropic-ai/claude-code
```

**Task timeouts**
Increase `max_time_seconds` in the task definition or reduce complexity.

**Low scores consistently**
Check evaluation criteria in `evaluation.py` — adjust weights if needed.

**Results not saving**
Verify write permissions in the autoresearch directory.

