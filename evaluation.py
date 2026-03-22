"""
evaluation.py — Scoring Engine for autoresearch agent.

Evaluates Claude Code CLI output on a 0.0-1.0 scale based on task category
and difficulty. Scoring is fair, category-aware, difficulty-adjusted, and
deterministic.

Usage:
    from evaluation import evaluate_output
    score = evaluate_output(output_text, "coding", 5)
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Category constants (mirrored from tasks.py)
# ---------------------------------------------------------------------------

CATEGORY_CODING = "coding"
CATEGORY_ANALYSIS = "analysis"
CATEGORY_DESIGN = "design"
CATEGORY_REASONING = "reasoning"
CATEGORY_TRADING = "trading"
CATEGORY_INVESTING = "investing"
CATEGORY_MARKETING = "marketing"

ALL_CATEGORIES = [
    CATEGORY_CODING,
    CATEGORY_ANALYSIS,
    CATEGORY_DESIGN,
    CATEGORY_REASONING,
    CATEGORY_TRADING,
    CATEGORY_INVESTING,
    CATEGORY_MARKETING,
]

# ---------------------------------------------------------------------------
# Keyword sets per category — used by category_specific_scoring
# ---------------------------------------------------------------------------

_CODING_KEYWORDS = [
    "def ", "class ", "import ", "return ", "for ", "while ", "if ",
    "assert", "test", "function", "algorithm", "complexity", "O(n",
    "O(1)", "O(log", "time complexity", "space complexity",
]

_ANALYSIS_KEYWORDS = [
    "issue", "problem", "bug", "performance", "solution", "fix", "improve",
    "metric", "measure", "%", "bottleneck", "diagnose", "root cause",
    "recommend", "suggests", "analysis", "identify",
]

_DESIGN_KEYWORDS = [
    "component", "service", "architecture", "system", "layer", "database",
    "cache", "api", "endpoint", "trade-off", "tradeoff", "scale", "latency",
    "throughput", "design", "diagram", "schema", "pattern",
]

_REASONING_KEYWORDS = [
    "because", "therefore", "hence", "proof", "theorem", "example",
    "explain", "reasoning", "logic", "conclusion", "follows", "given",
    "formula", "equation", "step", "case",
]

_TRADING_KEYWORDS = [
    "rsi", "macd", "sma", "ema", "moving average", "support", "resistance",
    "entry", "exit", "stop loss", "stop-loss", "risk/reward", "reward",
    "position size", "signal", "trend", "momentum", "volume", "candle",
    "overbought", "oversold", "backtesting", "sharpe", "drawdown",
]

_INVESTING_KEYWORDS = [
    "dcf", "discounted cash flow", "fcf", "free cash flow", "p/e", "pe ratio",
    "valuation", "intrinsic value", "earnings", "revenue", "margin",
    "debt", "equity", "return", "dividend", "risk", "portfolio",
    "diversification", "correlation", "beta", "alpha", "sharpe",
    "financial", "balance sheet", "income statement",
]

_MARKETING_KEYWORDS = [
    "customer", "market", "target", "segment", "audience", "brand",
    "positioning", "icp", "ideal customer", "channel", "campaign",
    "funnel", "conversion", "acquisition", "retention", "churn",
    "competitive", "competitor", "differentiation", "value proposition",
    "gtm", "go-to-market", "pricing", "revenue",
]

_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    CATEGORY_CODING: _CODING_KEYWORDS,
    CATEGORY_ANALYSIS: _ANALYSIS_KEYWORDS,
    CATEGORY_DESIGN: _DESIGN_KEYWORDS,
    CATEGORY_REASONING: _REASONING_KEYWORDS,
    CATEGORY_TRADING: _TRADING_KEYWORDS,
    CATEGORY_INVESTING: _INVESTING_KEYWORDS,
    CATEGORY_MARKETING: _MARKETING_KEYWORDS,
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def count_code_blocks(output: str) -> int:
    """Count the number of ``` code blocks in the output.

    A code block is a matched pair of triple-backtick fences.  We count all
    fence markers that appear at the start of a line (opening or closing) and
    divide by two, so that each open+close pair is counted as one block.
    """
    fences = re.findall(r"(?m)^```", output)
    return len(fences) // 2


