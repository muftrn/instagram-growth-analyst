"""Copy the canonical skills/ folder to every agent's skill directory.

  .claude/skills/  -> Claude Code
  .agents/skills/  -> OpenAI Codex
  .agent/skills/   -> Google Antigravity (agy)
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills"
TARGETS = [ROOT / ".claude" / "skills", ROOT / ".agents" / "skills", ROOT / ".agent" / "skills"]

for target in TARGETS:
    for skill in SRC.iterdir():
        if skill.is_dir():
            dst = target / skill.name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(skill, dst)
    print("synced ->", target.relative_to(ROOT))
