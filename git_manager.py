"""
git_manager.py — Automated git integration for result tracking.

Provides functions to automatically commit research results, create experiment
branches, push to remote, and generate commit logs.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from git import GitCommandError, InvalidGitRepositoryError, Repo

import research


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).parent
RESULTS_JSON = REPO_ROOT / "results.json"
RESULTS_TSV = REPO_ROOT / "results.tsv"


# ---------------------------------------------------------------------------
# auto_commit_result
# ---------------------------------------------------------------------------


def auto_commit_result(result: research.ResearchResult, branch: str = "results") -> str:
    """
    Auto-commit a single research result to git.

    Steps:
      1. Verify git repo is initialized
      2. Stage results.json and results.tsv
      3. Commit with message: f"exp: {task_id} ({category} difficulty-{difficulty}) score={score:.2f}"
      4. Return commit hash

    Args:
        result: ResearchResult instance to commit
        branch: Target branch name (default "results")

    Returns:
        Commit hash (short SHA) on success
        Empty string on failure

    Raises:
        Nothing — catches and logs all exceptions
    """
    try:
        repo = Repo(REPO_ROOT)
    except InvalidGitRepositoryError:
        print(
            "[git_manager] ERROR: Git repository not initialized at {}".format(REPO_ROOT),
            file=sys.stderr,
        )
        return ""

    try:
        # Ensure we're on the target branch (or create it if it doesn't exist)
        try:
            repo.heads[branch].checkout()
        except IndexError:
            # Branch doesn't exist, create it
            repo.create_head(branch)
            repo.heads[branch].checkout()

        # Stage results files
        repo.index.add([str(RESULTS_JSON), str(RESULTS_TSV)])

        # Build commit message with required fields
        commit_msg = (
            f"exp: {result.task_id} ({result.task_category} "
            f"difficulty-{result.task_difficulty}) score={result.success_score:.2f}"
        )

        # Commit
        commit = repo.index.commit(commit_msg)
        short_sha = commit.hexsha[:7]

        print(
            "[git_manager] Committed: {} -> {}".format(short_sha, commit_msg),
            file=sys.stderr,
        )
        return short_sha

    except GitCommandError as e:
        print(
            "[git_manager] ERROR: Git command failed: {}".format(e),
            file=sys.stderr,
        )
        return ""

    except Exception as e:  # noqa: BLE001
        print(
            "[git_manager] ERROR: Unexpected error during commit: {}".format(e),
            file=sys.stderr,
        )
        return ""


# ---------------------------------------------------------------------------
# create_experiment_branch
# ---------------------------------------------------------------------------


def create_experiment_branch(tag: str) -> str:
    """
    Create a new branch for an experiment session.

    Steps:
      1. Verify git repo is initialized
      2. Create branch with name: f"exp-{tag}"
      3. Check out the branch
      4. Return branch name

    Args:
        tag: Identifier for the experiment (typically a timestamp)

    Returns:
        Branch name on success
        Empty string on failure

    Raises:
        Nothing — catches and logs all exceptions
    """
    try:
        repo = Repo(REPO_ROOT)
    except InvalidGitRepositoryError:
        print(
            "[git_manager] ERROR: Git repository not initialized at {}".format(REPO_ROOT),
            file=sys.stderr,
        )
        return ""

    try:
        branch_name = f"exp-{tag}"

        # Check if branch already exists
        if branch_name in [head.name for head in repo.heads]:
            print(
                "[git_manager] Branch already exists: {}".format(branch_name),
                file=sys.stderr,
            )
            repo.heads[branch_name].checkout()
        else:
            # Create new branch from current HEAD
            repo.create_head(branch_name)
            repo.heads[branch_name].checkout()
            print(
                "[git_manager] Created and checked out branch: {}".format(branch_name),
                file=sys.stderr,
            )

        return branch_name

    except GitCommandError as e:
        print(
            "[git_manager] ERROR: Git command failed: {}".format(e),
            file=sys.stderr,
        )
        return ""

    except Exception as e:  # noqa: BLE001
        print(
            "[git_manager] ERROR: Unexpected error during branch creation: {}".format(e),
            file=sys.stderr,
        )
        return ""


# ---------------------------------------------------------------------------
# push_results
# ---------------------------------------------------------------------------


def push_results(remote: str = "origin") -> bool:
    """
    Push results to remote repository.

    Steps:
      1. Verify git repo is initialized
      2. Get current branch
      3. Push current branch to remote
      4. Handle authentication/errors gracefully

    Args:
        remote: Remote name to push to (default "origin")

    Returns:
        True on success, False on failure

    Raises:
        Nothing — catches and logs all exceptions
    """
    try:
        repo = Repo(REPO_ROOT)
    except InvalidGitRepositoryError:
        print(
            "[git_manager] ERROR: Git repository not initialized at {}".format(REPO_ROOT),
            file=sys.stderr,
        )
        return False

    try:
        # Get current branch
        if repo.head.is_detached:
            print(
                "[git_manager] ERROR: Detached HEAD state; cannot push",
                file=sys.stderr,
            )
            return False

        current_branch = repo.active_branch.name

        # Push to remote
        remote_obj = repo.remote(remote)
        remote_obj.push(current_branch)

        print(
            "[git_manager] Successfully pushed {} to {}/{}".format(
                current_branch, remote, current_branch
            ),
            file=sys.stderr,
        )
        return True

    except GitCommandError as e:
        # Common causes: no remote configured, authentication failure, network issues
        print(
            "[git_manager] ERROR: Push failed: {}".format(e),
            file=sys.stderr,
        )
        return False

    except ValueError as e:
        # Raised when remote doesn't exist
        print(
            "[git_manager] ERROR: Remote '{}' not configured: {}".format(remote, e),
            file=sys.stderr,
        )
        return False

    except Exception as e:  # noqa: BLE001
        print(
            "[git_manager] ERROR: Unexpected error during push: {}".format(e),
            file=sys.stderr,
        )
        return False


# ---------------------------------------------------------------------------
# log_summary
# ---------------------------------------------------------------------------


def log_summary(num_commits: int = 10) -> str:
    """
    Generate a summary of recent commits.

    Shows the last N commits with their messages in a human-readable format.

    Args:
        num_commits: Number of recent commits to display (default 10)

    Returns:
        Formatted string with commit summary (may be empty if repo empty)

    Raises:
        Nothing — catches and logs all exceptions
    """
    try:
        repo = Repo(REPO_ROOT)
    except InvalidGitRepositoryError:
        return "[git_manager] ERROR: Git repository not initialized\n"

    try:
        # Get the last N commits
        commits = list(repo.iter_commits("HEAD", max_count=num_commits))

        if not commits:
            return "[git_manager] No commits found in repository\n"

        lines = ["[git_manager] Recent commits:"]
        for commit in commits:
            # Format: <short_sha> <author> <timestamp> <message>
            short_sha = commit.hexsha[:7]
            author = commit.author.name if commit.author else "unknown"
            timestamp = datetime.fromtimestamp(commit.committed_date, tz=timezone.utc).isoformat(
                timespec="seconds"
            )
            message = commit.message.split("\n")[0]  # First line only

            lines.append(f"  {short_sha} | {author} | {timestamp} | {message}")

        return "\n".join(lines) + "\n"

    except Exception as e:  # noqa: BLE001
        return "[git_manager] ERROR: Failed to read commit log: {}\n".format(e)


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------


def _run_self_test() -> None:
    """
    Verify git_manager functions work correctly.
    Run with: uv run git_manager.py --test
    """
    import tempfile
    from pathlib import Path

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
    print("git_manager.py — self-test")
    print("=" * 60)

    # --- Test in a temporary git repo ---
    print("\n--- Creating temporary git repository ---")
    with tempfile.TemporaryDirectory() as tmpdir:
        tmppath = Path(tmpdir)
        tmp_repo = Repo.init(tmppath)

        # Configure user for commits
        with tmp_repo.config_writer() as git_config:
            git_config.set_value("user", "name", "Test User")
            git_config.set_value("user", "email", "test@example.com")

        # Create dummy result files
        (tmppath / "results.json").write_text('[\n  {"test": "data"}\n]')
        (tmppath / "results.tsv").write_text("col1\tcol2\nval1\tval2\n")

        # Create a sample ResearchResult
        sample_result = research.ResearchResult(
            task_id="exp_test_1234",
            task_category="ANALYSIS",
            task_difficulty=3,
            timestamp="2026-03-22T12:00:00+00:00",
            execution_time=45.2,
            max_time_budget=300,
            claude_output="Test output",
            output_length=100,
            success_score=0.72,
            error=None,
            status="COMPLETE",
        )

        # Temporarily override the module paths to use temp dir
        original_root = globals()["REPO_ROOT"]
        original_json = globals()["RESULTS_JSON"]
        original_tsv = globals()["RESULTS_TSV"]

        globals()["REPO_ROOT"] = tmppath
        globals()["RESULTS_JSON"] = tmppath / "results.json"
        globals()["RESULTS_TSV"] = tmppath / "results.tsv"

        # Add initial commit to have something to work with
        tmp_repo.index.add(["results.json", "results.tsv"])
        tmp_repo.index.commit("Initial commit")

        # --- Test create_experiment_branch ---
        print("\n--- create_experiment_branch ---")
        branch_name = create_experiment_branch("test_20260322")
        check("create_experiment_branch returns non-empty string", len(branch_name) > 0)
        check("branch name matches format", branch_name == "exp-test_20260322")
        check("branch exists in repo", branch_name in [h.name for h in tmp_repo.heads])

        # --- Test auto_commit_result ---
        print("\n--- auto_commit_result ---")
        (tmppath / "results.json").write_text(
            '[\n  {"test": "data"},\n  {"new": "entry"}\n]'
        )
        commit_sha = auto_commit_result(sample_result)
        check("auto_commit_result returns non-empty string", len(commit_sha) > 0)
        check("commit SHA is 7 chars", len(commit_sha) == 7)

        # Verify commit message format
        latest_commit = tmp_repo.head.commit
        msg = latest_commit.message
        check("commit message contains task_id", "exp_test_1234" in msg)
        check("commit message contains category", "ANALYSIS" in msg)
        check("commit message contains difficulty", "difficulty-3" in msg)
        check("commit message contains score", "score=0.72" in msg)

        # --- Test log_summary ---
        print("\n--- log_summary ---")
        summary = log_summary(num_commits=5)
        check("log_summary returns non-empty string", len(summary) > 0)
        check("summary contains task_id", "exp_test_1234" in summary)
        check("summary contains Recent commits", "Recent commits" in summary)

        # --- Test push_results (will fail without remote, but we test error handling) ---
        print("\n--- push_results ---")
        result = push_results(remote="origin")
        check("push_results returns boolean", isinstance(result, bool))
        # push_results should fail gracefully since there's no origin remote
        # This is expected and tests error handling

        # Restore original paths
        globals()["REPO_ROOT"] = original_root
        globals()["RESULTS_JSON"] = original_json
        globals()["RESULTS_TSV"] = original_tsv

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
        print("git_manager.py — Use via 'from git_manager import ...'")
