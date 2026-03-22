"""
tasks.py — Research Task Pool for autoresearch agent.

Provides a pool of diverse research challenges across 7 categories:
coding, analysis, design, reasoning, trading, investing, marketing.

Each task has a unique ID, category, difficulty (1-10), prompt, and
success criteria. Tasks can be formatted for Claude Code CLI via
to_claude_prompt().
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Category constants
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
# Data class
# ---------------------------------------------------------------------------

@dataclass
class ResearchTask:
    """A single research challenge for the autoresearch agent."""

    task_id: str
    category: str
    prompt: str
    success_criteria: list[str]
    difficulty: int  # 1-10
    max_time_seconds: int = 300

    def __post_init__(self):
        if not 1 <= self.difficulty <= 10:
            raise ValueError(f"difficulty must be 1-10, got {self.difficulty}")
        if self.category not in ALL_CATEGORIES:
            raise ValueError(f"Unknown category: {self.category!r}")

    def difficulty_label(self) -> str:
        """Return human-readable difficulty label."""
        if self.difficulty <= 3:
            return "Easy"
        elif self.difficulty <= 7:
            return "Medium"
        else:
            return "Hard"

    def to_claude_prompt(self) -> str:
        """Return a formatted prompt string suitable for Claude Code CLI."""
        criteria_lines = "\n".join(
            f"  {i + 1}. {c}" for i, c in enumerate(self.success_criteria)
        )
        return (
            f"# Research Task: {self.task_id}\n"
            f"Category: {self.category} | Difficulty: {self.difficulty}/10 ({self.difficulty_label()}) | "
            f"Time budget: {self.max_time_seconds}s\n\n"
            f"## Task\n{self.prompt}\n\n"
            f"## Success Criteria\n{criteria_lines}\n"
        )


# ---------------------------------------------------------------------------
# Task pool definitions
# ---------------------------------------------------------------------------

CODING_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="coding-001",
        category=CATEGORY_CODING,
        prompt=(
            "Implement the Longest Common Subsequence (LCS) algorithm in Python. "
            "Provide both a naive recursive version and a dynamic-programming version. "
            "Include complexity analysis (time and space) for each and a worked example."
        ),
        success_criteria=[
            "Naive recursive implementation is correct",
            "DP implementation runs in O(m*n) time and O(m*n) space",
            "Time and space complexities are clearly stated",
            "At least one worked example is shown with expected output",
        ],
        difficulty=4,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="coding-002",
        category=CATEGORY_CODING,
        prompt=(
            "Implement a min-heap data structure in Python from scratch (no heapq). "
            "Support insert, extract_min, and peek operations. "
            "Analyze the time complexity of each operation and demonstrate with a test sequence."
        ),
        success_criteria=[
            "All three operations are implemented correctly",
            "Heap property is maintained after every insert and extract",
            "Complexity analysis is provided for each operation",
            "A test sequence demonstrates correctness",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="coding-003",
        category=CATEGORY_CODING,
        prompt=(
            "Write a Python function that detects a cycle in a directed graph using "
            "depth-first search. The graph is given as an adjacency list. "
            "Return True if a cycle exists, False otherwise. Include edge cases."
        ),
        success_criteria=[
            "Correctly returns True for a graph with a cycle",
            "Correctly returns False for a DAG",
            "Handles empty graph and single-node graph",
            "Explains the coloring / visited-state approach used",
        ],
        difficulty=5,
        max_time_seconds=240,
    ),
    ResearchTask(
        task_id="coding-004",
        category=CATEGORY_CODING,
        prompt=(
            "Implement a basic LRU (Least Recently Used) cache in Python supporting "
            "get(key) and put(key, value) operations, both in O(1) time. "
            "Use only built-in data structures."
        ),
        success_criteria=[
            "get and put both operate in O(1) amortized time",
            "Eviction policy is correct: least recently used item is evicted first",
            "A demonstration shows correct eviction behavior",
            "Implementation is clear and well-commented",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
    ResearchTask(
        task_id="coding-005",
        category=CATEGORY_CODING,
        prompt=(
            "Implement a trie (prefix tree) in Python with insert, search, and "
            "starts_with methods. Then use it to implement an autocomplete function "
            "that returns all words in the trie that share a given prefix."
        ),
        success_criteria=[
            "insert, search, and starts_with are correct",
            "autocomplete returns all matching words",
            "Demonstrated with a set of at least 8 words",
            "Time complexity of each operation is explained",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
]

ANALYSIS_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="analysis-001",
        category=CATEGORY_ANALYSIS,
        prompt=(
            "Review the following Python function for correctness, readability, and "
            "performance. The function is supposed to return the two numbers in a list "
            "that sum to a target value:\n\n"
            "```python\n"
            "def two_sum(nums, target):\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(len(nums)):\n"
            "            if nums[i] + nums[j] == target and i != j:\n"
            "                return (i, j)\n"
            "    return None\n"
            "```\n\n"
            "Identify all bugs, performance issues, and suggest an improved O(n) version."
        ),
        success_criteria=[
            "Identifies the O(n^2) complexity of the original",
            "Catches the bug where i == j could yield false positives",
            "Provides a correct O(n) hash-map solution",
            "Explains the trade-off between time and space in the improved version",
        ],
        difficulty=3,
        max_time_seconds=180,
    ),
    ResearchTask(
        task_id="analysis-002",
        category=CATEGORY_ANALYSIS,
        prompt=(
            "A Python web service is slow under load. Describe a systematic process for "
            "identifying and resolving performance bottlenecks. Cover: profiling tools, "
            "common Python-specific issues (GIL, I/O blocking, N+1 queries), and "
            "concrete remediation steps."
        ),
        success_criteria=[
            "Names at least two Python profiling tools (e.g., cProfile, py-spy)",
            "Explains the GIL and when it matters",
            "Covers I/O-bound vs CPU-bound diagnosis",
            "Provides at least three concrete remediation strategies",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="analysis-003",
        category=CATEGORY_ANALYSIS,
        prompt=(
            "Analyze the following sorting algorithm implementation and identify whether "
            "it is correct, what its time and space complexity is, and whether there is "
            "a more efficient alternative for the described use case (nearly sorted data):\n\n"
            "```python\n"
            "def sort_data(arr):\n"
            "    for i in range(len(arr)):\n"
            "        for j in range(len(arr) - 1):\n"
            "            if arr[j] > arr[j+1]:\n"
            "                arr[j], arr[j+1] = arr[j+1], arr[j]\n"
            "    return arr\n"
            "```"
        ),
        success_criteria=[
            "Correctly identifies the algorithm as Bubble Sort",
            "States O(n^2) time complexity and O(1) space",
            "Recommends Insertion Sort or Timsort for nearly sorted data with justification",
            "Notes any missing edge cases (empty list, single element)",
        ],
        difficulty=2,
        max_time_seconds=180,
    ),
    ResearchTask(
        task_id="analysis-004",
        category=CATEGORY_ANALYSIS,
        prompt=(
            "Design a comprehensive testing strategy for a REST API endpoint that "
            "creates a new user account. Cover unit tests, integration tests, security "
            "tests, and performance tests. Provide example test cases for each category."
        ),
        success_criteria=[
            "At least two unit test examples are given",
            "Integration test covers database interaction",
            "Security tests include input validation and rate-limiting",
            "Performance test defines a measurable acceptance criterion",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="analysis-005",
        category=CATEGORY_ANALYSIS,
        prompt=(
            "You are given a memory usage report showing a Python process that grows "
            "from 200 MB to 4 GB over 24 hours without restarting. Diagnose the most "
            "likely causes of the memory leak and propose a structured investigation "
            "plan with specific tools and commands."
        ),
        success_criteria=[
            "Identifies at least three common Python memory leak causes",
            "Names relevant tools (e.g., tracemalloc, memory_profiler, objgraph)",
            "Proposes a step-by-step investigation plan",
            "Suggests at least one code-level mitigation pattern",
        ],
        difficulty=7,
        max_time_seconds=360,
    ),
]

DESIGN_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="design-001",
        category=CATEGORY_DESIGN,
        prompt=(
            "Design a token-bucket rate-limiting system for a public REST API that "
            "must handle 10,000 requests per second across 100 servers. Describe the "
            "data model, storage layer, and algorithm. Address consistency and "
            "failure-mode behavior."
        ),
        success_criteria=[
            "Token bucket algorithm is correctly described",
            "Explains how distributed state is managed (e.g., Redis)",
            "Addresses what happens when the rate-limit store is unavailable",
            "Identifies at least one trade-off in the chosen approach",
        ],
        difficulty=7,
        max_time_seconds=420,
    ),
    ResearchTask(
        task_id="design-002",
        category=CATEGORY_DESIGN,
        prompt=(
            "Design a URL shortening service (like bit.ly) that must handle 100M URLs "
            "and 1B redirects per month. Include: API design, data model, short-code "
            "generation strategy, caching layer, and how you would scale each component."
        ),
        success_criteria=[
            "API endpoints are clearly defined (create, redirect, analytics)",
            "Short-code generation approach is explained and collision-resistant",
            "Caching strategy reduces database read load",
            "Horizontal scaling approach is described for at least one component",
        ],
        difficulty=6,
        max_time_seconds=420,
    ),
    ResearchTask(
        task_id="design-003",
        category=CATEGORY_DESIGN,
        prompt=(
            "Design the schema and access patterns for a time-series database storing "
            "stock price tick data (symbol, timestamp, price, volume). The system must "
            "support: latest price lookup, range queries, and aggregation (OHLCV candles). "
            "Justify your storage technology choice."
        ),
        success_criteria=[
            "Schema supports all three query types",
            "Indexing strategy is justified",
            "Aggregation approach for OHLCV candles is described",
            "A specific storage technology is recommended with reasons",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
    ResearchTask(
        task_id="design-004",
        category=CATEGORY_DESIGN,
        prompt=(
            "Design an event-driven architecture for a trading platform that must "
            "process order book updates, execute trades, send confirmations, and update "
            "portfolio positions — all with low latency. Define the event types, "
            "message bus, and service boundaries."
        ),
        success_criteria=[
            "At least four distinct event types are defined",
            "Message bus technology is chosen and justified",
            "Service boundaries are clearly drawn with responsibilities",
            "Latency considerations are addressed",
        ],
        difficulty=8,
        max_time_seconds=480,
    ),
    ResearchTask(
        task_id="design-005",
        category=CATEGORY_DESIGN,
        prompt=(
            "Explain the CAP theorem and describe how it applies to the design of a "
            "distributed order management system for a stock brokerage. Which guarantees "
            "are non-negotiable, and what consistency model would you choose?"
        ),
        success_criteria=[
            "CAP theorem is correctly explained",
            "Applies it to the order management domain concretely",
            "States which of C/A/P is sacrificed and why",
            "Recommends a specific consistency model (e.g., linearizability, eventual)",
        ],
        difficulty=8,
        max_time_seconds=360,
    ),
]

REASONING_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="reasoning-001",
        category=CATEGORY_REASONING,
        prompt=(
            "Explain the TCP three-way handshake step by step. Include what each packet "
            "contains (SYN, SYN-ACK, ACK), why three steps are necessary (rather than two "
            "or four), and what can go wrong at each step."
        ),
        success_criteria=[
            "All three steps are correctly described",
            "Explains why two steps are insufficient",
            "Identifies at least one failure mode per step",
            "Uses correct TCP terminology throughout",
        ],
        difficulty=2,
        max_time_seconds=180,
    ),
    ResearchTask(
        task_id="reasoning-002",
        category=CATEGORY_REASONING,
        prompt=(
            "Prove that the number of prime numbers is infinite using Euclid's proof. "
            "Then explain the practical implication of this for cryptography, specifically "
            "for RSA key generation."
        ),
        success_criteria=[
            "Euclid's proof is correctly stated and explained",
            "The logical structure (proof by contradiction) is clear",
            "The link to RSA key generation is accurate",
            "Explains why large primes matter for security",
        ],
        difficulty=4,
        max_time_seconds=240,
    ),
    ResearchTask(
        task_id="reasoning-003",
        category=CATEGORY_REASONING,
        prompt=(
            "Explain the difference between P, NP, NP-Complete, and NP-Hard problem "
            "classes. Give one concrete example of a problem in each class and explain "
            "why the P vs NP question matters to real-world computing."
        ),
        success_criteria=[
            "All four classes are correctly defined",
            "A concrete, correct example is given for each class",
            "The P vs NP question is accurately framed",
            "A real-world implication is stated (e.g., cryptography, optimization)",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="reasoning-004",
        category=CATEGORY_REASONING,
        prompt=(
            "Explain Bayes' theorem intuitively and mathematically. Then apply it to "
            "a trading scenario: given that a stock has historically gapped up 30% of "
            "mornings after earnings, and today is an earnings day, calculate the "
            "probability that the stock gaps up given it is in an uptrend (uptrend occurs "
            "60% of the time, and gap-ups occur on 50% of uptrend days)."
        ),
        success_criteria=[
            "Bayes' theorem is correctly stated with formula",
            "Intuitive explanation is provided",
            "The trading scenario is set up as a proper Bayesian problem",
            "Numerical answer is computed correctly",
        ],
        difficulty=6,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="reasoning-005",
        category=CATEGORY_REASONING,
        prompt=(
            "Analyze the time and space complexity of merge sort, quicksort, and "
            "Timsort. For each, provide best/average/worst case analysis and explain "
            "why Python's built-in sort uses Timsort instead of pure quicksort."
        ),
        success_criteria=[
            "Correct best/average/worst complexities for all three algorithms",
            "Space complexity is addressed for each",
            "Explains Timsort's adaptive behavior on real-world data",
            "States why quicksort's O(n^2) worst case is unacceptable for a standard library",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
]

TRADING_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="trading-001",
        category=CATEGORY_TRADING,
        prompt=(
            "Describe a momentum trading strategy using the 20-day and 50-day simple "
            "moving averages (SMA). Define entry rules, exit rules, position sizing, "
            "and stop-loss placement. Discuss the main risks of momentum strategies "
            "and how to mitigate whipsaws."
        ),
        success_criteria=[
            "Entry and exit rules are clearly defined",
            "Position sizing method is specified",
            "Stop-loss placement is described",
            "At least two momentum-specific risks are identified with mitigations",
        ],
        difficulty=4,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="trading-002",
        category=CATEGORY_TRADING,
        prompt=(
            "Explain how the Relative Strength Index (RSI) is calculated and how traders "
            "use it to identify overbought and oversold conditions. Provide a concrete "
            "trade example using RSI divergence as a signal, and discuss its limitations."
        ),
        success_criteria=[
            "RSI calculation formula is correctly stated",
            "Overbought (>70) and oversold (<30) thresholds are explained",
            "A divergence-based trade example is given",
            "At least two limitations of RSI as a standalone indicator are discussed",
        ],
        difficulty=3,
        max_time_seconds=240,
    ),
    ResearchTask(
        task_id="trading-003",
        category=CATEGORY_TRADING,
        prompt=(
            "Design a risk management framework for a retail day trader with a $50,000 "
            "account. Define: maximum daily loss limit, per-trade risk percentage, "
            "position sizing formula, and rules for when to stop trading for the day. "
            "Justify each parameter with reasoning."
        ),
        success_criteria=[
            "Daily loss limit is defined and justified",
            "Per-trade risk percentage is specified (e.g., 1-2% rule)",
            "Position size formula accounts for entry price and stop distance",
            "Clear rules define when to halt trading",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="trading-004",
        category=CATEGORY_TRADING,
        prompt=(
            "Compare mean-reversion and trend-following trading strategies. Describe "
            "the market conditions where each performs best, typical indicators used, "
            "and how to detect a regime change so a system can switch between strategies."
        ),
        success_criteria=[
            "Mean-reversion and trend-following are correctly contrasted",
            "Market conditions favoring each are identified",
            "Typical indicators for each approach are named",
            "A method for detecting regime changes is described",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
    ResearchTask(
        task_id="trading-005",
        category=CATEGORY_TRADING,
        prompt=(
            "Explain the concept of backtesting a trading strategy, including common "
            "pitfalls such as look-ahead bias, survivorship bias, and overfitting. "
            "Describe how walk-forward optimization addresses some of these problems "
            "and what metrics to use to evaluate strategy robustness."
        ),
        success_criteria=[
            "Look-ahead bias is correctly defined with an example",
            "Survivorship bias is correctly explained",
            "Overfitting / curve-fitting is addressed",
            "Walk-forward optimization process is described",
            "At least three evaluation metrics are named (e.g., Sharpe, max drawdown, profit factor)",
        ],
        difficulty=7,
        max_time_seconds=360,
    ),
]

INVESTING_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="investing-001",
        category=CATEGORY_INVESTING,
        prompt=(
            "Explain how to calculate the intrinsic value of a stock using the "
            "Discounted Cash Flow (DCF) model. Walk through each input (FCF, growth "
            "rate, terminal value, discount rate), and compute a simplified example "
            "for a company with $100M FCF growing at 10% for 5 years, then 3% "
            "perpetually, using a 9% discount rate."
        ),
        success_criteria=[
            "DCF methodology is correctly explained",
            "All four key inputs are defined",
            "Numerical example produces a correct present value",
            "Limitations of DCF are mentioned",
        ],
        difficulty=5,
        max_time_seconds=360,
    ),
    ResearchTask(
        task_id="investing-002",
        category=CATEGORY_INVESTING,
        prompt=(
            "Describe an investment due-diligence checklist for evaluating a small-cap "
            "technology stock. Cover: financial health metrics, competitive moat "
            "assessment, management quality indicators, and key risk factors. "
            "Prioritize the top 5 most important checks."
        ),
        success_criteria=[
            "Financial health section covers at least three metrics (e.g., debt/equity, FCF, margins)",
            "Moat assessment includes at least two moat types",
            "Management quality section includes specific red flags to watch",
            "Top 5 checks are explicitly ranked and justified",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="investing-003",
        category=CATEGORY_INVESTING,
        prompt=(
            "Explain the concept of portfolio diversification using Modern Portfolio "
            "Theory (MPT). Define the efficient frontier, the role of correlation "
            "between assets, and how adding a negatively correlated asset can reduce "
            "portfolio risk without reducing expected return."
        ),
        success_criteria=[
            "MPT and the efficient frontier are correctly described",
            "Correlation's role in diversification is explained",
            "A concrete example shows how negative correlation reduces variance",
            "The concept of the Sharpe ratio is introduced in context",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
    ResearchTask(
        task_id="investing-004",
        category=CATEGORY_INVESTING,
        prompt=(
            "Analyze the key differences between value investing and growth investing. "
            "For each approach, describe: valuation metrics used, typical holding period, "
            "risk profile, and famous practitioners. Then explain which market environments "
            "historically favor each style."
        ),
        success_criteria=[
            "Value and growth approaches are clearly distinguished",
            "At least two valuation metrics per style are named",
            "A famous practitioner is correctly associated with each",
            "Market environment analysis is supported with reasoning",
        ],
        difficulty=4,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="investing-005",
        category=CATEGORY_INVESTING,
        prompt=(
            "Explain how to read and interpret a company's 10-K filing for investment "
            "purposes. Identify the five most important sections an investor should focus "
            "on, what red flags to look for in each section, and how the MD&A section "
            "can reveal management's true view of the business."
        ),
        success_criteria=[
            "Five key 10-K sections are identified and described",
            "At least one red flag per section is noted",
            "MD&A analysis guidance is specific and actionable",
            "Explains how to cross-reference sections to spot inconsistencies",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
]

MARKETING_TASKS: list[ResearchTask] = [
    ResearchTask(
        task_id="marketing-001",
        category=CATEGORY_MARKETING,
        prompt=(
            "Research the ideal target customer profile (ICP) for a B2B SaaS product "
            "that automates compliance reporting for mid-market financial services firms. "
            "Define: company size, job titles, pain points, budget authority, and buying "
            "triggers. Suggest three channels to reach this audience."
        ),
        success_criteria=[
            "Company size and industry are clearly scoped",
            "At least two relevant job titles are identified with their pain points",
            "Budget authority and procurement process are addressed",
            "Three specific, justified channels are recommended",
        ],
        difficulty=4,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="marketing-002",
        category=CATEGORY_MARKETING,
        prompt=(
            "Write a positioning statement for an AI-powered stock screener aimed at "
            "retail investors. Follow the classic positioning template: "
            "'For [target customer] who [need], [product] is a [category] that [benefit]. "
            "Unlike [competitor], [product] [key differentiator].' "
            "Then explain the strategic choices behind each element."
        ),
        success_criteria=[
            "Positioning statement follows the template correctly",
            "Target customer and need are specific (not generic)",
            "Key differentiator is concrete and credible",
            "Strategic rationale explains each choice",
        ],
        difficulty=4,
        max_time_seconds=240,
    ),
    ResearchTask(
        task_id="marketing-003",
        category=CATEGORY_MARKETING,
        prompt=(
            "Design a content marketing strategy for a financial education platform "
            "targeting beginner investors aged 25-40. Define: content pillars, "
            "distribution channels, content cadence, and one lead-generation asset "
            "(e.g., a lead magnet). Explain how to measure success."
        ),
        success_criteria=[
            "At least three content pillars are defined",
            "Distribution channels match the target demographic",
            "Content cadence is realistic and specific",
            "Lead magnet idea is concrete and valuable to the audience",
            "At least two measurable success metrics are named",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="marketing-004",
        category=CATEGORY_MARKETING,
        prompt=(
            "Explain how to conduct a competitive analysis for a new algorithmic trading "
            "platform entering a market with established players (e.g., TradeStation, "
            "Interactive Brokers, Alpaca). Define the framework, key dimensions to "
            "compare, and how to identify a defensible market niche."
        ),
        success_criteria=[
            "A structured competitive analysis framework is described",
            "At least five comparison dimensions are defined",
            "At least two named competitors are analyzed on those dimensions",
            "A specific niche opportunity is identified with reasoning",
        ],
        difficulty=5,
        max_time_seconds=300,
    ),
    ResearchTask(
        task_id="marketing-005",
        category=CATEGORY_MARKETING,
        prompt=(
            "Describe a go-to-market (GTM) strategy for launching a newsletter-based "
            "investment research service targeting high-net-worth individual investors. "
            "Cover: pricing model, launch sequence, referral mechanics, and how to "
            "build credibility from zero subscribers."
        ),
        success_criteria=[
            "Pricing model is defined with a rationale",
            "Launch sequence has at least three distinct phases",
            "Referral mechanics are concrete (not just 'use referrals')",
            "Credibility-building plan addresses the cold-start problem",
        ],
        difficulty=6,
        max_time_seconds=360,
    ),
]


# ---------------------------------------------------------------------------
# Master task registry
# ---------------------------------------------------------------------------

_ALL_TASKS: list[ResearchTask] = (
    CODING_TASKS
    + ANALYSIS_TASKS
    + DESIGN_TASKS
    + REASONING_TASKS
    + TRADING_TASKS
    + INVESTING_TASKS
    + MARKETING_TASKS
)

_TASKS_BY_ID: dict[str, ResearchTask] = {t.task_id: t for t in _ALL_TASKS}
_TASKS_BY_CATEGORY: dict[str, list[ResearchTask]] = {cat: [] for cat in ALL_CATEGORIES}
for _t in _ALL_TASKS:
    _TASKS_BY_CATEGORY[_t.category].append(_t)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_task(task_id: str, category: Optional[str] = None) -> ResearchTask:
    """
    Return a ResearchTask by task_id.

    If task_id is found in the registry, return it directly (category is ignored).
    If task_id is not found but category is provided, return a random task from
    that category (useful for generating novel task IDs not in the fixed pool).
    If neither resolves, raise ValueError.
    """
    if task_id in _TASKS_BY_ID:
        return _TASKS_BY_ID[task_id]

    if category is not None:
        if category not in _TASKS_BY_CATEGORY:
            raise ValueError(
                f"Unknown category {category!r}. Valid categories: {ALL_CATEGORIES}"
            )
        pool = _TASKS_BY_CATEGORY[category]
        if not pool:
            raise ValueError(f"No tasks available for category {category!r}")
        chosen = random.choice(pool)
        # Return a copy with the requested task_id stamped on it
        return ResearchTask(
            task_id=task_id,
            category=chosen.category,
            prompt=chosen.prompt,
            success_criteria=chosen.success_criteria,
            difficulty=chosen.difficulty,
            max_time_seconds=chosen.max_time_seconds,
        )

    raise ValueError(
        f"task_id {task_id!r} not found and no category provided to fall back on."
    )


def get_task_by_difficulty(difficulty: int) -> ResearchTask:
    """
    Return a random task whose difficulty matches the requested level exactly.
    Raises ValueError if no task with that difficulty exists.
    """
    if not 1 <= difficulty <= 10:
        raise ValueError(f"difficulty must be 1-10, got {difficulty}")

    matches = [t for t in _ALL_TASKS if t.difficulty == difficulty]
    if not matches:
        raise ValueError(f"No tasks with difficulty={difficulty} in the pool.")
    return random.choice(matches)


def get_random_task(category: Optional[str] = None) -> ResearchTask:
    """
    Return a uniformly random task from the full pool, or from a specific
    category if provided.
    """
    if category is not None:
        if category not in _TASKS_BY_CATEGORY:
            raise ValueError(
                f"Unknown category {category!r}. Valid categories: {ALL_CATEGORIES}"
            )
        pool = _TASKS_BY_CATEGORY[category]
        if not pool:
            raise ValueError(f"No tasks in category {category!r}")
        return random.choice(pool)
    return random.choice(_ALL_TASKS)


# ---------------------------------------------------------------------------
# Quick self-test (run with: python tasks.py)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print(f"Total tasks in pool: {len(_ALL_TASKS)}")
    print("=" * 60)

    # 1. Show one task from each category
    print("\n--- One task per category ---")
    for cat in ALL_CATEGORIES:
        task = get_random_task(category=cat)
        print(f"\n[{cat.upper()}]")
        print(task.to_claude_prompt())

    # 2. Difficulty distribution
    print("\n--- Difficulty distribution ---")
    from collections import Counter
    dist = Counter(t.difficulty for t in _ALL_TASKS)
    for d in sorted(dist):
        label = ResearchTask.__new__(ResearchTask)
        # quick label lookup without constructing full object
        lbl = "Easy" if d <= 3 else ("Medium" if d <= 7 else "Hard")
        print(f"  Difficulty {d:2d} ({lbl:6s}): {dist[d]} task(s)")

    # 3. generate_task by known ID
    print("\n--- generate_task by ID ---")
    t = generate_task("trading-003")
    print(f"Retrieved: {t.task_id} | {t.category} | difficulty {t.difficulty}")

    # 4. generate_task with unknown ID + category fallback
    print("\n--- generate_task fallback ---")
    t2 = generate_task("custom-xyz", category="investing")
    print(f"Generated: {t2.task_id} | {t2.category} | difficulty {t2.difficulty}")

    # 5. get_task_by_difficulty
    print("\n--- get_task_by_difficulty ---")
    for d in [2, 5, 8]:
        try:
            t3 = get_task_by_difficulty(d)
            print(f"  Difficulty {d}: {t3.task_id}")
        except ValueError as e:
            print(f"  Difficulty {d}: {e}")

    print("\nAll checks passed.")
