"""Load ~/ai-ticker/.env (KEY=value or KEY="value") into os.environ without overriding what is already set."""
import os
from pathlib import Path


def load(path=Path(__file__).resolve().parents[2] / ".env"):
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        k, sep, v = line.partition("=")
        if sep and k.strip() and not k.lstrip().startswith("#"):
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
