"""RoomFlow Python package (Aiogram 3 + FastAPI + SQLite)."""

from pathlib import Path
import sys

_PYLIBS = Path(__file__).resolve().parent.parent / ".pylibs"
if _PYLIBS.is_dir() and str(_PYLIBS) not in sys.path:
    sys.path.insert(0, str(_PYLIBS))
