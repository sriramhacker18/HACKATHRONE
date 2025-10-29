import sqlite3
import time

DB_PATH = "predictions.db"

class DBConnection:
    """Context manager for database connections that ensures proper cleanup."""
    def __init__(self, timeout=5):
        self.timeout = timeout

    def __enter__(self):
        self.conn = sqlite3.connect(DB_PATH, timeout=self.timeout)
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            if exc_type is None:
                self.conn.commit()
            else:
                self.conn.rollback()
            self.conn.close()

def retry_on_locked(func):
    """Decorator to retry operations when database is locked."""
    def wrapper(*args, **kwargs):
        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                return func(*args, **kwargs)
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e) and attempt < max_attempts - 1:
                    time.sleep(0.1 * (attempt + 1))  # exponential backoff
                    continue
                raise
    return wrapper