"""
config.py — Configuration management for autoresearch agent.

Provides utilities for loading and accessing configuration from config.yaml,
with support for defaults and validation.

Usage:
    from config import load_config, get_config

    # Load configuration (once per session)
    config = load_config()

    # Access values with defaults
    autonomy = config.get("autonomy", {}).get("level", "semi")
    base_threshold = config.get("scoring", {}).get("base_threshold", 0.5)
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

# Global config cache (loaded once)
_CONFIG_CACHE: dict[str, Any] | None = None


def load_config(config_path: str | Path = "config.yaml") -> dict[str, Any]:
    """
    Load and return configuration from YAML file.

    Args:
        config_path: Path to config.yaml (default: ./config.yaml)

    Returns:
        Dictionary containing configuration settings.

    Raises:
        FileNotFoundError: If config file not found.
        yaml.YAMLError: If YAML parsing fails.
    """
    global _CONFIG_CACHE

    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path.absolute()}"
        )

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            if config is None:
                config = {}
            logger.info(f"Configuration loaded from {config_path}")
            _CONFIG_CACHE = config
            return config
    except yaml.YAMLError as exc:
        raise yaml.YAMLError(f"Failed to parse {config_path}: {exc}") from exc


def get_config() -> dict[str, Any]:
    """
    Get cached configuration (loads if not already cached).

    Returns:
        Dictionary containing configuration settings.
    """
    global _CONFIG_CACHE

    if _CONFIG_CACHE is None:
        load_config()

    return _CONFIG_CACHE or {}


def get_autonomy_level() -> str:
    """
    Get agent autonomy level from config.

    Returns:
        "semi" or "full" (default: "semi")
    """
    config = get_config()
    return config.get("autonomy", {}).get("level", "semi")


def get_base_threshold() -> float:
    """
    Get base scoring threshold from config.

    Returns:
        Float between 0.0 and 1.0 (default: 0.5)
    """
    config = get_config()
    threshold = config.get("scoring", {}).get("base_threshold", 0.5)
    return float(threshold)


def get_category_adjustments() -> dict[str, float]:
    """
    Get category-specific threshold adjustments from config.

    Returns:
        Dictionary mapping category names to adjustment values (default: all 0.0)
    """
    config = get_config()
    adjustments = config.get("scoring", {}).get("category_adjustments", {})
    # Convert keys to lowercase for consistency
    return {k.lower(): float(v) for k, v in adjustments.items()}


def get_difficulty_adjustments() -> dict[str, float]:
    """
    Get difficulty-specific threshold adjustments from config.

    Returns:
        Dictionary mapping difficulty levels to adjustment values
    """
    config = get_config()
    adjustments = config.get("scoring", {}).get("difficulty_adjustments", {})
    return {k: float(v) for k, v in adjustments.items()}


def get_task_selection_strategy() -> str:
    """
    Get task selection strategy from config.

    Returns:
        "adaptive", "balanced", or "random" (default: "adaptive")
    """
    config = get_config()
    return config.get("tasks", {}).get("selection_strategy", "adaptive")


def get_difficulty_strategy() -> str:
    """
    Get difficulty selection strategy from config.

    Returns:
        "random", "progressive", or "fixed_N" (default: "random")
    """
    config = get_config()
    return config.get("tasks", {}).get("difficulty_strategy", "random")


def get_logging_level() -> str:
    """
    Get logging verbosity from config.

    Returns:
        "quiet", "normal", or "verbose" (default: "normal")
    """
    config = get_config()
    return config.get("logging", {}).get("level", "normal")


def should_show_decisions() -> bool:
    """
    Check if agent decisions should be logged to console.

    Returns:
        bool (default: True)
    """
    config = get_config()
    return config.get("logging", {}).get("show_decisions", True)


def should_show_suggestions() -> bool:
    """
    Check if agent suggestions should be logged to console.

    Returns:
        bool (default: True)
    """
    config = get_config()
    return config.get("logging", {}).get("show_suggestions", True)


def get_auto_apply_modifications() -> bool:
    """
    Check if modifications should be auto-applied (expert mode).

    Returns:
        bool (default: False)
    """
    config = get_config()
    return config.get("modifications", {}).get("auto_apply", False)


def get_modification_confidence_threshold() -> float:
    """
    Get minimum confidence for applying modifications.

    Returns:
        Float between 0.0 and 1.0 (default: 0.75)
    """
    config = get_config()
    threshold = config.get("modifications", {}).get("confidence_threshold", 0.75)
    return float(threshold)


def get_min_results_before_modification() -> int:
    """
    Get minimum number of results before suggesting modifications.

    Returns:
        Integer (default: 20)
    """
    config = get_config()
    min_results = config.get("modifications", {}).get(
        "min_results_before_modification", 20
    )
    return int(min_results)


# ==============================================================================
# Self-test
# ==============================================================================


def _run_self_test() -> None:
    """
    Self-test the config module.
    Run with: uv run config.py --test
    """
    import sys

    _PASS = "\033[92mPASS\033[0m"
    _FAIL = "\033[91mFAIL\033[0m"
    failures = 0

    def check(label: str, cond: bool) -> None:
        nonlocal failures
        status = _PASS if cond else _FAIL
        print(f"  [{status}] {label}")
        if not cond:
            failures += 1

    print("=" * 70)
    print("config.py — self-test")
    print("=" * 70)

    # --- Test load_config ---
    print("\n--- load_config ---")
    try:
        config = load_config("config.yaml")
        check("load_config returns dict", isinstance(config, dict))
        check("config is not empty", len(config) > 0)
        check("config has 'autonomy' key", "autonomy" in config)
        check("config has 'scoring' key", "scoring" in config)
        check("config has 'tasks' key", "tasks" in config)
    except FileNotFoundError:
        check("config.yaml found", False)
        print("[ERROR] config.yaml not found — cannot continue tests")
        sys.exit(1)

    # --- Test getter functions ---
    print("\n--- Getter functions ---")

    autonomy = get_autonomy_level()
    check("get_autonomy_level returns string", isinstance(autonomy, str))
    check("autonomy is 'semi' or 'full'", autonomy in ("semi", "full"))

    base_threshold = get_base_threshold()
    check("get_base_threshold returns float", isinstance(base_threshold, float))
    check("base_threshold in [0, 1]", 0.0 <= base_threshold <= 1.0)

    category_adj = get_category_adjustments()
    check("get_category_adjustments returns dict", isinstance(category_adj, dict))

    diff_adj = get_difficulty_adjustments()
    check("get_difficulty_adjustments returns dict", isinstance(diff_adj, dict))

    task_strat = get_task_selection_strategy()
    check(
        "get_task_selection_strategy returns valid strategy",
        task_strat in ("adaptive", "balanced", "random"),
    )

    diff_strat = get_difficulty_strategy()
    check(
        "get_difficulty_strategy returns valid strategy",
        diff_strat in ("random", "progressive", "fixed_N"),
    )

    logging_level = get_logging_level()
    check(
        "get_logging_level returns valid level",
        logging_level in ("quiet", "normal", "verbose"),
    )

    show_decisions = should_show_decisions()
    check("should_show_decisions returns bool", isinstance(show_decisions, bool))

    show_suggestions = should_show_suggestions()
    check("should_show_suggestions returns bool", isinstance(show_suggestions, bool))

    auto_apply = get_auto_apply_modifications()
    check("get_auto_apply_modifications returns bool", isinstance(auto_apply, bool))

    conf_threshold = get_modification_confidence_threshold()
    check("get_modification_confidence_threshold returns float", isinstance(conf_threshold, float))
    check("confidence_threshold in [0, 1]", 0.0 <= conf_threshold <= 1.0)

    min_results = get_min_results_before_modification()
    check("get_min_results_before_modification returns int", isinstance(min_results, int))
    check("min_results is positive", min_results > 0)

    # --- Summary ---
    print("\n" + "=" * 70)
    if failures == 0:
        print("All self-tests passed.")
    else:
        print(f"{failures} self-test(s) FAILED.")
    print("=" * 70)

    sys.exit(0 if failures == 0 else 1)


# ==============================================================================
# Entry point
# ==============================================================================


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        _run_self_test()
    else:
        print("Config module loaded. Use in your code:")
        print("  from config import load_config, get_autonomy_level")
        print("  config = load_config()")
        print("  autonomy = get_autonomy_level()")
        print("\nRun tests with: uv run config.py --test")
