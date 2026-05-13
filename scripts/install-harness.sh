#!/usr/bin/env bash
# install-harness.sh — /harness 부트스트랩 키트를 다른 프로젝트에 설치.
# 복사 대상:
#   .claude/skills/harness/ (전체 트리)
#   .claude/hooks/bash-guard.sh
#   .claude/hooks/quality-gate.sh
#   .claude/settings.json
#   lefthook.yml (대상에 기존 파일 있으면 건너뜀)
# 복사 안 함:
#   CLAUDE.md (harness B-1이 직접 작성)
#   phases/, docs/* (harness A→B→D가 직접 작성)
#   .claude/settings.local.json, .DS_Store, scheduled_tasks.lock
set -euo pipefail

usage() {
  cat <<'EOF'
install-harness.sh — /harness 부트스트랩 키트 설치

사용법:
  scripts/install-harness.sh [옵션] <대상-프로젝트-경로>

옵션:
  --force      기존 .claude/skills/harness/ 존재 시 confirm 없이 덮어씀
               (lefthook.yml은 --force 로도 덮어쓰지 않음 — 사용자 머지가 안전)
  -h, --help   이 도움말 출력

복사 대상:
  - .claude/skills/harness/ (SKILL.md + scripts/ + references/)
  - .claude/hooks/bash-guard.sh
  - .claude/hooks/quality-gate.sh
  - .claude/settings.json
  - lefthook.yml (대상에 없을 때만)

복사 안 함:
  - 루트 CLAUDE.md, phases/, docs/* — harness 워크플로우가 직접 작성
  - .claude/settings.local.json, OS 산물

설치 후 점검 권장:
  - .claude/hooks/bash-guard.sh L134-141: OPENAI_API_KEY/npm publish 가정
  - lefthook.yml L18: API 키 패턴
  - lefthook.yml L27: Conventional Commits prefix 목록

다음 단계:
  cd <대상-프로젝트>
  lefthook install
  claude  # 그리고 /harness 호출
EOF
}

# ─── 인자 파싱 ────────────────────────────────────────────────
FORCE=0
TARGET=""

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --force)   FORCE=1; shift ;;
    --) shift; TARGET="${1:-}"; break ;;
    -*)
      echo "ERROR: 알 수 없는 옵션: $1" >&2
      echo "도움말: scripts/install-harness.sh -h" >&2
      exit 2
      ;;
    *)
      if [ -n "$TARGET" ]; then
        echo "ERROR: 대상 경로는 하나만 지정합니다 (이미 '$TARGET')" >&2
        exit 2
      fi
      TARGET="$1"; shift
      ;;
  esac
done

if [ -z "$TARGET" ]; then
  echo "ERROR: 대상 프로젝트 경로를 지정하세요" >&2
  echo "도움말: scripts/install-harness.sh -h" >&2
  exit 2
fi

# ─── 사전 검증 ────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SOURCE_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

if [ ! -d "$TARGET" ]; then
  echo "ERROR: 대상 디렉토리가 존재하지 않습니다: $TARGET" >&2
  exit 1
fi

TARGET_ABS="$(cd "$TARGET" && pwd)"

if [ "$SOURCE_ROOT" = "$TARGET_ABS" ]; then
  echo "ERROR: 대상이 source 와 동일합니다 ($TARGET_ABS). 자기 자신에 설치할 수 없습니다." >&2
  exit 1
fi

# source 측 필수 파일 존재 검증
for path in \
  ".claude/skills/harness/SKILL.md" \
  ".claude/skills/harness/scripts/run_phases.py" \
  ".claude/skills/harness/references" \
  ".claude/hooks/bash-guard.sh" \
  ".claude/hooks/quality-gate.sh" \
  ".claude/settings.json" \
  "lefthook.yml"
do
  if [ ! -e "$SOURCE_ROOT/$path" ]; then
    echo "ERROR: source 측 필수 파일 누락: $SOURCE_ROOT/$path" >&2
    exit 1
  fi
done

# git 리포지토리 여부 — lefthook 동작에 필요. 경고만.
if [ ! -d "$TARGET_ABS/.git" ]; then
  echo "WARN: 대상이 git 리포지토리가 아닙니다. lefthook 은 git init 후 동작합니다." >&2
fi

# 기존 .claude/skills/harness/ 충돌 처리
HARNESS_DST="$TARGET_ABS/.claude/skills/harness"
if [ -d "$HARNESS_DST" ]; then
  if [ "$FORCE" -eq 1 ]; then
    echo "INFO: --force 지정 — 기존 $HARNESS_DST 덮어씁니다" >&2
  else
    printf "기존 %s 가 존재합니다. 덮어쓸까요? [y/N] " "$HARNESS_DST" >&2
    read -r answer
    case "$answer" in
      [yY]|[yY][eE][sS]) ;;
      *) echo "취소했습니다." >&2; exit 1 ;;
    esac
  fi
fi

# ─── 복사 ─────────────────────────────────────────────────────
echo "→ source: $SOURCE_ROOT"
echo "→ target: $TARGET_ABS"

mkdir -p "$TARGET_ABS/.claude/skills" "$TARGET_ABS/.claude/hooks"

# .claude/skills/harness/ — 전체 트리. __pycache__ 같은 산물은 제외.
rm -rf "$HARNESS_DST"
cp -R "$SOURCE_ROOT/.claude/skills/harness" "$HARNESS_DST"
find "$HARNESS_DST" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$HARNESS_DST" -type f -name .DS_Store -delete

# .claude/hooks/ — 실행권한 보존을 위해 -p
cp -p "$SOURCE_ROOT/.claude/hooks/bash-guard.sh"   "$TARGET_ABS/.claude/hooks/bash-guard.sh"
cp -p "$SOURCE_ROOT/.claude/hooks/quality-gate.sh" "$TARGET_ABS/.claude/hooks/quality-gate.sh"
chmod +x "$TARGET_ABS/.claude/hooks/bash-guard.sh" "$TARGET_ABS/.claude/hooks/quality-gate.sh"

# .claude/settings.json
cp "$SOURCE_ROOT/.claude/settings.json" "$TARGET_ABS/.claude/settings.json"

# lefthook.yml — 기존 파일 있으면 건너뜀
LEFTHOOK_DST="$TARGET_ABS/lefthook.yml"
if [ -e "$LEFTHOOK_DST" ]; then
  echo "WARN: 기존 lefthook.yml 발견 — 덮어쓰지 않고 건너뜁니다 ($LEFTHOOK_DST)" >&2
  echo "      직접 머지하려면: diff $SOURCE_ROOT/lefthook.yml $LEFTHOOK_DST" >&2
  LEFTHOOK_COPIED=0
else
  cp "$SOURCE_ROOT/lefthook.yml" "$LEFTHOOK_DST"
  LEFTHOOK_COPIED=1
fi

# ─── 후처리 안내 ─────────────────────────────────────────────
cat <<EOF

✓ 설치 완료

복사된 파일:
  .claude/skills/harness/ (전체 트리)
  .claude/hooks/bash-guard.sh
  .claude/hooks/quality-gate.sh
  .claude/settings.json
EOF

if [ "$LEFTHOOK_COPIED" -eq 1 ]; then
  echo "  lefthook.yml"
else
  echo "  lefthook.yml — (건너뜀: 기존 파일 유지)"
fi

cat <<'EOF'

도메인 가정 점검 (수동 조정이 필요할 수 있음):
  - .claude/hooks/bash-guard.sh L134-141: OPENAI_API_KEY 출력 차단, npm publish 차단
  - lefthook.yml L18:                     API 키 패턴 (OPENAI/ANTHROPIC)
  - lefthook.yml L27:                     Conventional Commits prefix 목록

다음 단계:
EOF
printf '  cd %s\n' "$TARGET_ABS"
cat <<'EOF'
  lefthook install   # git 훅 등록
  claude             # 그리고 프롬프트에 `/harness` 입력

참고: 루트 CLAUDE.md / phases/ / docs/ 는 harness 가 직접 작성합니다.
EOF
