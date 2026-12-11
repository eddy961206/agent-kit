#!/usr/bin/env python3
"""agent-kit 크로스플랫폼(Windows/macOS/Linux) 멱등 설치·동기화 스크립트."""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

MARKER_START = "<!-- agent-kit:start -->"
MARKER_END = "<!-- agent-kit:end -->"
MARKER_PATTERN = re.compile(
    r"<!-- agent-kit:start -->.*?<!-- agent-kit:end -->", re.DOTALL
)

# 기존 전역 규칙 파일을 처음 마커 방식으로 전환할 때 중복을 피하기 위한 감지 헤더
LEGACY_REPLACE_PREFIXES = (
    "# 기본 협업",
    "# Global preferences",
)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def is_reparse_or_symlink(path: Path) -> bool:
    """Windows Junction과 POSIX 심볼릭 링크를 모두 링크로 판별한다."""
    if path.is_symlink():
        return True
    if is_windows() and path.exists():
        try:
            st = os.lstat(path)
            # FILE_ATTRIBUTE_REPARSE_POINT (0x0400) 여부로 Junction 확인
            return bool(getattr(st, "st_file_attributes", 0) & 0x0400)
        except OSError:
            return False
    return False


def sync_rule_file(target: Path, managed_block: str, dry_run: bool = False) -> str:
    """대상 규칙 파일의 agent-kit 마커 구간만 비파괴적으로 동기화한다."""
    target.parent.mkdir(parents=True, exist_ok=True)

    if not target.exists():
        new_content = managed_block + "\n"
        if not dry_run:
            target.write_text(new_content, encoding="utf-8")
        return "CREATED"

    current = target.read_text(encoding="utf-8", errors="replace")

    if MARKER_START in current and MARKER_END in current:
        updated = MARKER_PATTERN.sub(managed_block, current, count=1)
        if updated == current:
            return "UNCHANGED"
        if not dry_run:
            target.write_text(updated, encoding="utf-8")
        return "UPDATED"

    # 최초 전환 시 원본 백업 1회 생성
    backup = target.with_name(target.name + ".agent-kit.bak")
    if not dry_run and not backup.exists():
        shutil.copy2(target, backup)

    stripped = current.lstrip()
    if any(stripped.startswith(prefix) for prefix in LEGACY_REPLACE_PREFIXES):
        # 기존 전역 협업/말투 규칙 파일은 중복을 막기 위해 정본 마커 블록으로 치환
        updated = managed_block + "\n"
        status = "MIGRATED (backup saved)"
    else:
        # GEMINI.md의 메모리 등 기존 사용자 내용은 그대로 보존하고 하단에 블록 추가
        sep = "\n\n" if current.strip() else ""
        updated = current.rstrip() + sep + managed_block + "\n"
        status = "APPENDED (existing preserved)"

    if not dry_run:
        target.write_text(updated, encoding="utf-8")
    return status


def link_directory(src: Path, dst: Path, force: bool = False, dry_run: bool = False) -> str:
    """스킬 폴더를 OS에 맞는 방식(Windows: Junction, macOS/Linux: symlink)으로 연결한다."""
    dst.parent.mkdir(parents=True, exist_ok=True)

    if is_reparse_or_symlink(dst):
        try:
            if dst.resolve() == src.resolve():
                return "UNCHANGED"
        except OSError:
            pass
        if not dry_run:
            if is_windows():
                os.rmdir(dst)
            else:
                dst.unlink()
    elif dst.exists():
        if not force:
            return "SKIPPED (non-link dir exists; use --force to replace)"
        if not dry_run:
            shutil.rmtree(dst)

    if dry_run:
        return "WOULD_LINK"

    if is_windows():
        # 관리자 권한 없이 동작하는 NTFS Junction 사용
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            raise RuntimeError(f"mklink /J 실패 ({dst}): {result.stderr.strip() or result.stdout.strip()}")
    else:
        os.symlink(src, dst, target_is_directory=True)
    return "LINKED"


