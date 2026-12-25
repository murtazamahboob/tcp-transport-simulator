"""Run the demo: fixed window vs AIMD over the seeded lossy channel."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from tcpsim.cli import main

if __name__ == "__main__":
    sys.exit(main(["demo"]))
