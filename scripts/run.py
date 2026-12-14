"""Run the package from any working directory in an uninstalled checkout."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from s1_audit.cli import main
    main()
