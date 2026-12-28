#!/usr/bin/env python3
"""Run from a distribution or an initialized project."""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
base = root / ".agents" if (root / ".agents/skills/core/develop/scripts/workflow.py").is_file() else root
runpy.run_path(str(base / "skills/core/develop/scripts/workflow.py"), run_name="__main__")