def run_cmd(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def ensure_claude_pstack(dry_run: bool = False) -> list[str]:
    """Claude Code가 설치된 환경이면 cursor-plugins 마켓플레이스와 pstack을 자동 설치한다."""
    claude_bin = shutil.which("claude")
    if not claude_bin:
        return ["Claude Code CLI 미설치 → pstack 설치 건너뜀"]

    logs: list[str] = []
    mp_list = run_cmd([claude_bin, "plugin", "marketplace", "list"])
    if "cursor-plugins" not in (mp_list.stdout + mp_list.stderr):
        if dry_run:
            logs.append("DRY-RUN: claude plugin marketplace add cursor/plugins")
        else:
            res = run_cmd([claude_bin, "plugin", "marketplace", "add", "cursor/plugins"])
            if res.returncode == 0:
                logs.append("Claude 마켓플레이스 추가 완료: cursor/plugins")
            else:
                logs.append(f"Claude 마켓플레이스 추가 실패: {(res.stderr or res.stdout).strip()}")
                return logs
    else:
        logs.append("Claude 마켓플레이스 확인됨: cursor-plugins")

    pl_list = run_cmd([claude_bin, "plugin", "list"])
    if "pstack@cursor-plugins" not in (pl_list.stdout + pl_list.stderr):
        if dry_run:
            logs.append("DRY-RUN: claude plugin install pstack@cursor-plugins")
        else:
            res = run_cmd([claude_bin, "plugin", "install", "pstack@cursor-plugins"])
            if res.returncode == 0:
                logs.append("Claude 플러그인 설치 완료: pstack@cursor-plugins")
            else:
                logs.append(f"Claude 플러그인 설치 실패: {(res.stderr or res.stdout).strip()}")
    else:
        logs.append("Claude 플러그인 확인됨: pstack@cursor-plugins")

    return logs


def main() -> int:
    parser = argparse.ArgumentParser(description="agent-kit 설치 및 동기화")
    parser.add_argument("--dry-run", action="store_true", help="실제 파일 변경 없이 예정 작업만 출력")
    parser.add_argument("--force", action="store_true", help="기존 비링크 스킬 폴더를 덮어쓰기")
    parser.add_argument("--skip-plugins", action="store_true", help="Claude Code pstack 플러그인 설치 단계 생략")
    args = parser.parse_args()

    root = repo_root()
    home = Path.home()
    rule_src = root / "rules" / "global-agents.md"
    skills_root = root / "skills"

    if not rule_src.exists():
        print(f"[ERROR] 규칙 정본 파일을 찾을 수 없음: {rule_src}", file=sys.stderr)
        return 1

    rule_body = rule_src.read_text(encoding="utf-8").strip()
    managed_block = f"{MARKER_START}\n{rule_body}\n{MARKER_END}"

    print(f"=== agent-kit install ({platform.system()}) ===")
    print(f"repo: {root}")

    # 1. 전역 규칙 파일 동기화
    rule_targets = [
        home / ".claude" / "CLAUDE.md",
        home / ".codex" / "AGENTS.md",
        home / ".gemini" / "GEMINI.md",
        home / ".config" / "opencode" / "AGENTS.md",
    ]
    print("\n[1/3] 전역 규칙 동기화")
    for target in rule_targets:
        status = sync_rule_file(target, managed_block, dry_run=args.dry_run)
        print(f"  - {target}: {status}")

    # 2. 커스텀 스킬 폴더 링크 (기존 회사/개인 로컬 스킬은 건드리지 않음)
    skill_dirs = sorted([p for p in skills_root.iterdir() if p.is_dir() and (p / "SKILL.md").exists()])
    skill_targets = [
        home / ".agents" / "skills",
        home / ".claude" / "skills",
        home / ".codex" / "skills",
        home / ".gemini" / "antigravity" / "skills",
        home / ".config" / "opencode" / "skills",
    ]
    print("\n[2/3] 커스텀 스킬 연결")
    for base in skill_targets:
        for skill in skill_dirs:
            status = link_directory(skill, base / skill.name, force=args.force, dry_run=args.dry_run)
            print(f"  - {base / skill.name}: {status}")

    # 3. Claude Code pstack 플러그인 설치 확인
    print("\n[3/3] Claude Code pstack 플러그인 점검")
    if args.skip_plugins:
        print("  - --skip-plugins 옵션으로 건너뜀")
    else:
        for line in ensure_claude_pstack(dry_run=args.dry_run):
            print(f"  - {line}")

    print("\n완료.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
