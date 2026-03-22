"""
research.py — Main Research Runner for autoresearch agent.

Orchestrates the autonomous research loop:
  1. Generate a research task (from tasks.py)
  2. Run Claude Code CLI with the task prompt
  3. Evaluate the output (using evaluation.py)
  4. Log results to results.json and results.tsv
  5. Return a ResearchResult for downstream processing

Usage:
    uv run research.py
"""

from __future__ import annotations

import json
import signal
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import evaluation
import tasks as task_module
from config import get_autonomy_level, get_logging_level
from session import SessionManager


# ---------------------------------------------------------------------------
# Paths and Session State
# ---------------------------------------------------------------------------

_RESULTS_JSON = Path(__file__).parent / "results.json"
_RESULTS_TSV = Path(__file__).parent / "results.tsv"
_SESSION_JSON = Path(__file__).parent / "session.json"

# TSV header written once when file doesn't exist
_TSV_HEADER = "timestamp\ttask_id\tcategory\tdifficulty\tscore\tstatus\tdecision\terror_or_note\n"

# Global session manager (initialized in main)
_SESSION_MANAGER: Optional[SessionManager] = None
_SCHEDULER_INSTANCE: Optional[object] = None  # Reference to running scheduler if any


# ---------------------------------------------------------------------------
# ResearchResult dataclass
# ---------------------------------------------------------------------------


@dataclass
class ResearchResult:
    """Full record of a single research experiment run."""

    task_id: str
    task_category: str
    task_difficulty: int
    timestamp: str                   # ISO 8601
    execution_time: float            # seconds
    max_time_budget: int             # seconds (from task)
    claude_output: str               # truncated to 1000 chars for log
    output_length: int               # full length before truncation
    success_score: float             # 0.0–1.0
    error: Optional[str]             # None on success
    status: str                      # "RUNNING" | "COMPLETE" | "ERROR"
    decision: Optional[str] = None   # "KEEP" | "DISCARD" | None (before agent decision)

    def to_dict(self) -> dict:
        """Return a JSON-serialisable dict of all fields."""
        return asdict(self)

    def summary_line(self) -> str:
        """Return a one-line human-readable summary."""
        decision_str = f" | decision={self.decision}" if self.decision else ""
        return (
            f"[{self.status}] {self.task_id} | category={self.task_category} "
            f"| difficulty={self.task_difficulty} | score={self.success_score:.4f} "
            f"| time={self.execution_time:.1f}s | output_len={self.output_length}{decision_str}"
        )


# ---------------------------------------------------------------------------
# run_claude_task
# ---------------------------------------------------------------------------


def run_claude_task(
    task_prompt: str,
    timeout_seconds: int = 300,
) -> tuple[str, float]:
    """
    Execute Claude Code CLI with *task_prompt* fed via stdin.

    Returns:
        (output_text, elapsed_seconds)

    The output_text is the combined stdout+stderr from the process.
    On timeout:  returns ("[TIMEOUT after <n>s]", elapsed)
    On any error: returns ("[ERROR: <message>]", elapsed)
    """
    start = time.monotonic()

    try:
        result = subprocess.run(
            ["claude", "--print", "--output-format", "text"],
            input=task_prompt,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            encoding="utf-8",
            errors="replace",
        )
        elapsed = time.monotonic() - start

        # Combine stdout and stderr; prefer stdout if present
        output = result.stdout or ""
        if result.stderr:
            output = output + ("\n" + result.stderr if output else result.stderr)

        return output.strip(), elapsed

    except subprocess.TimeoutExpired:
        elapsed = time.monotonic() - start
        return f"[TIMEOUT after {int(elapsed)}s]", elapsed

    except FileNotFoundError:
        elapsed = time.monotonic() - start
        return "[ERROR: claude CLI not found — is it installed and on PATH?]", elapsed

    except Exception as exc:  # noqa: BLE001
        elapsed = time.monotonic() - start
        return f"[ERROR: {exc}]", elapsed


# ---------------------------------------------------------------------------
# Logging helpers
# ---------------------------------------------------------------------------


def _append_tsv(result: ResearchResult) -> None:
    """Append one row to results.tsv, writing the header if the file is new."""
    write_header = not _RESULTS_TSV.exists() or _RESULTS_TSV.stat().st_size == 0
    with _RESULTS_TSV.open("a", encoding="utf-8") as fh:
        if write_header:
            fh.write(_TSV_HEADER)
        error_col = result.error or ""
        decision_col = result.decision or ""
        fh.write(
            f"{result.timestamp}\t{result.task_id}\t{result.task_category}\t"
            f"{result.task_difficulty}\t{result.success_score}\t"
            f"{result.status}\t{decision_col}\t{error_col}\n"
        )


