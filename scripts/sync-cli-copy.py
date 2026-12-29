#!/usr/bin/env python3
"""Copy SKILL.md, references/, and the UI linter into humanizer-arabic/, where GitHub CLI looks for skills."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPY = ROOT / "humanizer-arabic"

shutil.rmtree(COPY, ignore_errors=True)
shutil.copytree(ROOT / "references", COPY / "references")
shutil.copy2(ROOT / "SKILL.md", COPY / "SKILL.md")
(COPY / "scripts").mkdir()
shutil.copy2(ROOT / "scripts" / "lint_ui.py", COPY / "scripts" / "lint_ui.py")
print("Refreshed humanizer-arabic/")