def count_paragraphs(output: str) -> int:
    """
    Count paragraphs in the output.

    A paragraph is a non-empty block of text separated by one or more blank
    lines (lines that contain only whitespace).
    """
    # Split on one or more blank lines
    blocks = re.split(r"\n\s*\n", output.strip())
    non_empty = [b for b in blocks if b.strip()]
    return len(non_empty)


def extract_metrics(output: str) -> dict:
    """
    Extract key metrics from the output text.

    Returns a dict with:
        - code_blocks (int): number of ``` code blocks
        - paragraphs (int): number of paragraphs
        - lines (int): number of non-empty lines
        - char_count (int): total characters
        - word_count (int): approximate word count
        - has_numbers (bool): contains numeric data / metrics
        - has_headers (bool): contains markdown headers (#)
        - has_lists (bool): contains bullet lists (- or *)
    """
    lines = output.splitlines()
    non_empty_lines = [ln for ln in lines if ln.strip()]

    return {
        "code_blocks": count_code_blocks(output),
        "paragraphs": count_paragraphs(output),
        "lines": len(non_empty_lines),
        "char_count": len(output),
        "word_count": len(output.split()),
        "has_numbers": bool(re.search(r"\d+", output)),
        "has_headers": bool(re.search(r"^#{1,6}\s", output, re.MULTILINE)),
        "has_lists": bool(re.search(r"^[\-\*\+]\s", output, re.MULTILINE)),
    }


def _keyword_hit_rate(output: str, keywords: list[str]) -> float:
    """Return fraction of keywords found in the lower-cased output (0.0–1.0)."""
    if not keywords:
        return 0.0
    lower = output.lower()
    hits = sum(1 for kw in keywords if kw.lower() in lower)
    return hits / len(keywords)


def category_specific_scoring(category: str, output: str) -> float:
    """
    Return a base score (0.0–1.0) for the output based on category heuristics.

    Each category rewards different signals:
        coding    — code blocks, function/import keywords, tests
        analysis  — issue identification, solutions, metrics/numbers
        design    — architecture components, trade-offs, system terms
        reasoning — explanations, examples, logical/math justification
        trading   — market metrics, risk/reward, strategy terms
        investing — financial calculations, valuation, risk assessment
        marketing — customer research, positioning, market fit signals
    """
    lower = category.lower()
    metrics = extract_metrics(output)

    if lower == CATEGORY_CODING:
        kw_score = _keyword_hit_rate(output, _CODING_KEYWORDS)
        code_bonus = min(metrics["code_blocks"] / 3.0, 1.0) * 0.30
        line_bonus = min(metrics["lines"] / 30.0, 1.0) * 0.10
        base = kw_score * 0.60 + code_bonus + line_bonus

    elif lower == CATEGORY_ANALYSIS:
        kw_score = _keyword_hit_rate(output, _ANALYSIS_KEYWORDS)
        number_bonus = 0.10 if metrics["has_numbers"] else 0.0
        para_bonus = min(metrics["paragraphs"] / 5.0, 1.0) * 0.15
        base = kw_score * 0.75 + number_bonus + para_bonus

    elif lower == CATEGORY_DESIGN:
        kw_score = _keyword_hit_rate(output, _DESIGN_KEYWORDS)
        structure_bonus = 0.10 if metrics["has_headers"] else 0.0
        list_bonus = 0.10 if metrics["has_lists"] else 0.0
        base = kw_score * 0.80 + structure_bonus + list_bonus

    elif lower == CATEGORY_REASONING:
        kw_score = _keyword_hit_rate(output, _REASONING_KEYWORDS)
        number_bonus = 0.10 if metrics["has_numbers"] else 0.0
        para_bonus = min(metrics["paragraphs"] / 4.0, 1.0) * 0.15
        base = kw_score * 0.75 + number_bonus + para_bonus

    elif lower == CATEGORY_TRADING:
        kw_score = _keyword_hit_rate(output, _TRADING_KEYWORDS)
        number_bonus = 0.10 if metrics["has_numbers"] else 0.0
        list_bonus = 0.05 if metrics["has_lists"] else 0.0
        base = kw_score * 0.85 + number_bonus + list_bonus

    elif lower == CATEGORY_INVESTING:
        kw_score = _keyword_hit_rate(output, _INVESTING_KEYWORDS)
        number_bonus = 0.10 if metrics["has_numbers"] else 0.0
        list_bonus = 0.05 if metrics["has_lists"] else 0.0
        base = kw_score * 0.85 + number_bonus + list_bonus

    elif lower == CATEGORY_MARKETING:
        kw_score = _keyword_hit_rate(output, _MARKETING_KEYWORDS)
        structure_bonus = 0.05 if metrics["has_headers"] else 0.0
        list_bonus = 0.05 if metrics["has_lists"] else 0.0
        base = kw_score * 0.90 + structure_bonus + list_bonus

    else:
        # Unknown category: fall back to a generic length/structure score
        para_bonus = min(metrics["paragraphs"] / 5.0, 1.0) * 0.50
        word_bonus = min(metrics["word_count"] / 200.0, 1.0) * 0.50
        base = para_bonus + word_bonus

    return min(max(base, 0.0), 1.0)


