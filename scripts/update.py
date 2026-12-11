#!/usr/bin/env python3
"""agent-kit 최신화 + Claude Code pstack 업데이트 + 로컬 재동기화 스크립트."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def run(args: list[str], cwd: Path | None = None) -> int:
    print(f"$ {' '.join(args)}")
    res = subprocess.run(args, cwd=str(cwd) if cwd else None)
    return res.returncode


def main() -> int:
    root = Path(__file__).resolve().parent.parent

    print("[1/3] agent-kit git pull")
    rc = run(["git", "pull", "--ff-only"], cwd=root)
    if rc != 0:
        print("[WARN] git pull --ff-only 실패. 로컬 변경사항을 확인한 뒤 다시 실행해줘.")
        return rc

    print("\n[2/3] Claude Code pstack 업데이트")
    claude_bin = shutil.which("claude")
    if claude_bin:
        run([claude_bin, "plugin", "marketplace", "update", "cursor-plugins"])
        run([claude_bin, "plugin", "update", "pstack@cursor-plugins"])
    else:
        print("  - Claude Code CLI 미설치 → 건너뜀")

    print("\n[3/3] 로컬 규칙·스킬 재동기화")
    return run([sys.executable, str(root / "scripts" / "install.py")], cwd=root)


if __name__ == "__main__":
    raise SystemExit(main())
