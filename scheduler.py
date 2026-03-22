"""
scheduler.py — Overnight Research Scheduler for autoresearch agent.

Manages scheduled research runs using APScheduler.

Features:
  - Load scheduling configuration from config.yaml
  - Support for multiple scheduling modes (continuous, daily, hourly)
  - Pause/resume capability for graceful control
  - Track runtime and enforce max duration limits
  - Provide scheduler status for dashboard integration

Usage:
    from scheduler import ResearchScheduler
    scheduler = ResearchScheduler()
    scheduler.start()
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml
from apscheduler.schedulers.background import BackgroundScheduler


logger = logging.getLogger(__name__)


class ResearchScheduler:
    """Manages scheduled research task execution."""

    def __init__(self, config_path: str | Path = "config.yaml") -> None:
        """
        Initialize the Research Scheduler.

        Args:
            config_path: Path to config.yaml containing scheduler settings
        """
        self.config_path = Path(config_path)
        self.config: dict = {}
        self.scheduler = BackgroundScheduler()
        self._is_paused: bool = False
        self._start_time: Optional[datetime] = None
        self._total_runtime: float = 0.0
        self._last_pause_time: Optional[datetime] = None

        self.load_config()

    def load_config(self) -> None:
        """
        Load scheduler configuration from config.yaml.

        Expects a 'scheduler' section with:
          - enabled: bool
          - mode: "continuous" | "daily" | "hourly"
          - start_time: "HH:MM" (24-hour format)
          - end_time: "HH:MM" (24-hour format)
          - pause_interval: int (seconds between tasks)
          - max_duration: int (max runtime in seconds)
          - notification: dict (for future use)
        """
        if not self.config_path.exists():
            logger.warning(f"Config file {self.config_path} not found. Using defaults.")
            self.config = self._default_config()
            return

        try:
            with self.config_path.open("r", encoding="utf-8") as fh:
                raw_config = yaml.safe_load(fh) or {}
            self.config = raw_config.get("scheduler", {})
            if not self.config:
                self.config = self._default_config()
                logger.info("No scheduler section in config. Using defaults.")
        except Exception as e:
            logger.error(f"Failed to load config: {e}. Using defaults.")
            self.config = self._default_config()

    @staticmethod
    def _default_config() -> dict:
        """Return default scheduler configuration."""
        return {
            "enabled": False,
            "mode": "continuous",
            "start_time": "22:00",
            "end_time": "06:00",
            "pause_interval": 300,
            "max_duration": 28800,
            "notification": {},
        }

    def is_enabled(self) -> bool:
        """Check if scheduler is enabled in config."""
        return self.config.get("enabled", False)

    @property
    def is_paused(self) -> bool:
        """Check if scheduler is currently paused."""
        return self._is_paused

    @property
    def start_time(self) -> Optional[datetime]:
        """Get the time when scheduler started."""
        return self._start_time

    @property
    def total_runtime(self) -> float:
        """Get total runtime in seconds (accounting for pauses)."""
        if self._start_time is None:
            return 0.0

        elapsed = (datetime.now() - self._start_time).total_seconds()
        # Subtract time spent paused
        if self._last_pause_time is not None:
            elapsed -= (datetime.now() - self._last_pause_time).total_seconds()
        return elapsed + self._total_runtime

    def get_schedule_info(self) -> dict:
        """
        Return current scheduler status for dashboard integration.

        Returns dict with:
          - enabled: bool
          - is_running: bool (scheduler.running)
          - is_paused: bool
          - mode: str ("continuous" | "daily" | "hourly")
          - start_time: ISO 8601 datetime or None
          - total_runtime_seconds: float
          - job_count: int
          - next_job_time: ISO 8601 datetime or None
        """
        jobs = self.scheduler.get_jobs()
        next_job = jobs[0] if jobs else None
        next_job_time = next_job.next_run_time.isoformat() if next_job else None

        return {
            "enabled": self.is_enabled(),
            "is_running": self.scheduler.running,
            "is_paused": self._is_paused,
            "mode": self.config.get("mode", "continuous"),
            "start_time": self._start_time.isoformat() if self._start_time else None,
            "total_runtime_seconds": round(self.total_runtime, 1),
            "job_count": len(jobs),
            "next_job_time": next_job_time,
        }

    def start(self) -> None:
        """
        Start the background scheduler.

        Registers jobs based on configured mode:
          - "continuous": Run tasks back-to-back with pause_interval
          - "daily": Run once per day at start_time
          - "hourly": Run once per hour
        """
        if self.scheduler.running:
            logger.warning("Scheduler is already running.")
            return

        if not self.is_enabled():
            logger.info("Scheduler is disabled in config. Skipping start.")
            return

        self._start_time = datetime.now()
        logger.info("[SCHEDULER] Starting scheduler")

        # Configure scheduler (use UTC timezone for cross-platform compatibility)
        self.scheduler.configure(
            jobstores={"default": {"type": "memory"}},
            executors={"default": {"type": "threadpool", "max_workers": 1}},
            job_defaults={"coalesce": True, "max_instances": 1},
            timezone="UTC",
        )

        # Register jobs based on mode
        mode = self.config.get("mode", "continuous")
        if mode == "continuous":
            self._register_continuous_job()
        elif mode == "daily":
            self._register_daily_job()
        elif mode == "hourly":
            self._register_hourly_job()
        else:
            logger.error(f"Unknown mode: {mode}. Using continuous.")
            self._register_continuous_job()

        self.scheduler.start()
        logger.info(f"[SCHEDULER] Jobs registered: {len(self.scheduler.get_jobs())}")

    def _register_continuous_job(self) -> None:
        """Register a continuous job that runs immediately and repeats."""
        from research import main

        pause_interval = self.config.get("pause_interval", 300)
        self.scheduler.add_job(
            self._run_task,
            "interval",
            seconds=pause_interval,
            id="continuous_research",
        )

    def _register_daily_job(self) -> None:
        """Register a daily job at the configured start_time."""
        from research import main

        start_time = self.config.get("start_time", "22:00")
        self.scheduler.add_job(
            self._run_task,
            "cron",
            hour=int(start_time.split(":")[0]),
            minute=int(start_time.split(":")[1]),
            id="daily_research",
        )

    def _register_hourly_job(self) -> None:
        """Register an hourly job."""
        from research import main

        self.scheduler.add_job(
            self._run_task,
            "interval",
            hours=1,
            id="hourly_research",
        )

    def _run_task(self) -> None:
        """
        Execute one research task.

        Respects pause state and max_duration limits.
        """
        if self._is_paused:
            logger.info("[SCHEDULER] Paused; skipping task execution.")
            return

        # Check if we've exceeded max_duration
        max_duration = self.config.get("max_duration", 28800)
        if self.total_runtime > max_duration:
            logger.warning(
                f"[SCHEDULER] Max duration ({max_duration}s) exceeded. Stopping."
            )
            self.stop()
            return

        try:
            from research import main

            logger.info("[SCHEDULER] Executing research task...")
            main()
        except Exception as e:
            logger.error(f"[SCHEDULER] Task execution failed: {e}")

    def pause(self) -> None:
        """Pause the scheduler without stopping it."""
        self._is_paused = True
        self._last_pause_time = datetime.now()
        logger.info("[SCHEDULER] Scheduler paused.")

    def resume(self) -> None:
        """Resume a paused scheduler."""
        if self._last_pause_time:
            pause_duration = (datetime.now() - self._last_pause_time).total_seconds()
            self._total_runtime += pause_duration
            self._last_pause_time = None
        self._is_paused = False
        logger.info("[SCHEDULER] Scheduler resumed.")

    def stop(self) -> None:
        """
        Gracefully shutdown the scheduler.

        Saves final status and cleanly shuts down APScheduler.
        """
        if not self.scheduler.running:
            logger.info("Scheduler is not running.")
            return

        try:
            logger.info("[SCHEDULER] Graceful shutdown initiated...")
            self.scheduler.shutdown(wait=True)
            logger.info("[SCHEDULER] Graceful shutdown complete.")
        except Exception as e:
            logger.error(f"[SCHEDULER] Shutdown error: {e}")
            try:
                self.scheduler.shutdown(wait=False)
            except Exception:
                pass


if __name__ == "__main__":
    # Self-test
    logging.basicConfig(level=logging.INFO)
    scheduler = ResearchScheduler()
    print("Scheduler initialized successfully")
    print(f"Config: {scheduler.config}")
    print(f"Enabled: {scheduler.is_enabled()}")
    print(f"Status: {scheduler.get_schedule_info()}")
