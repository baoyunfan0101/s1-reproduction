"""Run the agreed study analyses from any working directory."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from s1_audit.studies.cli import main
    main()
