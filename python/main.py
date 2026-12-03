"""Desktop entry point for Gesture-Controlled Device simulation."""
from __future__ import annotations

import sys


def main() -> int:
    try:
        from dashboard import run_dashboard
    except ImportError as exc:
        print("Dashboard dependencies are missing. Run: pip install -r requirements.txt")
        print(f"Details: {exc}")
        return 1
    return run_dashboard()


if __name__ == "__main__":
    sys.exit(main())
