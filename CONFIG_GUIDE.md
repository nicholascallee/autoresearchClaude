# Configuration Guide for Autoresearch Agent

This guide explains the new configuration system for the autoresearch agent, which enables semi-autonomous and full-autonomous modes with fine-grained control over agent behavior.

## Overview

The configuration system consists of two files:

1. **config.yaml** — Configuration settings (user-friendly YAML format)
2. **config.py** — Configuration loader and accessors (Python module)

The agent automatically loads `config.yaml` when initialized and applies the settings to control:
- Autonomy level (semi vs. full)
- Task selection strategy
- Scoring thresholds and category/difficulty adjustments
- Logging verbosity
- Modification confidence levels

## File Locations

- **config.yaml** — `/autoresearch/config.yaml` (edit this file to customize behavior)
- **config.py** — `/autoresearch/config.py` (don't modify; use its functions)

## Key Configuration Sections

### 1. Agent Autonomy Level

```yaml
autonomy:
  level: "semi"  # or "full"
```

- **"semi"** (default): Agent suggests changes via `agent.generate_task_modifications()`, waits for user approval before applying
- **"full"**: Agent automatically applies all suggestions (reserved for future overnight batch mode, Phase 4)

### 2. Modification Settings

```yaml
modifications:
  auto_apply: false
  confidence_threshold: 0.75
  min_results_before_modification: 20
```

- **auto_apply**: If `true`, apply modifications without asking (expert mode)
- **confidence_threshold**: Only apply modifications if confidence >= this value (0.0-1.0)
- **min_results_before_modification**: Minimum experiments before suggesting modifications (prevents premature changes on insufficient data)

### 3. Task Selection Strategy

```yaml
tasks:
  selection_strategy: "adaptive"  # or "balanced", "random"
  difficulty_strategy: "random"   # or "progressive", "fixed_N"
```

- **selection_strategy**:
  - "adaptive": 70% exploitation (high-scoring categories) + 30% exploration (low-scoring categories)
  - "balanced": Equal probability all categories
  - "random": Pure random selection

- **difficulty_strategy**:
  - "random": Difficulties 1-10 selected uniformly at random
  - "progressive": Start easy (1-3), gradually progress to harder (7-10)
  - "fixed_N": Always pick same difficulty (set `difficulty_fixed_value`)

### 4. Scoring Thresholds

```yaml
scoring:
  base_threshold: 0.50
  category_adjustments:
    CODING: 0.00
    TRADING: 0.05    # Higher bar for financial decisions
    INVESTING: 0.05
    # ... etc
  difficulty_adjustments:
    easy: 0.15        # Easier tasks held to higher standard
    medium: 0.00
    hard: -0.20       # Harder tasks more forgiving
```

**How it works:**
- Effective threshold = base_threshold + category_adjustment + difficulty_adjustment
- A result is **KEPT** if `success_score >= effective_threshold`
- A result is **DISCARDED** if `success_score < effective_threshold`

**Defaults:**
- Base threshold: 0.50 (neutral)
- Financial categories (TRADING, INVESTING): +0.05 (higher bar, critical decisions)
- Easy tasks: +0.15 (hold to same standard despite lower difficulty)
- Hard tasks: -0.20 (more forgiving; encourages attempting difficult tasks)

### 5. Logging & Output

```yaml
logging:
  level: "normal"          # or "quiet", "verbose"
  show_decisions: true
  show_suggestions: true
```

- **level**:
  - "quiet": Errors only
  - "normal": Standard operation logs (default)
  - "verbose": Detailed debugging output

- **show_decisions**: Log KEEP/DISCARD decisions to console
- **show_suggestions**: Log modification suggestions to console

### 6. Scheduler Settings (Phase 4 — Future)

```yaml
scheduler:
  enabled: false
  start_time: "22:00"
  stop_time: "06:00"
  interval_minutes: 5
  max_runs_per_night: 50
```

These settings are placeholders for overnight batch mode (Phase 4) and are currently unused.

## Using the Configuration in Code

### Option 1: Load Once (Recommended)

```python
from config import load_config

# Load configuration once at startup
config = load_config()  # Loads from ./config.yaml

# Access values with get() and defaults
autonomy = config.get("autonomy", {}).get("level", "semi")
base_threshold = config.get("scoring", {}).get("base_threshold", 0.5)
```

### Option 2: Use Accessor Functions

```python
from config import (
    get_autonomy_level,
    get_base_threshold,
    get_category_adjustments,
    should_show_decisions,
)

# These functions automatically load config (cached)
autonomy = get_autonomy_level()        # Returns: "semi" or "full"
threshold = get_base_threshold()       # Returns: 0.5
categories = get_category_adjustments()  # Returns: {"coding": 0.0, ...}
show_log = should_show_decisions()     # Returns: True or False
```

### Current Integration Points

1. **research.py**: Loads `autonomy_level` and `logging_level` in `main()`
   ```python
   from config import get_autonomy_level, get_logging_level
   autonomy = get_autonomy_level()
   logging_level = get_logging_level()
   ```

2. **agent.py**: Loads thresholds during `Agent.__init__()`
   ```python
   # Agent automatically calls _load_thresholds() to fetch config values
   agent = Agent(autonomy_level="semi")  # Thresholds loaded from config.yaml
   ```

## Customizing Behavior

### Example 1: Strict Financial Trading Mode

Edit `config.yaml`:

```yaml
autonomy:
  level: "semi"

scoring:
  base_threshold: 0.60  # Higher base standard
  category_adjustments:
    TRADING: 0.20       # Very high bar for trading tasks
    INVESTING: 0.20

logging:
  level: "verbose"      # Log everything for auditing
  show_decisions: true
```

Result: Only keep trading results scoring >= 0.80 (0.60 base + 0.20 trading adjustment).

### Example 2: Exploratory Research Mode

Edit `config.yaml`:

```yaml
tasks:
  selection_strategy: "random"     # Explore all categories equally
  difficulty_strategy: "progressive"  # Gradually increase difficulty

scoring:
  base_threshold: 0.45  # More forgiving
  difficulty_adjustments:
    easy: 0.10        # Less strict on easy tasks
    hard: -0.10       # Still forgiving on hard tasks

logging:
  level: "normal"
  show_suggestions: true
```

Result: More balanced exploration, lower rejection threshold, and regular modification suggestions.

### Example 3: Full Autonomous Mode (Phase 4 Preview)

Edit `config.yaml`:

```yaml
autonomy:
  level: "full"  # Auto-apply all suggestions

modifications:
  auto_apply: true
  confidence_threshold: 0.70
  min_results_before_modification: 10

scheduler:
  enabled: true
  start_time: "22:00"
  stop_time: "06:00"
  interval_minutes: 5
```

Result: Agent runs overnight, suggests and applies modifications automatically (Phase 4+).

## Validation

The configuration is validated in several ways:

1. **YAML Syntax**: Must be valid YAML
   ```bash
   python -c "import yaml; yaml.safe_load(open('config.yaml'))"
   ```

2. **Self-Tests**: Run to verify all settings load correctly
   ```bash
   uv run config.py --test
   uv run research.py --test
   uv run agent.py --test
   ```

3. **Type Checking**: Accessor functions return correct types (bool, int, float, str)

## Troubleshooting

### "Configuration file not found"
Ensure `config.yaml` is in the same directory as the Python scripts, or provide the full path:
```python
config = load_config("/path/to/config.yaml")
```

### Settings not applying
Check that you're using the correct accessor function:
```python
from config import get_autonomy_level
# Correct: uses latest config
autonomy = get_autonomy_level()

# Incorrect: hardcoded default
autonomy = "semi"
```

### YAML parsing errors
Use a YAML validator or check indentation. YAML is sensitive to spacing:
```yaml
# Correct
autonomy:
  level: "semi"

# Incorrect (missing indentation)
autonomy:
level: "semi"
```

## Future Enhancements

Phase 4 and beyond will add:
- **Overnight scheduler**: Run experiments between specified hours
- **Multi-config support**: Load different configs for different experiment batches
- **Config versioning**: Track config changes across experiments
- **Environment overrides**: Override config via environment variables (for CI/CD)

## See Also

- **research.py**: Main research runner (loads config in `main()`)
- **agent.py**: Autonomous decision agent (applies config thresholds)
- **config.py**: Configuration module (all loader functions documented)
- **config.yaml**: Configuration file (commented, user-editable)
