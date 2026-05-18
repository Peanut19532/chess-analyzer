import glob
import os
import shutil
import tempfile
import time

SESSION_PREFIX = "chess_session_"


def cleanup_stale_sessions(base_dir: str | None = None) -> None:
    """Remove leftover session folders from previous crashes."""
    if base_dir is None:
        base_dir = tempfile.gettempdir()
    for path in glob.glob(os.path.join(base_dir, f"{SESSION_PREFIX}*")):
        if os.path.isdir(path):
            try:
                shutil.rmtree(path)
            except Exception:
                pass


def create_session(base_dir: str | None = None) -> str:
    """Create a new session folder and return its path."""
    if base_dir is None:
        base_dir = tempfile.gettempdir()
    session_path = os.path.join(base_dir, f"{SESSION_PREFIX}{int(time.time())}")
    os.makedirs(session_path, exist_ok=True)
    return session_path


def cleanup_session(session_path: str) -> None:
    """Delete the session folder and all its contents."""
    if session_path and os.path.isdir(session_path):
        try:
            shutil.rmtree(session_path)
        except Exception:
            pass
