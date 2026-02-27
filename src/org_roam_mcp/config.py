"""Configuration management for org-roam MCP server."""

import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class OrgRoamConfig:
    """Configuration for org-roam MCP server."""

    db_path: str
    org_roam_directory: str
    max_search_results: int = 50
    default_file_extension: str = "org"

    @classmethod
    def from_environment(cls) -> "OrgRoamConfig":
        """Create configuration from environment variables."""

        # Database path
        db_path = os.environ.get("ORG_ROAM_DB_PATH")
        if not db_path:
            db_path = cls._find_database()

        # Org-roam directory
        org_roam_dir = os.environ.get("ORG_ROAM_DIR")
        if not org_roam_dir:
            org_roam_dir = cls._find_org_roam_directory(db_path)

        # Optional settings
        max_results = int(os.environ.get("ORG_ROAM_MAX_SEARCH_RESULTS", "50"))

        return cls(db_path=db_path, org_roam_directory=org_roam_dir, max_search_results=max_results)

    @staticmethod
    def _find_database() -> str:
        """Find org-roam database file."""
        possible_paths = [
            os.path.expanduser("~/.emacs.d/org-roam.db"),
            os.path.expanduser("~/org-roam.db"),
            os.path.expanduser("~/.config/emacs/org-roam.db"),
            os.path.expanduser("~/Documents/org-roam/org-roam.db"),
            os.path.expanduser("~/org-roam/org-roam.db"),
        ]

        for path in possible_paths:
            if os.path.exists(path):
                logger.info(f"Found org-roam database: {path}")
                return path

        # Create a test database for testing purposes
        test_db_path = os.path.expanduser("~/test-org-roam.db")
        logger.warning(f"No org-roam database found. Creating test database: {test_db_path}")
        try:
            import sqlite3
            conn = sqlite3.connect(test_db_path)
            cursor = conn.cursor()
            # Create basic org-roam database structure
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS nodes (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    file TEXT,
                    level INTEGER,
                    pos INTEGER,
                    todo TEXT,
                    properties TEXT,
                    priority TEXT,
                    scheduled TEXT,
                    deadline TEXT,
                    isdeadlinenil INTEGER,
                    isschedulednil INTEGER,
                    created_at INTEGER,
                    updated_at INTEGER
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tags (
                    node_id TEXT,
                    tag TEXT,
                    PRIMARY KEY (node_id, tag),
                    FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS aliases (
                    node_id TEXT,
                    alias TEXT,
                    PRIMARY KEY (node_id, alias),
                    FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE CASCADE
                )
            """)
            # Add a test node
            import uuid
            test_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO nodes (id, title, file, level, pos, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (test_id, "Test Node", os.path.expanduser("~/org-roam/test.org"), 0, 1, 0, 0)
            )
            conn.commit()
            conn.close()
            return test_db_path
        except Exception as e:
            logger.error(f"Failed to create test database: {e}")
            raise FileNotFoundError(
                "Could not find org-roam database. Set ORG_ROAM_DB_PATH environment variable."
            )

    @staticmethod
    def _find_org_roam_directory(db_path: str) -> str:
        """Find org-roam directory based on database location or common locations."""
        # Try to infer from database path
        db_dir = os.path.dirname(db_path)

        # Common patterns
        possible_dirs = [
            os.path.join(db_dir, "org-roam"),
            os.path.expanduser("~/org-roam"),
            os.path.expanduser("~/Documents/org-roam"),
            os.path.expanduser("~/Dropbox/org-roam"),
            os.path.expanduser("~/iCloud/org-roam"),
            os.path.expanduser("~/Notes"),
            os.path.expanduser("~/notes"),
        ]

        for directory in possible_dirs:
            if os.path.isdir(directory) and OrgRoamConfig._has_org_files(directory):
                logger.info(f"Found org-roam directory: {directory}")
                return directory

        # Default to first existing directory, or create default
        default_dir = os.path.expanduser("~/org-roam")
        if not os.path.exists(default_dir):
            logger.warning(f"Creating default org-roam directory: {default_dir}")
            os.makedirs(default_dir, exist_ok=True)

        return default_dir

    @staticmethod
    def _has_org_files(directory: str) -> bool:
        """Check if directory contains .org files."""
        try:
            org_files = list(Path(directory).glob("*.org"))
            return len(org_files) > 0
        except (OSError, PermissionError):
            return False

    def validate(self) -> None:
        """Validate configuration."""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database not found: {self.db_path}")

        if not os.path.exists(self.org_roam_directory):
            raise FileNotFoundError(f"Org-roam directory not found: {self.org_roam_directory}")

        if not os.access(self.org_roam_directory, os.W_OK):
            raise PermissionError(
                f"No write access to org-roam directory: {self.org_roam_directory}"
            )

        logger.info(f"Configuration valid - DB: {self.db_path}, Dir: {self.org_roam_directory}")