def _save_json(result: ResearchResult) -> None:
    """
    Save the full ResearchResult to results.json.

    If the file already exists and contains a JSON array, append to it.
    If it contains a single object, convert to array then append.
    Otherwise, create a new array.
    """
    new_entry = result.to_dict()

    existing: list[dict] = []
    if _RESULTS_JSON.exists() and _RESULTS_JSON.stat().st_size > 0:
        try:
            raw = json.loads(_RESULTS_JSON.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                existing = raw
            elif isinstance(raw, dict):
                existing = [raw]
        except json.JSONDecodeError:
            existing = []

    existing.append(new_entry)
    _RESULTS_JSON.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Signal Handlers for Graceful Shutdown
# ---------------------------------------------------------------------------


def _handle_shutdown(signum: int, frame: object) -> None:
    """
    Handle shutdown signals (SIGTERM, SIGINT) gracefully.

    Saves session state and stops the scheduler if running, then exits cleanly.

    Args:
        signum: Signal number (SIGTERM=15, SIGINT=2)
        frame: Current stack frame
    """
    print("\n[SHUTDOWN] Received termination signal. Saving session...")

    # Save session state
    if _SESSION_MANAGER is not None:
        _SESSION_MANAGER.session["total_runtime"] = _SESSION_MANAGER.get_runtime()
        _SESSION_MANAGER.save_session()

    # Stop scheduler if running
    if _SCHEDULER_INSTANCE is not None:
        try:
            if hasattr(_SCHEDULER_INSTANCE, "scheduler") and _SCHEDULER_INSTANCE.scheduler.running:
                _SCHEDULER_INSTANCE.stop()
        except Exception as e:
            print(f"[SHUTDOWN] Error stopping scheduler: {e}", file=sys.stderr)

    print("[SHUTDOWN] Complete. Exiting.")
    sys.exit(0)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main() -> ResearchResult:
    """
    Orchestrate one full research loop iteration.

    Steps:
      0. Initialize session manager and signal handlers
      1. Initialize scheduler (if enabled in config)
      2. Initialize agent with config settings
      3. Generate a unique task ID + pick a random task
      4. Run Claude Code CLI
      5. Evaluate output
      6. Build ResearchResult
      7. Agent decides KEEP/DISCARD
      8. Print summary
      9. Persist to results.json and results.tsv
      10. Update session state and save
      11. Check if agent should suggest modifications (every 20 results)
      12. Return ResearchResult

    If scheduler is enabled, this function runs in a loop via APScheduler.
    Otherwise, executes a single research iteration and returns.
    """
    # --- 0. Initialize session manager and signal handlers ---
    global _SESSION_MANAGER, _SCHEDULER_INSTANCE
    _SESSION_MANAGER = SessionManager(session_file=_SESSION_JSON)

    # Register signal handlers for graceful shutdown (only on first call)
    if not hasattr(main, "_signals_registered"):
        main._signals_registered = True  # type: ignore
        signal.signal(signal.SIGTERM, _handle_shutdown)
        signal.signal(signal.SIGINT, _handle_shutdown)
        print("[SIGNAL] Graceful shutdown handlers registered")

    # --- 0b. Check if running under scheduler ---
    import yaml
    config_path = Path(__file__).parent / "config.yaml"
    scheduler_config = {}
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as fh:
            raw_config = yaml.safe_load(fh) or {}
        scheduler_config = raw_config.get("scheduler", {})

    # If this is the first call and scheduler is enabled, initialize and start it
    if scheduler_config.get("enabled", False) and not hasattr(main, "_scheduler_started"):
        main._scheduler_started = True  # type: ignore
        from scheduler import ResearchScheduler

        scheduler = ResearchScheduler(config_path=config_path)
        _SCHEDULER_INSTANCE = scheduler  # Store reference for shutdown handler
        try:
            scheduler.start()
            print("[SCHEDULER] Scheduler started. Running research tasks...")
            # Keep the process alive while scheduler runs
            try:
                while scheduler.scheduler.running:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n[SCHEDULER] Received interrupt. Initiating graceful shutdown...")
                scheduler.stop()
                print("[SCHEDULER] Graceful shutdown complete.")
                sys.exit(0)
        except Exception as e:
            print(f"[SCHEDULER] Failed to start scheduler: {e}", file=sys.stderr)
            sys.exit(1)

    # --- 0. Initialize agent with config ---
    # Import here to avoid circular imports
    from agent import Agent
    autonomy_level = get_autonomy_level()
    agent = Agent(autonomy_level=autonomy_level)

    # Apply logging verbosity from config
    logging_level = get_logging_level()
    if logging_level == "quiet":
        import logging
        logging.getLogger().setLevel(logging.ERROR)
    elif logging_level == "verbose":
        import logging
        logging.getLogger().setLevel(logging.DEBUG)

    # --- 1. Generate task ---
    now_ts = datetime.now(tz=timezone.utc)
    task_id = f"exp_{int(now_ts.timestamp())}"
    timestamp_iso = now_ts.isoformat(timespec="seconds")

    task: Optional[task_module.ResearchTask] = None
    task_error: Optional[str] = None

    try:
        task = task_module.get_random_task()
        # Stamp the runtime task_id onto the task for traceability
        task = task_module.ResearchTask(
            task_id=task_id,
            category=task.category,
            prompt=task.prompt,
            success_criteria=task.success_criteria,
            difficulty=task.difficulty,
            max_time_seconds=task.max_time_seconds,
        )
    except Exception as exc:  # noqa: BLE001
        task_error = f"Task generation failed: {exc}"
        print(f"[ERROR] {task_error}", file=sys.stderr)

    if task is None:
        # Cannot proceed without a task — return an ERROR result
        result = ResearchResult(
            task_id=task_id,
            task_category="unknown",
            task_difficulty=0,
            timestamp=timestamp_iso,
            execution_time=0.0,
            max_time_budget=0,
            claude_output="",
            output_length=0,
            success_score=0.0,
            error=task_error,
            status="ERROR",
            decision=None,
        )
        _append_tsv(result)
        _save_json(result)
        return result

    # --- 2. Run Claude Code CLI ---
    print(f"\nRunning task: {task_id}  [{task.category} / difficulty {task.difficulty}]")
    print(f"Time budget : {task.max_time_seconds}s")
    print("-" * 60)

    claude_output, elapsed = run_claude_task(
        task.to_claude_prompt(),
        timeout_seconds=task.max_time_seconds,
    )

    # --- 3. Evaluate ---
    success_score = evaluation.evaluate_output(
        claude_output,
        task.category,
        task.difficulty,
    )

    # --- 4. Determine status and error ---
    error: Optional[str] = None
    if claude_output.startswith("[ERROR"):
        status = "ERROR"
        error = claude_output
    elif claude_output.startswith("[TIMEOUT"):
        status = "ERROR"
        error = claude_output
    else:
        status = "COMPLETE"

    # Truncate output for storage (keep full length metric)
    output_length = len(claude_output)
    claude_output_truncated = claude_output[:1000]

    result = ResearchResult(
        task_id=task_id,
        task_category=task.category,
        task_difficulty=task.difficulty,
        timestamp=timestamp_iso,
        execution_time=round(elapsed, 3),
        max_time_budget=task.max_time_seconds,
        claude_output=claude_output_truncated,
        output_length=output_length,
        success_score=success_score,
        error=error,
        status=status,
        decision=None,  # Will be set after agent review
    )

    # --- 5. Agent decides KEEP/DISCARD ---
    keep = agent.decide_keep_or_discard(result)
    result.decision = "KEEP" if keep else "DISCARD"

    # --- 6. Print summary ---
    print(result.summary_line())
    print(f"[AGENT] Decision: {result.decision}")

    # --- 7. Persist ---
    _save_json(result)
    _append_tsv(result)
    print(f"Results saved -> {_RESULTS_JSON}  /  {_RESULTS_TSV}")

    # --- 7b. Update session state ---
    if _SESSION_MANAGER is not None:
        _SESSION_MANAGER.update_tasks_completed(1)
        _SESSION_MANAGER.session["total_runtime"] = _SESSION_MANAGER.get_runtime()
        _SESSION_MANAGER.save_session()
        print(f"[SESSION] Tasks completed: {_SESSION_MANAGER.session['tasks_completed']} | Runtime: {_SESSION_MANAGER.get_runtime():.1f}s")

    # --- 8. Every 20 results, check if agent should suggest modifications ---
    try:
        from learning import load_results
        results = load_results()
        if len(results) % 20 == 0 and len(results) > 0:
            if agent.should_modify_tasks(min_results=20):
                suggestions = agent.generate_task_modifications()
                print("\n" + "=" * 60)
                print("[AGENT SUGGESTIONS] Task modifications recommended:")
                print("=" * 60)
                for i, sugg in enumerate(suggestions, 1):
                    print(f"  {i}. {sugg}")
                print("=" * 60 + "\n")
    except Exception as exc:  # noqa: BLE001
        # If learning/suggestions fail, just continue silently
        pass

    return result


# ---------------------------------------------------------------------------
# Self-test (run with: uv run research.py --test)
# ---------------------------------------------------------------------------


def _run_self_test() -> None:
    """
    Verify ResearchResult serialisation, JSON logging, and TSV logging
    without making a real Claude Code CLI call.
    """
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
    print("research.py — self-test")
    print("=" * 60)

    # --- ResearchResult construction and serialisation ---
    print("\n--- ResearchResult ---")
    r = ResearchResult(
        task_id="exp_1000000000",
        task_category="coding",
        task_difficulty=5,
        timestamp="2026-03-22T15:30:00+00:00",
        execution_time=12.345,
        max_time_budget=300,
        claude_output="Some truncated output",
        output_length=2048,
        success_score=0.85,
        error=None,
        status="COMPLETE",
    )
    d = r.to_dict()
    check("to_dict returns dict", isinstance(d, dict))
    check("task_id present", d["task_id"] == "exp_1000000000")
    check("success_score present", d["success_score"] == 0.85)
    check("error is None", d["error"] is None)

    # JSON round-trip
    json_str = json.dumps(d)
    loaded = json.loads(json_str)
    check("JSON round-trip preserves task_id", loaded["task_id"] == r.task_id)
    check("JSON round-trip preserves score", loaded["success_score"] == r.success_score)

    # summary_line
    summary = r.summary_line()
    check("summary_line is a non-empty string", isinstance(summary, str) and len(summary) > 0)
    check("summary_line contains task_id", r.task_id in summary)
    check("summary_line contains COMPLETE", "COMPLETE" in summary)

    # --- TSV logging ---
    print("\n--- TSV logging ---")
    with tempfile.NamedTemporaryFile(mode="w", suffix=".tsv", delete=False) as tmp:
        tsv_path = Path(tmp.name)

    # Monkey-patch the module-level path
    global _RESULTS_TSV
    original_tsv = _RESULTS_TSV
    _RESULTS_TSV = tsv_path
    _RESULTS_TSV.unlink(missing_ok=True)  # ensure fresh

    _append_tsv(r)
    lines = tsv_path.read_text(encoding="utf-8").splitlines()
    check("TSV header written", lines[0].startswith("timestamp\t"))
    check("TSV has one data row", len(lines) == 2)
    check("TSV row contains task_id", r.task_id in lines[1])
    check("TSV row contains COMPLETE", "COMPLETE" in lines[1])

    # Append second row — no duplicate header
    _append_tsv(r)
    lines2 = tsv_path.read_text(encoding="utf-8").splitlines()
    check("Second append doesn't duplicate header", len(lines2) == 3)

    _RESULTS_TSV = original_tsv
    tsv_path.unlink(missing_ok=True)

    # --- JSON logging ---
    print("\n--- JSON logging ---")
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
        json_path = Path(tmp.name)

    global _RESULTS_JSON
    original_json = _RESULTS_JSON
    _RESULTS_JSON = json_path
    _RESULTS_JSON.unlink(missing_ok=True)

    _save_json(r)
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    check("JSON is a list after first save", isinstance(raw, list))
    check("JSON list has one entry", len(raw) == 1)
    check("Entry contains task_id", raw[0]["task_id"] == r.task_id)

    # Second save appends
    _save_json(r)
    raw2 = json.loads(json_path.read_text(encoding="utf-8"))
    check("JSON list has two entries after second save", len(raw2) == 2)

    _RESULTS_JSON = original_json
    json_path.unlink(missing_ok=True)

    # --- run_claude_task error handling (no real CLI call) ---
    print("\n--- run_claude_task error handling ---")
    # Force FileNotFoundError by passing a nonsense binary name
    import unittest.mock as mock

    with mock.patch("subprocess.run", side_effect=FileNotFoundError):
        out, elapsed = run_claude_task("test prompt", timeout_seconds=5)
    check("FileNotFoundError -> [ERROR: ... not found ...]", out.startswith("[ERROR:"))
    check("Elapsed is a float >= 0", isinstance(elapsed, float) and elapsed >= 0)

    with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="claude", timeout=5)):
        out2, elapsed2 = run_claude_task("test prompt", timeout_seconds=5)
    check("TimeoutExpired -> [TIMEOUT ...]", out2.startswith("[TIMEOUT"))

    # --- task generation integration ---
    print("\n--- Task generation ---")
    t = task_module.get_random_task()
    check("get_random_task returns ResearchTask", isinstance(t, task_module.ResearchTask))
    check("ResearchTask has to_claude_prompt()", callable(t.to_claude_prompt))
    prompt = t.to_claude_prompt()
    check("to_claude_prompt returns non-empty string", isinstance(prompt, str) and len(prompt) > 10)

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
    if "--test" in sys.argv:
        _run_self_test()
    else:
        main()
