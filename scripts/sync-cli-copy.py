#!/usr/bin/env python3
"""Copy SKILL.md and references/ into humanizer-arabic/, where GitHub CLI looks for skills."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPY = ROOT / "humanizer-arabic"

shutil.rmtree(COPY, ignore_errors=True)
shutil.copytree(ROOT / "references", COPY / "references")
shutil.copy2(ROOT / "SKILL.md", COPY / "SKILL.md")
print("Refreshed humanizer-arabic/")
