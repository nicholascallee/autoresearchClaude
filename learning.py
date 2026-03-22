"""
learning.py — Learning Engine for autoresearch agent.

Analyzes research results to identify winning patterns and losing patterns.
Provides insights for agent decision-making on task selection and difficulty tuning.

Usage:
    from learning import load_results, analyze_results, generate_insights
    results = load_results()
    analysis = analyze_results(results)
    print(generate_insights())
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, stdev
from typing import Optional

from research import ResearchResult

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_RESULTS_JSON = Path(__file__).parent / "results.json"


# ---------------------------------------------------------------------------
# load_results
# ---------------------------------------------------------------------------


def load_results() -> list[ResearchResult]:
    """
    Load recent experiments from results.json.

    Returns:
        List of ResearchResult objects parsed from JSON.
        Returns empty list if file missing, empty, or malformed.
    """
    if not _RESULTS_JSON.exists() or _RESULTS_JSON.stat().st_size == 0:
        return []

    try:
        raw_data = json.loads(_RESULTS_JSON.read_text(encoding="utf-8"))

        # Normalize to list
        if isinstance(raw_data, dict):
            raw_data = [raw_data]
        elif not isinstance(raw_data, list):
            return []

        # Convert dicts to ResearchResult objects
        results: list[ResearchResult] = []
        for item in raw_data:
            try:
                result = ResearchResult(
                    task_id=item.get("task_id", "unknown"),
                    task_category=item.get("task_category", "unknown"),
                    task_difficulty=item.get("task_difficulty", 0),
                    timestamp=item.get("timestamp", ""),
                    execution_time=float(item.get("execution_time", 0.0)),
                    max_time_budget=int(item.get("max_time_budget", 0)),
                    claude_output=item.get("claude_output", ""),
                    output_length=int(item.get("output_length", 0)),
                    success_score=float(item.get("success_score", 0.0)),
                    error=item.get("error"),
                    status=item.get("status", "UNKNOWN"),
                )
                results.append(result)
            except (ValueError, TypeError):
                # Skip malformed entries
                continue

        return results

    except json.JSONDecodeError:
        return []


# ---------------------------------------------------------------------------
# analyze_results
# ---------------------------------------------------------------------------


def analyze_results(results: list[ResearchResult]) -> dict:
    """
    Comprehensive analysis of research results.

    Args:
        results: List of ResearchResult objects to analyze.

    Returns:
        Dictionary with keys:
        - 'total_experiments': int
        - 'avg_score': float (0.0 if no results)
        - 'category_rates': dict (category -> avg_score)
        - 'difficulty_rates': dict (difficulty -> avg_score)
        - 'winning_categories': list of (category, avg_score) tuples, sorted descending
        - 'losing_categories': list of (category, avg_score) tuples, sorted ascending
    """
    if not results:
        return {
            "total_experiments": 0,
            "avg_score": 0.0,
            "category_rates": {},
            "difficulty_rates": {},
            "winning_categories": [],
            "losing_categories": [],
        }

    # --- Overall average ---
    total_score = sum(r.success_score for r in results)
    avg_score = total_score / len(results)

    # --- Category averages ---
    category_scores: dict[str, list[float]] = {}
    for result in results:
        cat = result.task_category.lower()
        if cat not in category_scores:
            category_scores[cat] = []
        category_scores[cat].append(result.success_score)

    category_rates = {
        cat: mean(scores) for cat, scores in category_scores.items()
    }

    # --- Difficulty averages ---
    difficulty_scores: dict[int, list[float]] = {}
    for result in results:
        diff = result.task_difficulty
        if diff not in difficulty_scores:
            difficulty_scores[diff] = []
        difficulty_scores[diff].append(result.success_score)

    difficulty_rates = {
        diff: mean(scores) for diff, scores in difficulty_scores.items()
    }

    # --- Top/bottom categories ---
    winning_categories = sorted(
        category_rates.items(), key=lambda x: x[1], reverse=True
    )
    losing_categories = sorted(category_rates.items(), key=lambda x: x[1])

    return {
        "total_experiments": len(results),
        "avg_score": round(avg_score, 4),
        "category_rates": {k: round(v, 4) for k, v in category_rates.items()},
        "difficulty_rates": {k: round(v, 4) for k, v in difficulty_rates.items()},
        "winning_categories": [
            (cat, round(score, 4)) for cat, score in winning_categories
        ],
        "losing_categories": [
            (cat, round(score, 4)) for cat, score in losing_categories
        ],
    }


# ---------------------------------------------------------------------------
# category_success_rates
# ---------------------------------------------------------------------------


def category_success_rates() -> dict[str, float]:
    """
    Calculate average score for each task category.

    Returns:
        Dictionary mapping category name to average success score.
        Example: {'CODING': 0.75, 'ANALYSIS': 0.62, 'RESEARCH': 0.58}
    """
    results = load_results()
    if not results:
        return {}

    category_scores: dict[str, list[float]] = {}
    for result in results:
        cat = result.task_category.lower()
        if cat not in category_scores:
            category_scores[cat] = []
        category_scores[cat].append(result.success_score)

    return {cat: round(mean(scores), 4) for cat, scores in category_scores.items()}


# ---------------------------------------------------------------------------
# difficulty_success_rates
# ---------------------------------------------------------------------------


def difficulty_success_rates() -> dict[int, float]:
    """
    Calculate average score for each difficulty level (1-10).

    Returns:
        Dictionary mapping difficulty level to average success score.
        Example: {1: 0.80, 2: 0.78, 3: 0.70, ...}
    """
    results = load_results()
    if not results:
        return {}

    difficulty_scores: dict[int, list[float]] = {}
    for result in results:
        diff = result.task_difficulty
        if diff not in difficulty_scores:
            difficulty_scores[diff] = []
        difficulty_scores[diff].append(result.success_score)

    return {
        diff: round(mean(scores), 4) for diff, scores in difficulty_scores.items()
    }


# ---------------------------------------------------------------------------
# identify_winning_patterns
# ---------------------------------------------------------------------------


def identify_winning_patterns() -> dict:
    """
    Find categories and difficulties that consistently score high.

    Returns:
        Dictionary with:
        - 'top_category': str (highest-scoring category)
        - 'top_avg_score': float (average score for that category)
        - 'top_difficulty': int (difficulty level with highest avg score)
        - 'insights': list of strings with human-readable findings
    """
    results = load_results()

    if not results:
        return {
            "top_category": None,
            "top_avg_score": 0.0,
            "top_difficulty": None,
            "insights": ["No data available yet."],
        }

    cat_rates = category_success_rates()
    diff_rates = difficulty_success_rates()

    if not cat_rates:
        return {
            "top_category": None,
            "top_avg_score": 0.0,
            "top_difficulty": None,
            "insights": ["No data available yet."],
        }

    # Top category
    top_cat = max(cat_rates.items(), key=lambda x: x[1])
    top_category = top_cat[0]
    top_avg_score = top_cat[1]

    # Top difficulty
    top_diff = max(diff_rates.items(), key=lambda x: x[1]) if diff_rates else (None, 0.0)
    top_difficulty = top_diff[0]

    # Generate insights
    insights: list[str] = []

    if top_avg_score >= 0.7:
        insights.append(f"{top_category.upper()} tasks score highest at {top_avg_score}")
    else:
        insights.append(f"Even top category {top_category.upper()} averages only {top_avg_score}")

    if top_difficulty is not None:
        insights.append(
            f"Difficulty {top_difficulty} has the highest average score ({diff_rates[top_difficulty]})"
        )

    # Recommend difficulty range if we have enough data
    if len(diff_rates) >= 3:
        sorted_diffs = sorted(diff_rates.items(), key=lambda x: x[1], reverse=True)
        top_three_diffs = [d[0] for d in sorted_diffs[:3]]
        if len(top_three_diffs) >= 2:
            min_diff = min(top_three_diffs)
            max_diff = max(top_three_diffs)
            insights.append(
                f"Difficulties {min_diff}-{max_diff} score consistently well"
            )

    return {
        "top_category": top_category,
        "top_avg_score": round(top_avg_score, 4),
        "top_difficulty": top_difficulty,
        "insights": insights,
    }


# ---------------------------------------------------------------------------
# identify_failing_patterns
# ---------------------------------------------------------------------------


def identify_failing_patterns() -> dict:
    """
    Find categories and difficulties that consistently score low.

    Returns:
        Dictionary with:
        - 'bottom_category': str (lowest-scoring category)
        - 'bottom_avg_score': float (average score for that category)
        - 'bottom_difficulty': int (difficulty level with lowest avg score)
        - 'insights': list of strings with human-readable findings
    """
    results = load_results()

    if not results:
        return {
            "bottom_category": None,
            "bottom_avg_score": 0.0,
            "bottom_difficulty": None,
            "insights": ["No data available yet."],
        }

    cat_rates = category_success_rates()
    diff_rates = difficulty_success_rates()

    if not cat_rates:
        return {
            "bottom_category": None,
            "bottom_avg_score": 0.0,
            "bottom_difficulty": None,
            "insights": ["No data available yet."],
        }

    # Bottom category
    bottom_cat = min(cat_rates.items(), key=lambda x: x[1])
    bottom_category = bottom_cat[0]
    bottom_avg_score = bottom_cat[1]

    # Bottom difficulty
    bottom_diff = (
        min(diff_rates.items(), key=lambda x: x[1]) if diff_rates else (None, 0.0)
    )
    bottom_difficulty = bottom_diff[0]

    # Generate insights
    insights: list[str] = []

    if bottom_avg_score < 0.5:
        insights.append(f"{bottom_category.upper()} tasks score very poorly at {bottom_avg_score}")
    else:
        insights.append(
            f"{bottom_category.upper()} is the weakest category at {bottom_avg_score}"
        )

    if bottom_difficulty is not None:
        insights.append(
            f"Difficulty {bottom_difficulty} is most challenging ({diff_rates[bottom_difficulty]})"
        )

    # Recommend reducing bottom category if it's consistently low
    if bottom_avg_score < 0.5 and len(results) >= 3:
        insights.append(f"Consider reducing {bottom_category.upper()} tasks in future runs")

    return {
        "bottom_category": bottom_category,
        "bottom_avg_score": round(bottom_avg_score, 4),
        "bottom_difficulty": bottom_difficulty,
        "insights": insights,
    }


# ---------------------------------------------------------------------------
# generate_insights
# ---------------------------------------------------------------------------


def generate_insights() -> str:
    """
    Generate human-readable summary of patterns.

    Returns:
        A multi-line string suitable for agent reading.
        Covers total experiments, category performance, difficulty distribution,
        top/bottom performers, and actionable recommendations.
    """
    results = load_results()

    if not results:
        return (
            "No results available yet. Run some experiments first with "
            "`uv run research.py` to gather data."
        )

    analysis = analyze_results(results)
    winning = identify_winning_patterns()
    failing = identify_failing_patterns()

    total = analysis["total_experiments"]
    avg_score = analysis["avg_score"]

    lines: list[str] = []

    # Header
    lines.append("=" * 70)
    lines.append("AUTORESEARCH LEARNING ENGINE — ANALYSIS SUMMARY")
    lines.append("=" * 70)
    lines.append("")

    # Overall stats
    lines.append(f"Total experiments run: {total}")
    lines.append(f"Overall average score: {avg_score:.4f}")
    lines.append("")

    # Category breakdown
    lines.append("--- Category Performance ---")
    cat_rates = analysis["category_rates"]
    if cat_rates:
        for cat, score in sorted(cat_rates.items(), key=lambda x: x[1], reverse=True):
            bar_width = int(score * 30)
            bar = "#" * bar_width + "-" * (30 - bar_width)
            lines.append(f"  {cat.upper():12} | {bar} | {score:.4f}")
    else:
        lines.append("  (no category data)")
    lines.append("")

    # Difficulty breakdown
    lines.append("--- Difficulty Performance ---")
    diff_rates = analysis["difficulty_rates"]
    if diff_rates:
        for diff in sorted(diff_rates.keys()):
            score = diff_rates[diff]
            bar_width = int(score * 30)
            bar = "#" * bar_width + "-" * (30 - bar_width)
            lines.append(f"  Difficulty {diff:2d} | {bar} | {score:.4f}")
    else:
        lines.append("  (no difficulty data)")
    lines.append("")

    # Winning patterns
    lines.append("--- Winning Patterns ---")
    if winning["top_category"]:
        for insight in winning["insights"]:
            lines.append(f"  • {insight}")
    else:
        lines.append("  (insufficient data)")
    lines.append("")

    # Failing patterns
    lines.append("--- Failing Patterns ---")
    if failing["bottom_category"]:
        for insight in failing["insights"]:
            lines.append(f"  • {insight}")
    else:
        lines.append("  (insufficient data)")
    lines.append("")

    # Recommendations
    lines.append("--- Recommendations ---")
    recommendations: list[str] = []

    if total < 5:
        recommendations.append("Run more experiments (target 10-20) for statistically significant insights")

    if analysis["winning_categories"]:
        top_cat = analysis["winning_categories"][0][0]
        recommendations.append(f"Focus on {top_cat.upper()} tasks — they consistently score high")

    if analysis["losing_categories"]:
        bottom_cat = analysis["losing_categories"][0][0]
        if analysis["losing_categories"][0][1] < 0.5:
            recommendations.append(f"Reduce or improve {bottom_cat.upper()} tasks — currently underperforming")

    if diff_rates:
        sorted_diffs = sorted(diff_rates.items(), key=lambda x: x[1], reverse=True)
        best_diff = sorted_diffs[0][0]
        worst_diff = sorted_diffs[-1][0]
        recommendations.append(f"Target difficulties {best_diff} for quick wins, {worst_diff} for improvement")

    if recommendations:
        for rec in recommendations:
            lines.append(f"  • {rec}")
    else:
        lines.append("  (more data needed for recommendations)")

    lines.append("")
    lines.append("=" * 70)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Self-test (run with: uv run learning.py --test)
# ---------------------------------------------------------------------------


def _run_self_test() -> None:
    """
    Verify learning functions with synthetic data.
    """
    import sys
    import tempfile

    _PASS = "\033[92mPASS\033[0m"
    _FAIL = "\033[91mFAIL\033[0m"
    failures = 0

    def check(label: str, cond: bool) -> None:
        nonlocal failures
        status = _PASS if cond else _FAIL
        print(f"  [{status}] {label}")
        if not cond:
            failures += 1

    print("=" * 60)
    print("learning.py — self-test")
    print("=" * 60)

    # --- Test with load_results (may load from real file) ---
    print("\n--- load_results ---")
    loaded_results = load_results()
    check("load_results returns list", isinstance(loaded_results, list))
    # Note: may contain real data from results.json, so we don't assert length

    # --- Create synthetic data for testing ---
    print("\n--- Synthetic data test ---")

    synthetic_results: list[ResearchResult] = [
        ResearchResult(
            task_id="exp_001",
            task_category="coding",
            task_difficulty=3,
            timestamp="2026-03-22T00:00:00+00:00",
            execution_time=10.5,
            max_time_budget=300,
            claude_output="output1",
            output_length=100,
            success_score=0.8,
            error=None,
            status="COMPLETE",
        ),
        ResearchResult(
            task_id="exp_002",
            task_category="coding",
            task_difficulty=5,
            timestamp="2026-03-22T01:00:00+00:00",
            execution_time=15.2,
            max_time_budget=300,
            claude_output="output2",
            output_length=150,
            success_score=0.85,
            error=None,
            status="COMPLETE",
        ),
        ResearchResult(
            task_id="exp_003",
            task_category="analysis",
            task_difficulty=4,
            timestamp="2026-03-22T02:00:00+00:00",
            execution_time=20.1,
            max_time_budget=360,
            claude_output="output3",
            output_length=200,
            success_score=0.6,
            error=None,
            status="COMPLETE",
        ),
        ResearchResult(
            task_id="exp_004",
            task_category="analysis",
            task_difficulty=7,
            timestamp="2026-03-22T03:00:00+00:00",
            execution_time=25.3,
            max_time_budget=360,
            claude_output="output4",
            output_length=250,
            success_score=0.5,
            error=None,
            status="COMPLETE",
        ),
    ]

    # --- Test analyze_results ---
    print("\n--- analyze_results ---")
    analysis = analyze_results(synthetic_results)
    check("total_experiments is 4", analysis["total_experiments"] == 4)
    check("avg_score is ~0.6875", 0.68 < analysis["avg_score"] < 0.69)
    check("category_rates contains 'coding'", "coding" in analysis["category_rates"])
    check("category_rates contains 'analysis'", "analysis" in analysis["category_rates"])
    coding_avg = analysis["category_rates"]["coding"]
    check("coding average is 0.825", 0.82 < coding_avg < 0.83)
    analysis_avg = analysis["category_rates"]["analysis"]
    check("analysis average is 0.55", 0.54 < analysis_avg < 0.56)
    check("difficulty_rates contains key 3", 3 in analysis["difficulty_rates"])
    check("winning_categories[0] is ('coding', ...)", analysis["winning_categories"][0][0] == "coding")
    check("losing_categories[0] is ('analysis', ...)", analysis["losing_categories"][0][0] == "analysis")

    # --- Test category_success_rates (uses load_results internally) ---
    print("\n--- category_success_rates / difficulty_success_rates ---")
    cat_rates = category_success_rates()
    check("category_success_rates returns dict", isinstance(cat_rates, dict))
    # (Will be empty unless we mock load_results, so just check it's a dict)

    diff_rates = difficulty_success_rates()
    check("difficulty_success_rates returns dict", isinstance(diff_rates, dict))

    # --- Test identify_winning_patterns ---
    print("\n--- identify_winning_patterns ---")
    winning = identify_winning_patterns()
    check("returns dict with top_category key", "top_category" in winning)
    check("returns dict with insights key", "insights" in winning)
    check("insights is a list", isinstance(winning["insights"], list))

    # --- Test identify_failing_patterns ---
    print("\n--- identify_failing_patterns ---")
    failing = identify_failing_patterns()
    check("returns dict with bottom_category key", "bottom_category" in failing)
    check("returns dict with insights key", "insights" in failing)
    check("insights is a list", isinstance(failing["insights"], list))

    # --- Test generate_insights ---
    print("\n--- generate_insights ---")
    insights_str = generate_insights()
    check("generate_insights returns string", isinstance(insights_str, str))
    check("insights contains header line", "LEARNING ENGINE" in insights_str)
    check("insights is non-empty", len(insights_str) > 100)

    # --- Summary ---
    print("\n" + "=" * 60)
    if failures == 0:
        print("All self-tests passed.")
    else:
        print(f"{failures} self-test(s) FAILED.")
    print("=" * 60)

    sys.exit(0 if failures == 0 else 1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        _run_self_test()
    else:
        print(generate_insights())
