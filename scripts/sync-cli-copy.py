#!/usr/bin/env python3
"""Copy SKILL.md, references/, and the UI scripts into humanizer-arabic/, where GitHub CLI looks for skills."""

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPY = ROOT / "humanizer-arabic"

argparse.ArgumentParser(description=__doc__).parse_args()      # --help يشرح ولا ينفّذ

shutil.rmtree(COPY, ignore_errors=True)
shutil.copytree(ROOT / "references", COPY / "references")
shutil.copy2(ROOT / "SKILL.md", COPY / "SKILL.md")
(COPY / "scripts").mkdir()
for name in ("lint_ui.py", "replace_ui.py"):
    shutil.copy2(ROOT / "scripts" / name, COPY / "scripts" / name)
print("Refreshed humanizer-arabic/")
