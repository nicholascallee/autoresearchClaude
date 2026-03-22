"""
agent.py — Autonomous Decision Agent for autoresearch.

Provides intelligent decision-making for:
  - Deciding whether to keep or discard research results based on score/threshold
  - Selecting the next task to run, biased toward high-scoring categories
  - Detecting when enough results exist to suggest task modifications
  - Generating actionable task modification suggestions

The Agent can operate in two modes:
  - "semi": suggests changes, waits for user approval
  - "full": automatically applies all suggested changes

Usage:
    from agent import Agent
    from research import ResearchResult

    agent = Agent(autonomy_level="semi")
    result = ResearchResult(...)

    keep = agent.decide_keep_or_discard(result)
    next_task = agent.select_next_task()
    should_modify = agent.should_modify_tasks()
    modifications = agent.generate_task_modifications()
"""

from __future__ import annotations

import logging
import random
from typing import Optional

import learning
import tasks as task_module
from research import ResearchResult
from config import (
    get_base_threshold,
    get_category_adjustments,
    get_difficulty_adjustments,
    should_show_decisions,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logger = logging.getLogger(__name__)
logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)


# ---------------------------------------------------------------------------
# Category and Difficulty Thresholds (loaded from config)
# ---------------------------------------------------------------------------

def _load_thresholds():
    """Load threshold settings from config."""
    global _BASE_THRESHOLD, _CATEGORY_THRESHOLD_ADJUSTMENT, _DIFFICULTY_THRESHOLD_REDUCTION

    _BASE_THRESHOLD = get_base_threshold()

    # Load category adjustments from config
    cat_adj_raw = get_category_adjustments()
    _CATEGORY_THRESHOLD_ADJUSTMENT = {
        "coding": cat_adj_raw.get("coding", 0.0),
        "analysis": cat_adj_raw.get("analysis", 0.0),
        "design": cat_adj_raw.get("design", 0.05),
        "reasoning": cat_adj_raw.get("reasoning", 0.0),
        "trading": cat_adj_raw.get("trading", 0.05),
        "investing": cat_adj_raw.get("investing", 0.05),
        "marketing": cat_adj_raw.get("marketing", 0.0),
    }

    # Load difficulty adjustments from config
    # Config uses "easy", "medium", "hard"; we map to difficulties 1-10
    diff_adj_raw = get_difficulty_adjustments()
    easy_adj = diff_adj_raw.get("easy", 0.15)
    medium_adj = diff_adj_raw.get("medium", 0.0)
    hard_adj = diff_adj_raw.get("hard", -0.20)

    _DIFFICULTY_THRESHOLD_REDUCTION = {
        1: easy_adj,      # Easy: higher threshold
        2: easy_adj * 0.8,
        3: easy_adj * 0.6,
        4: medium_adj + (hard_adj * 0.2),
        5: medium_adj,
        6: medium_adj,    # Medium: neutral
        7: hard_adj * 0.3,
        8: hard_adj * 0.6,
        9: hard_adj * 0.8,
        10: hard_adj,     # Very hard: lower threshold
    }


# Initialize with defaults; will be overridden when agent is created
_BASE_THRESHOLD = 0.5
_CATEGORY_THRESHOLD_ADJUSTMENT = {
    "coding": 0.0,
    "analysis": 0.0,
    "design": 0.05,
    "reasoning": 0.0,
    "trading": 0.05,
    "investing": 0.05,
    "marketing": 0.0,
}
_DIFFICULTY_THRESHOLD_REDUCTION = {
    1: 0.15, 2: 0.12, 3: 0.10, 4: 0.08, 5: 0.05,
    6: 0.0, 7: -0.05, 8: -0.10, 9: -0.15, 10: -0.20,
}


# ---------------------------------------------------------------------------
# Agent class
# ---------------------------------------------------------------------------


