# agent-kit

Claude Code · Codex · Antigravity · OpenCode에서 공통으로 쓰는 **초경량 전역 에이전트 규칙 + 커스텀 스킬 + 원커맨드 복구/동기화 키트**.

범용 엔지니어링 플레이북은 [`pstack`](https://github.com/cursor/plugins/tree/main/pstack)을 업스트림 베이스로 쓰고, 이 레포는 **내 협업/보고 규칙, 모델 발전 대응 감사 스킬, 저렴한 워커 위임 브리프**만 얇게 관리한다.

> **보안 원칙:** 이 레포는 **Public**이다. 회사 내부 IP, 사내 DB 접속 정보, 토큰, 사내 전용 스킬은 절대 여기에 넣지 않는다.

---

## 구조

```text
agent-kit/
├── rules/
│   └── global-agents.md        # 단일 정본 전역 규칙 (모든 에이전트 마커 구간으로 동기화)
├── skills/
│   ├── harness-audit/          # 모델 교체 시 썩은 지시문 제거·테스트/린트 승격 감사 스킬
│   ├── notebook-distill/       # 리서치 노트북 새 소스에서 차이(Diff)만 증류하는 스킬
│   └── worker-brief/           # 프론티어 ↔ 저렴한 워커(DeepSeek 등) 작업 브리프 스킬
├── templates/
│   └── project-AGENTS.md       # 새 프로젝트 시작용 초경량 AGENTS.md 템플릿
└── scripts/
    ├── install.py              # Win/macOS/Linux 멱등 설치·동기화 스크립트
    ├── install.ps1             # Windows 래퍼
    ├── install.sh              # macOS/Linux 래퍼
    └── update.py               # git pull + pstack 업데이트 + 로컬 재동기화
```

---

## 새 기기 · 포맷 직후 1분 복구

### Windows (데스크톱 / 회사 노트북 — 관리자 권한 불필요)

```powershell
git clone [https://github.com/eddy961206/agent-kit.git](https://github.com/eddy961206/agent-kit.git) C:\workspaces\agent-kit
cd C:\workspaces\agent-kit
.\scripts\install.ps1
```

### macOS / Linux (집 Mac mini 등)

```bash
git clone [https://github.com/eddy961206/agent-kit.git](https://github.com/eddy961206/agent-kit.git) ~/workspaces/agent-kit
cd ~/workspaces/agent-kit
chmod +x scripts/install.sh
./scripts/install.sh
```

### 설치 스크립트가 하는 일
1. **전역 규칙 비파괴 동기화:** 아래 4곳의 `<!-- agent-kit:start -->` ~ `<!-- agent-kit:end -->` 구간만 갱신한다. 기존 내용(예: `GEMINI.md`의 메모리)은 유지하고 최초 전환 시 `.agent-kit.bak` 백업을 남긴다.
   - `~/.claude/CLAUDE.md`
   - `~/.codex/AGENTS.md`
   - `~/.gemini/GEMINI.md`
   - `~/.config/opencode/AGENTS.md`
2. **커스텀 스킬 연결:** `skills/*`를 Windows에서는 NTFS Junction(`mklink /J`), macOS/Linux에서는 심볼릭 링크로 아래 5곳에 연결한다. 로컬에만 있는 다른 스킬은 건드리지 않는다.
   - `~/.agents/skills/`
   - `~/.claude/skills/`
   - `~/.codex/skills/`
   - `~/.gemini/antigravity/skills/`
   - `~/.config/opencode/skills/`
3. **Claude Code `pstack` 자동 설치:** `claude` CLI가 있으면 `cursor/plugins` 마켓플레이스를 등록하고 `pstack@cursor-plugins`를 설치한다.

---

## 최신화 (다른 기기에서 수정한 내용 + pstack 업데이트)

```bash
# Windows
python C:\workspaces\agent-kit\scripts\update.py

# macOS / Linux
python3 ~/workspaces/agent-kit/scripts/update.py
```

### Claude Code 설치 직후 최초 1회 권장 설정
1. Claude Code 세션에서 `/plugin` → **marketplaces** 탭 → `cursor-plugins` → **enable auto-update** 활성화
2. `/pstack:setup-pstack` 실행해 모델 예산에 맞게 역할별 모델 지정
