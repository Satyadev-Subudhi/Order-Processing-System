# order_app/error_logger.py
from __future__ import annotations

from typing import Optional, TextIO


class ErrorLogger:
    """
    Logs malformed records to an error file.

    Minimum required fields per log line: line number, raw line, reason

    Output format (pipe-delimited):
        <line_no>|<reason>|<raw_line>.
    """

    def __init__(self, error_file_path: str):
        self._path = error_file_path
        self._fh: Optional[TextIO] = None

    def __enter__(self) -> "ErrorLogger":
        # Let PermissionError bubble up to the caller for clean handling in main/app.
        self._fh = open(self._path, "w", encoding="utf-8")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None

    def log(self, line_no: int, raw_line: str, reason: str) -> None:
        """
        Write one malformed record entry.
        """
        if not self._fh:
            raise RuntimeError("Logger is not initialized")

        sanitized = raw_line.rstrip("\n")
        self._fh.write(f"{line_no}|{reason}|{sanitized}\n")