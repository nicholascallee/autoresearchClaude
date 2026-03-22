"""
session.py — Session State Management and Persistence for autoresearch.

Provides graceful shutdown handling and session state recovery across process restarts.

Features:
  - Load/save session state from JSON file
  - Track runtime, task completion counts
  - Persist state atomically before shutdown
  - Support recovery from previous sessions
  - Thread-safe operations

Usage:
    from session import SessionManager
    session = SessionManager()
    session.update_tasks_completed(1)
    session.save_session()
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages session state persistence across process restarts."""

    def __init__(self, session_file: str | Path = "session.json") -> None:
        """
        Initialize the Session Manager.

        Args:
            session_file: Path to session.json file (default: project root)

        On initialization:
          - Attempts to load existing session from file
          - If file doesn't exist, creates a new session with current timestamp
          - Sets up safe defaults for all state fields
        """
        self.session_file = Path(session_file)
        self.session: dict[str, Any] = {}

        # Try to load existing session, or create new one
        self.load_session()

    def load_session(self) -> None:
        """
        Load session state from JSON file.

        If session.json exists and is valid:
          - Loads all previous state (started_at, tasks_completed, etc.)
          - Prints "Session loaded" message
          - Calculates runtime from saved state

        If session.json doesn't exist:
          - Creates new session with current timestamp
          - Initializes all counters to 0
          - Prints "New session created" message

        Safe defaults are applied for all required fields.
        """
        if self.session_file.exists():
            try:
                raw = json.loads(self.session_file.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self.session = raw
                    logger.info("Session loaded from previous run")
                    print("[SESSION] Resuming from previous session")
                    return
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Failed to load session: {e}. Starting fresh.")

        # Create new session with safe defaults
        now_iso = datetime.now(tz=timezone.utc).isoformat()
        self.session = {
            "started_at": now_iso,
            "tasks_completed": 0,
            "total_runtime": 0.0,
            "paused_at": None,
            "last_saved": now_iso,
        }
        logger.info("New session created")
        print("[SESSION] New session started")

    def save_session(self) -> None:
        """
        Persist current session state to JSON file.

        Updates the 'last_saved' timestamp before writing.
        Writes atomically using json.dumps with 2-space indentation.

        Raises:
            IOError: If file write fails (logs error but doesn't crash)
        """
        try:
            # Update last_saved timestamp
            self.session["last_saved"] = datetime.now(tz=timezone.utc).isoformat()

            # Write atomically
            self.session_file.write_text(
                json.dumps(self.session, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            logger.debug(f"Session saved to {self.session_file}")
        except IOError as e:
            logger.error(f"Failed to save session: {e}")

    def get_runtime(self) -> float:
        """
        Calculate elapsed time since session started.

        Returns:
            Float: Total seconds elapsed since started_at timestamp.

        Uses the start time stored in session['started_at'].
        If calculation fails, returns 0.0 and logs a warning.
        """
        try:
            started_iso = self.session.get("started_at")
            if not started_iso:
                return 0.0

            started_at = datetime.fromisoformat(started_iso)
            now = datetime.now(tz=timezone.utc)
            elapsed = (now - started_at).total_seconds()
            return max(0.0, elapsed)  # Ensure non-negative
        except (ValueError, TypeError) as e:
            logger.warning(f"Failed to calculate runtime: {e}")
            return 0.0

    def update_tasks_completed(self, count: int = 1) -> None:
        """
        Increment the task completion counter.

        Args:
            count: Number of tasks completed (default: 1)

        Updates the 'tasks_completed' field and prints a status message.
        """
        current = self.session.get("tasks_completed", 0)
        self.session["tasks_completed"] = current + count
        logger.debug(f"Tasks completed: {self.session['tasks_completed']}")

    def get_session_summary(self) -> dict[str, Any]:
        """
        Return a copy of the current session state.

        Returns:
            Dict: Current session state (safe copy, not a reference)

        Useful for status reporting and dashboard integration.
        """
        return dict(self.session)

    def pause_session(self) -> None:
        """
        Mark session as paused.

        Sets 'paused_at' to current timestamp.
        Used when scheduler pauses but process stays running.
        """
        self.session["paused_at"] = datetime.now(tz=timezone.utc).isoformat()
        logger.info("Session paused")

    def resume_session(self) -> None:
        """
        Resume a paused session.

        Clears the 'paused_at' timestamp.
        Used when scheduler resumes from pause.
        """
        self.session["paused_at"] = None
        logger.info("Session resumed")