def difficulty_adjusted_score(base_score: float, difficulty: int) -> float:
    """
    Apply difficulty adjustment to a base score.

    Adjustment philosophy:
        Easy   (1–3):  slight penalty — easy tasks need higher quality to earn 1.0
        Medium (4–7):  no adjustment
        Hard   (8–10): bonus — harder tasks need less to earn a good score

    Formula: adjusted = base_score * multiplier, capped at 1.0.

    Multipliers:
        difficulty 1  -> 0.85  (hardest threshold — need very strong output)
        difficulty 2  -> 0.88
        difficulty 3  -> 0.91
        difficulty 4  -> 0.94
        difficulty 5  -> 1.00  (neutral midpoint)
        difficulty 6  -> 1.06
        difficulty 7  -> 1.12
        difficulty 8  -> 1.20
        difficulty 9  -> 1.30
        difficulty 10 -> 1.40
    """
    _MULTIPLIERS = {
        1: 0.85,
        2: 0.88,
        3: 0.91,
        4: 0.94,
        5: 1.00,
        6: 1.06,
        7: 1.12,
        8: 1.20,
        9: 1.30,
        10: 1.40,
    }
    difficulty = max(1, min(10, difficulty))  # clamp to 1–10
    multiplier = _MULTIPLIERS[difficulty]
    adjusted = base_score * multiplier
    return min(max(adjusted, 0.0), 1.0)


# ---------------------------------------------------------------------------
# Main evaluation function
# ---------------------------------------------------------------------------


def evaluate_output(output: str, task_category: str, task_difficulty: int) -> float:
    """
    Evaluate the quality of Claude Code CLI output.

    Args:
        output:          Raw text output from the Claude Code CLI.
        task_category:   One of the ALL_CATEGORIES strings.
        task_difficulty: Integer 1–10 representing task difficulty.

    Returns:
        A float in [0.0, 1.0] where 1.0 is a perfect response.

    Special cases (short-circuit before category scoring):
        - Empty, "[ERROR", or "[TIMEOUT" output  -> 0.0
        - Contains "Traceback" or standalone "Error:" -> 0.1
        - Very short output (< 50 characters)    -> 0.2
    """
    # --- Special case: empty / sentinel strings ---
    stripped = output.strip() if output else ""

    if not stripped:
        return 0.0

    if stripped.startswith("[ERROR") or stripped.startswith("[TIMEOUT"):
        return 0.0

    # --- Special case: Python exceptions / errors ---
    if "Traceback" in output or re.search(r"\bError\s*:", output):
        return 0.1

    # --- Special case: very short output ---
    if len(stripped) < 50:
        return 0.2

    # --- Normal scoring path ---
    base_score = category_specific_scoring(task_category, output)
    final_score = difficulty_adjusted_score(base_score, task_difficulty)
    return round(final_score, 4)


