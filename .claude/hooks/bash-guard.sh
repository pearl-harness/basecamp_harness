#!/usr/bin/env bash
# bash-guard.sh — 보호 브랜치 직접 commit/push 차단 + 위험 명령 패턴 차단.
# 호출 경로:
#   1) Claude Code PreToolUse(Bash): stdin JSON 또는 CLAUDE_TOOL_INPUT 환경변수
#   2) lefthook pre-commit: 인자 `--git-stage`
# false positive 회피를 위해 협소 정규식 사용 (예: `rm -rf node_modules`는 통과).
# macOS BSD grep / GNU grep 호환을 위해 \b, \s 같은 PCRE 표현 회피.
set -euo pipefail

PROTECTED_BRANCHES="main master develop"

is_protected_branch() {
  local current
  current=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
  for b in $PROTECTED_BRANCHES; do
    if [ "$current" = "$b" ]; then
      return 0
    fi
  done
  return 1
}

block() {
  echo "BLOCKED: $1" >&2
  exit 1
}

match()  { echo "$INPUT" | grep -qE  "$1"; }
imatch() { echo "$INPUT" | grep -qiE "$1"; }

# ─── 입력 모드 분기 ─────────────────────────────────────────────
MODE="${1:-pretooluse}"

if [ "$MODE" = "--git-stage" ]; then
  # lefthook 경로: 보호 브랜치 차단만 (위험 명령은 git commit 본문과 무관).
  if is_protected_branch; then
    current=$(git rev-parse --abbrev-ref HEAD)
    cat >&2 <<EOF
BLOCKED: 현재 브랜치 '$current'은(는) 보호되어 있어 직접 commit 할 수 없습니다.
새 브랜치를 만들어 작업하세요:
  git checkout -b feat/<topic>
Conventional Commits prefix: feat|fix|docs|refactor|test|chore
EOF
    exit 1
  fi
  exit 0
fi

# PreToolUse 경로: stdin 우선, 비어 있으면 환경변수 fallback.
INPUT=""
if [ ! -t 0 ]; then
  INPUT=$(cat || true)
fi
if [ -z "$INPUT" ]; then
  INPUT="${CLAUDE_TOOL_INPUT:-}"
fi
if [ -z "$INPUT" ]; then
  exit 0
fi

# ─── 보호 브랜치 + git commit/push 시도 차단 ────────────────────
if is_protected_branch && match '(^| )git +(commit|push)( |$)'; then
  current=$(git rev-parse --abbrev-ref HEAD)
  block "현재 브랜치 '$current'은(는) 보호되어 있습니다. 새 브랜치: git checkout -b feat/<topic>"
fi

# ─── 위험 명령 12종 패턴 차단 ───────────────────────────────────

# 1. 광역 삭제: /, ~, $HOME, ., .., * 만 차단. 디렉터리명 명시(node_modules 등)는 통과.
if match '(^| )rm +-r[a-z]*f[a-z]*  *(/( |$)|~( |$)|\$HOME( |$)|\.\.( |$)|/?\*( |$)|\.( |$))'; then
  block "광역 rm -rf 감지 (/, ~, ., .., *). 디렉터리명을 명시하세요"
fi

# 2. force push (--force / -f). --force-with-lease는 보호 브랜치 또는 명시적 main/master/develop 푸시일 때만 차단.
if match '(^| )git +push( |$)'; then
  if match '(^| )--force-with-lease(=[^ ]*)?( |$)'; then
    if is_protected_branch || match 'origin +(main|master|develop)'; then
      block "보호 브랜치로의 force push (with-lease 포함) 차단"
    fi
  elif match '(^| )(--force|-f)( |$)'; then
    block "git push --force/-f 차단. --force-with-lease 사용 권장"
  fi
fi

# 3. hard reset
if match '(^| )git +reset +--hard( |$)'; then
  block "git reset --hard 차단. uncommitted 손실 위험. --keep 또는 새 브랜치 작업 후 reset 고려"
fi

# 4. git clean 파괴 (force + 디렉터리). -n(dry-run)은 통과.
if match '(^| )git +clean +-[a-z]*f[a-z]*d'; then
  block "git clean -fd 차단. -n(dry-run)으로 미리 확인하세요"
fi

# 5. 보호 브랜치 삭제
if match '(^| )git +branch +-D?( |$).*(main|master|develop)( |$)'; then
  block "보호 브랜치 삭제 차단"
fi

# 6. SQL 데이터 손실
if imatch '(^| )(DROP +(TABLE|DATABASE|SCHEMA)|TRUNCATE +TABLE)( |$)'; then
  block "DROP/TRUNCATE 감지. 데이터 손실 위험"
fi

# 7. 인프라 파괴
if match '(^| )terraform +destroy( |$)'; then
  block "terraform destroy 차단"
fi
if match '(^| )helm +uninstall( |$)'; then
  block "helm uninstall 차단"
fi
# kubectl delete --all 또는 namespace 삭제만 차단 (kubectl delete pod my-pod은 통과)
if match '(^| )kubectl +delete +.*(--all( |$)|namespace( |$))'; then
  block "kubectl delete --all/namespace 차단"
fi

# 8. 신뢰 불가 스크립트 파이프 실행
if match '(^| )(curl|wget) +.+ *\| *(sudo +)?(sh|bash|zsh|fish)( |$)'; then
  block "원격 스크립트의 파이프 실행 차단 (curl|wget … | sh)"
fi

# 9. 디스크 덮어쓰기
if match '(^| )dd +if='; then
  block "dd if= 차단. 디스크 덮어쓰기 위험"
fi
if match '> */dev/[sh]d[a-z]'; then
  block "디스크 디바이스 직접 쓰기 차단"
fi

# 10. 시크릿 파일·환경변수 출력 시도. .env.example 명시는 허용.
if match '(^| )cat +\.env(\.|$| )' && ! match '(^| )cat +\.env\.example( |$)'; then
  block "환경변수 파일(.env 류) 출력 시도 차단. .env.example만 허용"
fi
if match '(^| )echo +.*\$OPENAI_API_KEY'; then
  block "OPENAI_API_KEY 출력 시도 차단"
fi

# 11. publish (private 패키지라도 안전망)
if match '(^| )npm +publish( |$)'; then
  block "npm publish 차단 (이 프로젝트는 private)"
fi
if match '(^| )twine +upload( |$)'; then
  block "twine upload 차단"
fi

# 12. git commit --no-verify / -n (hook 우회 시도)
if match '(^| )git +commit( |$)' && match '(^| )(--no-verify|-n)( |$)'; then
  block "git commit --no-verify/-n 차단. hook 우회 시도"
fi

exit 0
