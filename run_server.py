from __future__ import annotations

import os
from pathlib import Path
import ssl
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent
PYLIBS = ROOT / ".pylibs"
REQ_FILE = ROOT / "requirements.txt"

if str(PYLIBS) not in sys.path:
    sys.path.insert(0, str(PYLIBS))

REQUIRED_MODULES = (
    "fastapi",
    "uvicorn",
    "aiogram",
    "pydantic",
    "aiosqlite",
    "jinja2",
    "multipart",
    "dotenv",
    "magic_filter",
)


def _missing_modules() -> list[str]:
    missing: list[str] = []
    for mod in REQUIRED_MODULES:
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    return missing


def _ensure_dependencies() -> None:
    missing = _missing_modules()
    if not missing:
        return

    print(f"[RoomFlow] Missing Python packages ({', '.join(missing)}), installing into .pylibs...")
    PYLIBS.mkdir(parents=True, exist_ok=True)
    pip_pyz = Path("/tmp/pip.pyz")
    if not pip_pyz.exists():
        pip_cert = os.getenv("PIP_CERT", "").strip()
        ctx = ssl.create_default_context(cafile=pip_cert) if pip_cert and Path(pip_cert).exists() else ssl.create_default_context()
        with urllib.request.urlopen("https://bootstrap.pypa.io/pip/pip.pyz", context=ctx) as resp:
            pip_pyz.write_bytes(resp.read())

    subprocess.check_call(
        [
            sys.executable,
            str(pip_pyz),
            "install",
            "--no-warn-script-location",
            "--upgrade",
            "--target",
            str(PYLIBS),
            "-r",
            str(REQ_FILE),
        ]
    )


def main() -> None:
    _ensure_dependencies()
    import uvicorn

    port = int(os.getenv("PORT", "3000"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