class Agent:
    """
    Autonomous decision-making agent for the autoresearch system.

    Manages:
    - Result scoring and keep/discard decisions
    - Task selection with category bias
    - Task modification suggestions
    """

    def __init__(self, autonomy_level: str = "semi"):
        """
        Initialize agent and load configuration.

        Args:
            autonomy_level: "semi" (suggests, waits for approval) or "full" (auto-apply)
        """
        if autonomy_level not in ("semi", "full"):
            raise ValueError(f"autonomy_level must be 'semi' or 'full', got {autonomy_level!r}")

        # Load threshold settings from config
        _load_thresholds()

        self.autonomy_level = autonomy_level
        logger.info(f"Agent initialized with autonomy_level={autonomy_level!r}")
        logger.info(
            f"Thresholds loaded from config: "
            f"base={_BASE_THRESHOLD}, "
            f"category_adjustments={len(_CATEGORY_THRESHOLD_ADJUSTMENT)} categories, "
            f"difficulty_adjustments={len(_DIFFICULTY_THRESHOLD_REDUCTION)} levels"
        )

    def decide_keep_or_discard(self, result: ResearchResult) -> bool:
        """
        Decide whether to keep a result based on score and category.

        Logic:
          - Start with base threshold of 0.5
          - Adjust by category (some categories have higher bars)
          - Adjust by difficulty (harder tasks get lower thresholds)
          - If score >= adjusted_threshold: KEEP (return True)
          - If score < adjusted_threshold: DISCARD (return False)

        Args:
            result: ResearchResult to evaluate.

        Returns:
            bool: True to keep, False to discard.
        """
        # Calculate adjusted threshold
        category_adj = _CATEGORY_THRESHOLD_ADJUSTMENT.get(result.task_category, 0.0)
        difficulty_adj = _DIFFICULTY_THRESHOLD_REDUCTION.get(result.task_difficulty, 0.0)
        adjusted_threshold = _BASE_THRESHOLD + category_adj + difficulty_adj

        # Clamp threshold to [0, 1]
        adjusted_threshold = max(0.0, min(1.0, adjusted_threshold))

        keep = result.success_score >= adjusted_threshold

        if should_show_decisions():
            logger.info(
                f"[DECISION] {result.task_id} | "
                f"score={result.success_score:.4f} | "
                f"category={result.task_category} | "
                f"difficulty={result.task_difficulty} | "
                f"threshold={adjusted_threshold:.4f} | "
                f"{'KEEP' if keep else 'DISCARD'}"
            )

        return keep

    def select_next_task(self) -> ResearchTask:
        """
        Select next task to run, biased toward high-scoring categories.

        Strategy:
          - Load category success rates from learning engine
          - 70% weight: favor high-scoring categories
          - 30% weight: include low-scoring categories (exploration)
          - Return a random task from the selected category

        Returns:
            ResearchTask: Next task to run.

        Raises:
            ValueError: If no tasks are available.
        """
        cat_rates = learning.category_success_rates()

        if not cat_rates:
            # No learning data yet; pick uniformly at random
            logger.info("[TASK_SELECTION] No learning data available, selecting random category")
            category = random.choice(task_module.ALL_CATEGORIES)
        else:
            # Sort categories by success rate
            sorted_cats = sorted(cat_rates.items(), key=lambda x: x[1], reverse=True)
            top_cats = [cat for cat, _ in sorted_cats[:len(sorted_cats) // 2 + 1]]  # Top half
            bottom_cats = [cat for cat, _ in sorted_cats[len(sorted_cats) // 2:]]  # Bottom half

            # 70% chance to pick from top categories, 30% from bottom (exploration)
            if random.random() < 0.7 and top_cats:
                category = random.choice(top_cats)
                logger.info(f"[TASK_SELECTION] 70% exploitation: selected high-scoring category {category!r}")
            elif bottom_cats:
                category = random.choice(bottom_cats)
                logger.info(f"[TASK_SELECTION] 30% exploration: selected lower-scoring category {category!r}")
            else:
                category = random.choice(task_module.ALL_CATEGORIES)
                logger.info(f"[TASK_SELECTION] Fallback: selected random category {category!r}")

        task = task_module.get_random_task(category=category)
        logger.info(f"[TASK_SELECTION] Selected task {task.task_id} from category {task.category}")
        return task

    def should_modify_tasks(self, min_results: int = 20) -> bool:
        """
        Check if enough results have been analyzed to suggest modifications.

        Args:
            min_results: Minimum number of results before suggesting modifications (default: 20).

        Returns:
            bool: True if enough results exist, False otherwise.
        """
        results = learning.load_results()
        should_modify = len(results) >= min_results

        if should_modify:
            logger.info(
                f"[MODIFICATION_CHECK] Enough results ({len(results)} >= {min_results}) "
                f"to suggest modifications"
            )
        else:
            logger.info(
                f"[MODIFICATION_CHECK] Not enough results yet ({len(results)} < {min_results})"
            )

        return should_modify

    def generate_task_modifications(self) -> list[str]:
        """
        Generate suggestions for task modifications based on patterns.

        Analyzes:
          - Category performance (scores, count)
          - Difficulty distribution
          - Execution time vs budget

        Returns:
            List of modification suggestion strings, each specific and actionable.
            Example:
              - "Add 3 more CODING tasks (avg score: 0.85)"
              - "Remove 2 low-scoring DESIGN tasks (avg score: 0.42)"
              - "Increase difficulty for 5-6 tasks (performing well)"
              - "Reduce difficulty for 8-10 tasks (under-performing)"
        """
        results = learning.load_results()

        if not results:
            logger.info("[MODIFICATIONS] No results available; cannot generate modifications")
            return ["Run at least 20 experiments to generate task modification suggestions."]

        # Analyze category performance
        analysis = learning.analyze_results(results)
        cat_rates = analysis["category_rates"]
        winning_cats = analysis["winning_categories"]
        losing_cats = analysis["losing_categories"]

        modifications: list[str] = []

        # --- Suggest adding more of top categories ---
        if winning_cats:
            top_cat, top_score = winning_cats[0]
            count_top_cat = sum(1 for r in results if r.task_category == top_cat)
            total = len(results)
            suggested_add = max(1, int(total * 0.15))  # Add ~15% more
            modifications.append(
                f"Add {suggested_add} more {top_cat.upper()} tasks (avg score: {top_score:.2f})"
            )
            logger.info(f"[MODIFICATIONS] Suggested: add {suggested_add} {top_cat} tasks")

        # --- Suggest removing or reducing bottom categories ---
        if losing_cats:
            bottom_cat, bottom_score = losing_cats[0]
            if bottom_score < 0.5:
                count_bottom_cat = sum(1 for r in results if r.task_category == bottom_cat)
                suggested_remove = max(1, int(count_bottom_cat * 0.3))  # Remove ~30% of bottom cat
                modifications.append(
                    f"Remove {suggested_remove} low-scoring {bottom_cat.upper()} tasks "
                    f"(avg score: {bottom_score:.2f})"
                )
                logger.info(
                    f"[MODIFICATIONS] Suggested: remove {suggested_remove} {bottom_cat} tasks"
                )

        # --- Suggest difficulty adjustments ---
        diff_rates = analysis["difficulty_rates"]
        if diff_rates:
            sorted_diffs = sorted(diff_rates.items(), key=lambda x: x[1], reverse=True)

            # Identify easy tasks that are doing well
            if sorted_diffs:
                best_diff, best_score = sorted_diffs[0]
                if best_diff <= 3 and best_score >= 0.75:
                    # Easy tasks scoring well; suggest increasing difficulty on some
                    count_easy = sum(1 for r in results if r.task_difficulty <= 3)
                    suggested_increase = max(1, int(count_easy * 0.4))
                    modifications.append(
                        f"Increase difficulty for {suggested_increase}-{suggested_increase + 2} tasks "
                        f"(currently performing well on easy tasks)"
                    )
                    logger.info(f"[MODIFICATIONS] Suggested: increase difficulty for {suggested_increase} tasks")

            # Identify hard tasks that are doing poorly
            if sorted_diffs:
                worst_diff, worst_score = sorted_diffs[-1]
                if worst_diff >= 7 and worst_score < 0.5:
                    # Hard tasks scoring poorly; suggest reducing difficulty on some
                    count_hard = sum(1 for r in results if r.task_difficulty >= 7)
                    suggested_reduce = max(1, int(count_hard * 0.4))
                    modifications.append(
                        f"Reduce difficulty for {suggested_reduce}-{suggested_reduce + 2} tasks "
                        f"(currently under-performing on hard tasks)"
                    )
                    logger.info(f"[MODIFICATIONS] Suggested: reduce difficulty for {suggested_reduce} tasks")

        # --- Fallback: generic suggestion if no specific changes detected ---
        if not modifications:
            avg_score = analysis["avg_score"]
            if avg_score >= 0.7:
                modifications.append(
                    "Agent is performing well overall. Continue with current mix, exploring new categories."
                )
            else:
                modifications.append(
                    "Agent is under-performing. Focus on high-scoring categories and reduce difficulty variance."
                )

        return modifications


# Type hint for ResearchTask
ResearchTask = task_module.ResearchTask


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------


def _run_self_test() -> None:
    """
    Self-test the Agent class with synthetic data.
    Run with: uv run agent.py --test
    """
    import sys
    from datetime import datetime, timezone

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
    print("agent.py — self-test")
    print("=" * 70)

    # --- Test Agent initialization ---
    print("\n--- Agent initialization ---")
    agent_semi = Agent(autonomy_level="semi")
    check("semi agent created", agent_semi.autonomy_level == "semi")

    agent_full = Agent(autonomy_level="full")
    check("full agent created", agent_full.autonomy_level == "full")

    try:
        Agent(autonomy_level="invalid")
        check("invalid autonomy_level rejected", False)
    except ValueError:
        check("invalid autonomy_level rejected", True)

    # --- Test decide_keep_or_discard ---
    print("\n--- decide_keep_or_discard ---")

    # High score, should KEEP
    high_score_result = ResearchResult(
        task_id="test_001",
        task_category="coding",
        task_difficulty=5,
        timestamp=datetime.now(tz=timezone.utc).isoformat(timespec="seconds"),
        execution_time=10.0,
        max_time_budget=300,
        claude_output="output",
        output_length=100,
        success_score=0.85,
        error=None,
        status="COMPLETE",
    )
    keep = agent_semi.decide_keep_or_discard(high_score_result)
    check("High score (0.85) is KEPT", keep)

    # Low score, should DISCARD
    low_score_result = ResearchResult(
        task_id="test_002",
        task_category="coding",
        task_difficulty=5,
        timestamp=datetime.now(tz=timezone.utc).isoformat(timespec="seconds"),
        execution_time=10.0,
        max_time_budget=300,
        claude_output="output",
        output_length=100,
        success_score=0.2,
        error=None,
        status="COMPLETE",
    )
    keep = agent_semi.decide_keep_or_discard(low_score_result)
    check("Low score (0.2) is DISCARDED", not keep)

    # Hard task with borderline score should be KEPT (lower threshold)
    hard_borderline = ResearchResult(
        task_id="test_003",
        task_category="coding",
        task_difficulty=9,
        timestamp=datetime.now(tz=timezone.utc).isoformat(timespec="seconds"),
        execution_time=15.0,
        max_time_budget=480,
        claude_output="output",
        output_length=100,
        success_score=0.42,  # Above adjusted threshold for difficulty 9
        error=None,
        status="COMPLETE",
    )
    keep = agent_semi.decide_keep_or_discard(hard_borderline)
    check("Hard task (diff=9) with score=0.42 is KEPT (adjusted threshold)", keep)

    # --- Test select_next_task ---
    print("\n--- select_next_task ---")
    task = agent_semi.select_next_task()
    check("select_next_task returns ResearchTask", isinstance(task, ResearchTask))
    check("ResearchTask has task_id", hasattr(task, "task_id"))
    check("ResearchTask has category", task.category in task_module.ALL_CATEGORIES)
    check("ResearchTask has difficulty 1-10", 1 <= task.difficulty <= 10)

    # --- Test should_modify_tasks ---
    print("\n--- should_modify_tasks ---")
    should_modify = agent_semi.should_modify_tasks(min_results=20)
    check("should_modify_tasks returns bool", isinstance(should_modify, bool))
    # (Will depend on actual results.json content)

    # --- Test generate_task_modifications ---
    print("\n--- generate_task_modifications ---")
    modifications = agent_semi.generate_task_modifications()
    check("generate_task_modifications returns list", isinstance(modifications, list))
    check("generate_task_modifications returns non-empty list", len(modifications) > 0)
    if modifications:
        check("First modification is a string", isinstance(modifications[0], str))
        check("First modification is non-empty", len(modifications[0]) > 0)

    # --- Summary ---
    print("\n" + "=" * 70)
    if failures == 0:
        print("All self-tests passed.")
    else:
        print(f"{failures} self-test(s) FAILED.")
    print("=" * 70)

    sys.exit(0 if failures == 0 else 1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        _run_self_test()
    else:
        # Demo usage
        print("Agent module loaded. Use in your code:")
        print("  from agent import Agent")
        print("  agent = Agent(autonomy_level='semi')")
        print("\nRun tests with: uv run agent.py --test")