# ---------------------------------------------------------------------------
# Self-test (run with: python evaluation.py)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    _PASS = "\033[92mPASS\033[0m"
    _FAIL = "\033[91mFAIL\033[0m"
    _failures = 0

    def _check(label: str, condition: bool) -> None:
        global _failures
        status = _PASS if condition else _FAIL
        print(f"  [{status}] {label}")
        if not condition:
            _failures += 1

    print("=" * 60)
    print("evaluation.py — self-test")
    print("=" * 60)

    # ------------------------------------------------------------------
    # 1. Special cases
    # ------------------------------------------------------------------
    print("\n--- Special cases ---")

    _check("empty string -> 0.0", evaluate_output("", "coding", 5) == 0.0)
    _check("[ERROR... -> 0.0", evaluate_output("[ERROR: claude not found]", "coding", 5) == 0.0)
    _check("[TIMEOUT -> 0.0", evaluate_output("[TIMEOUT after 300s]", "coding", 5) == 0.0)
    _check("Traceback -> 0.1", evaluate_output("Traceback (most recent call last):\n  ...", "coding", 5) == 0.1)
    _check("Error: ... -> 0.1", evaluate_output("Error: module not found\nsome text here.", "coding", 5) == 0.1)
    short_out = "Short."
    _check("very short (< 50 chars) -> 0.2", evaluate_output(short_out, "coding", 5) == 0.2)

    # ------------------------------------------------------------------
    # 2. Determinism
    # ------------------------------------------------------------------
    print("\n--- Determinism ---")
    _sample = (
        "```python\ndef two_sum(nums, target):\n    seen = {}\n"
        "    for i, v in enumerate(nums):\n        if target - v in seen:\n"
        "            return (seen[target - v], i)\n        seen[v] = i\n```\n\n"
        "The time complexity is O(n) and space complexity is O(n).\n"
        "This is more efficient than the O(n^2) brute-force approach.\n"
    )
    s1 = evaluate_output(_sample, "coding", 5)
    s2 = evaluate_output(_sample, "coding", 5)
    _check("same input -> same output (deterministic)", s1 == s2)

    # ------------------------------------------------------------------
    # 3. Return range
    # ------------------------------------------------------------------
    print("\n--- Return range (all scores in [0, 1]) ---")
    for cat in ALL_CATEGORIES:
        for diff in [1, 5, 10]:
            score = evaluate_output(_sample, cat, diff)
            _check(f"{cat} difficulty={diff} in [0,1]", 0.0 <= score <= 1.0)

    # ------------------------------------------------------------------
    # 4. Category-specific scoring differs
    # ------------------------------------------------------------------
    print("\n--- Category scoring differs ---")
    _coding_text = (
        "```python\nimport heapq\ndef solution():\n    pass\n```\n\n"
        "This function defines the algorithm. We import the required module.\n"
        "The time complexity is O(n log n). The test asserts the output.\n"
    )
    _trading_text = (
        "The RSI indicates overbought conditions above 70. Use the 20-day SMA as\n"
        "the entry signal. Set a stop-loss at 2% below entry. Position size should\n"
        "be 1% risk per trade. The risk/reward ratio is 1:3.\n"
    )
    coding_score = category_specific_scoring("coding", _coding_text)
    trading_score = category_specific_scoring("trading", _trading_text)
    # Coding text should score higher on coding; trading text on trading
    _check(
        "coding text scores higher on coding than trading",
        category_specific_scoring("coding", _coding_text) > category_specific_scoring("trading", _coding_text),
    )
    _check(
        "trading text scores higher on trading than coding",
        category_specific_scoring("trading", _trading_text) > category_specific_scoring("coding", _trading_text),
    )

    # ------------------------------------------------------------------
    # 5. Difficulty adjustment
    # ------------------------------------------------------------------
    print("\n--- Difficulty adjustment ---")
    _medium_output = (
        "Here is a comprehensive analysis of the system design.\n\n"
        "The architecture includes a service layer, database layer, and cache layer.\n"
        "Trade-offs include latency vs. consistency. The API endpoints are clearly\n"
        "defined and the schema supports all query patterns. We scale horizontally.\n"
    )
    easy_score = evaluate_output(_medium_output, "design", 1)
    medium_score = evaluate_output(_medium_output, "design", 5)
    hard_score = evaluate_output(_medium_output, "design", 10)

    _check("hard score >= medium score (difficulty bonus)", hard_score >= medium_score)
    _check("medium score >= easy score (easy threshold penalty)", medium_score >= easy_score)

    # ------------------------------------------------------------------
    # 6. Helper functions
    # ------------------------------------------------------------------
    print("\n--- Helper functions ---")

    _cb_text = "```python\nprint('hello')\n```\n\nsome text\n\n```bash\nls\n```\n"
    _check("count_code_blocks=2", count_code_blocks(_cb_text) == 2)
    _check("count_code_blocks=0 for plain text", count_code_blocks("no code here") == 0)

    _para_text = "First paragraph.\n\nSecond paragraph.\n\nThird one."
    _check("count_paragraphs=3", count_paragraphs(_para_text) == 3)
    _check("count_paragraphs=1 for single block", count_paragraphs("one block of text") == 1)

    _metrics = extract_metrics(_para_text)
    _check("extract_metrics returns dict", isinstance(_metrics, dict))
    _check("extract_metrics has 'code_blocks' key", "code_blocks" in _metrics)
    _check("extract_metrics has 'paragraphs' key", "paragraphs" in _metrics)
    _check("extract_metrics has 'word_count' key", "word_count" in _metrics)

    # ------------------------------------------------------------------
    # 7. Per-category sample outputs
    # ------------------------------------------------------------------
    print("\n--- Per-category smoke tests (score > 0.2 for real output) ---")

    _SAMPLES = {
        "coding": (
            "```python\ndef lcs(s1, s2):\n    m, n = len(s1), len(s2)\n"
            "    dp = [[0]*(n+1) for _ in range(m+1)]\n"
            "    for i in range(1, m+1):\n        for j in range(1, n+1):\n"
            "            if s1[i-1] == s2[j-1]:\n                dp[i][j] = dp[i-1][j-1]+1\n"
            "            else:\n                dp[i][j] = max(dp[i-1][j], dp[i][j-1])\n"
            "    return dp[m][n]\n```\n\n"
            "Time complexity: O(m*n), space: O(m*n).\n"
            "def test_lcs(): assert lcs('ABCBDAB','BDCAB') == 4\n"
        ),
        "analysis": (
            "The main issue is the O(n^2) time complexity of the nested loops.\n"
            "A better solution uses a hash map to achieve O(n) performance.\n"
            "Metrics: original takes ~1ms for n=1000, improved takes ~0.01ms.\n"
            "I recommend replacing the inner loop with a dictionary lookup.\n"
        ),
        "design": (
            "## Architecture\n\nThe system consists of three components:\n"
            "- API layer (REST endpoints)\n- Service layer (business logic)\n"
            "- Database layer (PostgreSQL)\n\n"
            "Trade-offs: Strong consistency vs. availability (CAP theorem).\n"
            "We cache hot data in Redis to reduce latency and scale horizontally.\n"
        ),
        "reasoning": (
            "## Proof\n\nAssume there are finitely many primes p1, p2, ..., pn.\n"
            "Consider N = p1*p2*...*pn + 1. By construction, N mod pi = 1 for all i.\n"
            "Therefore N has no prime factor in our list — a contradiction.\n"
            "Hence the number of primes is infinite. For example, 2, 3, 5, 7, 11...\n"
        ),
        "trading": (
            "Entry signal: 20-day SMA crosses above 50-day SMA (golden cross).\n"
            "Exit: price closes below 20-day SMA. Stop-loss at 2% below entry.\n"
            "Position size formula: risk_amount / (entry - stop) shares.\n"
            "RSI must be above 50 to confirm momentum. Risk/reward target: 1:3.\n"
            "Drawdown limit: 5% of account. Volume confirmation required.\n"
        ),
        "investing": (
            "DCF valuation: FCF = $100M, growth = 10% for 5 years, terminal = 3%.\n"
            "Discount rate (WACC) = 9%. Terminal value = FCF_5 * (1+g) / (r-g).\n"
            "Intrinsic value = sum of PV of FCFs + PV of terminal value.\n"
            "P/E ratio and free cash flow yield are key valuation metrics.\n"
            "Risk: high debt/equity ratio, margin compression.\n"
        ),
        "marketing": (
            "## Target Customer (ICP)\n\nRetail investors aged 25–40 seeking\n"
            "AI-powered stock screening tools.\n\n"
            "Positioning: Unlike Bloomberg Terminal, our product requires no training.\n"
            "Channels: SEO content marketing, YouTube, Reddit investment communities.\n"
            "Competitive differentiation: ease of use + real-time market data.\n"
            "Go-to-market: freemium pricing with premium conversion funnel.\n"
        ),
    }

    for cat, sample_text in _SAMPLES.items():
        score = evaluate_output(sample_text, cat, 5)
        _check(f"{cat}: score > 0.2 for relevant output", score > 0.2)
        print(f"    {cat:12s} score = {score:.4f}")

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    if _failures == 0:
        print(f"All tests passed.")
    else:
        print(f"{_failures} test(s) FAILED.")
    print("=" * 60)

    sys.exit(0 if _failures == 0 else 1)
