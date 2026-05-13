#!/usr/bin/env bash
# quality-gate.sh — manifest 자동 감지 후 카테고리별 quality 명령 실행.
# 호출: Claude Code Stop hook.
# 절대 `|| true` 추가하지 않는다. 한 명령이라도 실패하면 비-0 전파.
# 카테고리 미감지(unknown) 시에는 stderr 경고 + exit 0 (차단 안 함).
set -euo pipefail

detect_category() {
  if [ -f Chart.yaml ] || compgen -G "*.tf" > /dev/null 2>&1 || [ -f kustomization.yaml ]; then
    echo infra; return
  fi
  if [ -f dbt_project.yml ] || [ -d dags ]; then
    echo data-pipeline; return
  fi
  if { [ -d ios ] && [ -d android ]; } || [ -f app.json ]; then
    echo mobile; return
  fi
  if compgen -G "next.config.*" > /dev/null 2>&1 \
     && [ -f package.json ] && grep -qE '"react"[[:space:]]*:' package.json; then
    echo fullstack; return
  fi
  if compgen -G "vite.config.*" > /dev/null 2>&1 \
     && [ -f package.json ] && grep -qE '"(react|vue|svelte)"[[:space:]]*:' package.json; then
    echo frontend; return
  fi
  if [ -f package.json ] && grep -qE '"bin"[[:space:]]*:' package.json; then
    echo cli-library; return
  fi
  if [ -f setup.py ] && grep -q 'console_scripts' setup.py; then
    echo cli-library; return
  fi
  if [ -d prompts ] || [ -d evals ]; then
    if grep -qE '"(openai|@anthropic-ai/sdk|anthropic)"' package.json 2>/dev/null \
       || grep -qiE '(openai|anthropic)' pyproject.toml 2>/dev/null; then
      echo ai-agent; return
    fi
  fi
  if [ -f pyproject.toml ] && grep -qiE '(fastapi|django|flask)' pyproject.toml; then
    echo backend; return
  fi
  if [ -f package.json ] && grep -qE '"(express|fastify|koa|hono)"' package.json; then
    echo backend; return
  fi
  if [ -f go.mod ]; then
    echo backend; return
  fi
  echo unknown
}

run_node_base() {
  npm run typecheck
  npm run lint
  npm run build
  npm test -- --run
}

run_fullstack_or_frontend() { run_node_base; }

run_backend() {
  if [ -f pyproject.toml ]; then
    command -v ruff   > /dev/null && ruff check .
    command -v mypy   > /dev/null && mypy .
    command -v pytest > /dev/null && pytest
  elif [ -f package.json ]; then
    npm run typecheck
    npm run lint
    npm test -- --run
  elif [ -f go.mod ]; then
    go vet ./...
    go test ./...
  fi
}

run_mobile() {
  npm run lint
  npm test -- --run
  npx tsc --noEmit
}

run_infra() {
  if compgen -G "*.tf" > /dev/null 2>&1 && command -v terraform > /dev/null; then
    terraform fmt -check
    terraform validate
  fi
  if [ -f Chart.yaml ] && command -v helm > /dev/null; then
    helm lint
  fi
}

run_data_pipeline() {
  if [ -f dbt_project.yml ] && command -v dbt > /dev/null; then
    dbt parse
    dbt test
  elif [ -d dags ]; then
    command -v airflow > /dev/null && airflow dags list-import-errors
    command -v pytest  > /dev/null && pytest
  fi
}

run_cli_library() {
  if [ -f package.json ]; then
    npm run typecheck
    npm run lint
    npm test -- --run
    npm pack --dry-run > /dev/null
  elif [ -f setup.py ]; then
    command -v pytest > /dev/null && pytest
    python -m build --sdist > /dev/null
  fi
}

run_ai_agent() {
  if [ -f package.json ]; then
    npm run typecheck
    npm run lint
    npm test -- --run
    grep -qE '"build"[[:space:]]*:' package.json && npm run build
    grep -qE '"eval"[[:space:]]*:'  package.json && npm run eval
  fi
  if [ -d evals ] && command -v pytest > /dev/null; then
    pytest evals/
  fi
}

CATEGORY=$(detect_category)
echo "quality-gate: category=$CATEGORY" >&2

case "$CATEGORY" in
  fullstack|frontend) run_fullstack_or_frontend ;;
  backend)            run_backend ;;
  mobile)             run_mobile ;;
  infra)              run_infra ;;
  data-pipeline)      run_data_pipeline ;;
  cli-library)        run_cli_library ;;
  ai-agent)           run_ai_agent ;;
  unknown)
    echo "quality-gate: 카테고리 미감지 — 검사 스킵" >&2
    exit 0
    ;;
esac
