# basecamp_harness

Claude Code의 **`/harness`** 슬래시 커맨드를 위한 표준 구현체이자, 다른 프로젝트에 harness 워크플로우를 이식하는 부트스트랩 키트.

---

## 이 저장소가 무엇인가

이 저장소는 두 가지 역할을 동시에 수행한다.

1. **Harness 스킬의 표준 구현체**
   `.claude/skills/harness/` 안에 SKILL.md + `scripts/run_phases.py` + `references/` 가 모여 있다. 이 저장소를 그대로 열어 `claude`를 띄우고 `/harness` 를 호출하면 스킬이 동작한다.

2. **다른 프로젝트로 harness 를 이식하는 부트스트랩 키트**
   `scripts/install-harness.sh` 가 harness 스킬·hook·lefthook 설정을 임의의 대상 프로젝트로 복사한다. 대상 프로젝트는 그 즉시 `/harness` 를 사용할 수 있다.

> **언어 가정**: 휴리스틱(placeholder 검사·step.md 자기완결성 점검 패턴·필수 섹션 정확 일치)이 한국어 작성을 가정해 의도적으로 좁게 설계되어 있다. 다국어 프로젝트라면 패턴을 별도로 확장해야 한다.

---

## 디렉토리 구조

```
basecamp_harness/
├── .claude/
│   ├── settings.json                      # Claude Code 훅 등록 (Stop / PreToolUse[Bash])
│   ├── hooks/
│   │   ├── bash-guard.sh                  # 위험 명령 차단 (12 패턴) — Claude + lefthook 공용
│   │   └── quality-gate.sh                # 카테고리 자동 감지 + lint/typecheck/test/build
│   └── skills/harness/
│       ├── SKILL.md                       # Harness 워크플로우 가이드 (A→B→C→D→E)
│       ├── scripts/run_phases.py          # phase/step 순차 실행기 (PhaseRunner)
│       └── references/                    # 템플릿 + 카탈로그
│           ├── CLAUDE.md  PRD.md  ARCHITECTURE.md  ADR.md  DESIGN.md  PHASES.md
│           └── frameworks/                # 카테고리별 상세 (8종)
├── scripts/
│   └── install-harness.sh                 # 다른 프로젝트로 부트스트랩 이식
├── lefthook.yml                           # git pre-commit / commit-msg 가드레일
└── README.md
```

---

## Harness 워크플로우 한눈에

`/harness` 호출 시 스킬은 항상 5단계를 순서대로 따른다. **C·E 진입 직전에 사용자 승인 게이트가 있다.**

```
A. 탐색      →  [resume guard / B 진행 여부]   →  B. 논의
B. 논의      →  C 게이트 (★ 사용자 승인)       →  C. Step 설계
C. 설계      →  D. 파일 생성                   →  [step.md 자기완결성 자동 점검]
D. 생성      →  E 게이트 (★ 사용자 승인)       →  E. 실행 (run_phases.py)
```

| 단계 | 무엇을 하는가 |
|------|--------------|
| **A. 탐색** | 미해결 phase 점검(resume guard) → 카테고리 자동 감지 → 필수 문서(CLAUDE.md / docs/PRD·ARCHITECTURE·ADR.md) 진단. 읽기 전용. |
| **B. 논의** | A에서 식별된 부족한 섹션을 `AskUserQuestion` 으로 채워 필수 문서 작성. 채워진 섹션은 건드리지 않음. |
| **C. Step 설계** | 작업을 step 단위(kebab-case slug)로 분할. 각 step 은 독립 실행 가능해야 함(self-contained). 게이트에서 "진행/수정 재요청/보류" 선택. |
| **D. 파일 생성** | `phases/{task-name}/index.json` + `step{N}.md` 들 생성. 자동 점검: 외부 참조 금지·필수 섹션·AC 실행 가능성. |
| **E. 실행** | 게이트 통과 후 `run_phases.py` 가 step 을 순차 실행. 실패 시 3회 자가 재시도, 2단계 커밋(feat + chore), `feat-{task-name}` 브랜치. |

자세한 내용은 [`.claude/skills/harness/SKILL.md`](.claude/skills/harness/SKILL.md) 참조.

---

## 빠른 시작 — 이 저장소 안에서 직접 사용

### 사전 요구사항

- `claude` CLI ([설치 안내](https://docs.anthropic.com/claude/docs/claude-code))
- `python3` (3.8 이상 권장)
- `git`
- (선택) [lefthook](https://github.com/evilmartians/lefthook) — git 훅 자동 실행용

### 1) git 훅 설치

```bash
lefthook install
```

`pre-commit` (보호 브랜치 직접 commit 차단·`.env` 스테이징 차단·API key 패턴 차단) 과 `commit-msg` (Conventional Commits 강제) 훅이 등록된다.

### 2) Claude Code 실행 후 `/harness`

```bash
claude
# 프롬프트에 입력:
> /harness
```

스킬이 A 단계 진단을 출력한다. 보고 형식:

```
- 카테고리: backend
- 신규 생성: [docs/PRD.md, docs/ARCHITECTURE.md]
- 요소 보강: [CLAUDE.md: 금지사항 섹션 미작성]
- UI 판정: no
- run_phases.py: OK
- 미해결 phase: clean
```

### 3) B → C 게이트 → D → E 게이트

- A 보고를 보고 **B(논의)** 진행 여부 응답
- B 가 끝나면 **C 게이트** 에서 step 분할안 승인
- D 가 `phases/{task-name}/` 에 step 파일을 생성
- **E 게이트** 에서 phase 비용·점검 결과 확인 후 실행 승인

### 4) 직접 실행 (E 게이트 후 자동 실행되지만 수동 호출도 가능)

```bash
python3 scripts/run_phases.py {task-name}           # 순차 실행
python3 scripts/run_phases.py {task-name} --push    # 실행 후 git push
```

---

## 다른 프로젝트에 harness 적용하기

### 설치 (install-harness.sh 사용)

```bash
# basecamp_harness 저장소 안에서
bash scripts/install-harness.sh /path/to/your-project

# 기존 .claude/skills/harness/ 가 있으면 confirm 없이 덮어쓰기:
bash scripts/install-harness.sh --force /path/to/your-project
```

실제 출력 예시:

```
→ source: /Volumes/.../basecamp_harness
→ target: /path/to/your-project

✓ 설치 완료

복사된 파일:
  .claude/skills/harness/ (전체 트리)
  .claude/hooks/bash-guard.sh
  .claude/hooks/quality-gate.sh
  .claude/settings.json
  lefthook.yml

도메인 가정 점검 (수동 조정이 필요할 수 있음):
  - .claude/hooks/bash-guard.sh L134-141: OPENAI_API_KEY 출력 차단, npm publish 차단
  - lefthook.yml L18:                     API 키 패턴 (OPENAI/ANTHROPIC)
  - lefthook.yml L27:                     Conventional Commits prefix 목록

다음 단계:
  cd /path/to/your-project
  lefthook install   # git 훅 등록
  claude             # 그리고 프롬프트에 `/harness` 입력
```

### 복사 대상 / 복사 안 함

| 항목 | 동작 |
|------|------|
| `.claude/skills/harness/` (전체 트리) | 항상 복사. 기존 디렉토리 있으면 confirm 또는 `--force` |
| `.claude/hooks/bash-guard.sh`, `quality-gate.sh` | 실행권한 보존하여 복사 |
| `.claude/settings.json` | 항상 복사 |
| `lefthook.yml` | 대상에 없을 때만 복사. 있으면 사용자가 직접 머지 (`--force` 로도 안 덮어씀) |
| 루트 `CLAUDE.md`, `phases/`, `docs/*` | **복사 안 함** — harness 워크플로우(A→B→D)가 직접 작성 |
| `.claude/settings.local.json`, `.DS_Store`, `__pycache__` | 복사 안 함 |

### 설치 후 첫 실행

```bash
cd /path/to/your-project
lefthook install
claude
> /harness
```

A 단계가 즉시 동작하며, 필수 문서가 없으면 B 단계가 `CLAUDE.md` / `docs/PRD.md` / `docs/ARCHITECTURE.md` / `docs/ADR.md` 작성을 유도한다.

### 수동 설치 (스크립트를 쓰지 않는 경우)

스크립트와 동일하게 다음을 복사하면 된다:

```
.claude/skills/harness/   (전체)
.claude/hooks/bash-guard.sh
.claude/hooks/quality-gate.sh
.claude/settings.json
lefthook.yml              (대상에 없을 때만)
```

---

## 카테고리 자동 감지

A-3 단계가 manifest 파일과 디렉토리 패턴을 보고 8개 카테고리 중 하나로 분류한다. 카테고리에 따라 B의 추천 스택, step.md AC 명령, E 게이트 추가 점검이 분기된다.

| 카테고리 | 정의 | 핵심 마니페스트 |
|---------|------|---------------|
| `backend` | 서버측 API/서비스 (UI 거의 없음) | FastAPI / Express / Spring 등 |
| `frontend` | 브라우저 SPA·정적 사이트 | `package.json` + Vite + React/Vue/Svelte |
| `fullstack` | UI + 서버 라우트 함께 | Next.js · Remix · Nuxt · SvelteKit · Django · Rails |
| `ai-agent` | LLM SDK 기반 에이전트·평가 | anthropic / openai / langchain + `evals/` · `prompts/` |
| `cli-library` | CLI 도구 또는 라이브러리·SDK | `[project.scripts]` · `bin` · `cmd/` |
| `mobile` | iOS / Android / 크로스 앱 | `*.xcodeproj` · `build.gradle` · `pubspec.yaml` · `react-native` |
| `infra` | IaC · k8s · CI/CD | `*.tf` · `Pulumi.yaml` · `Chart.yaml` · `k8s/` |
| `data-pipeline` | ETL/ELT · DAG · dbt | `dbt_project.yml` · Airflow `dags/` · Dagster · Prefect |

상세 감지 신호와 카테고리별 가이드는 단일 진실 원본인 [`references/frameworks/<category>.md`](.claude/skills/harness/references/frameworks/) 에 있다.

---

## 필수 문서

A 단계가 다음 4개(+UI 카테고리는 5개) 파일을 점검한다. placeholder 휴리스틱(한국어 `{한글}` 5개 이상)으로 미작성 여부를 판정.

| 파일 | 역할 |
|------|------|
| `CLAUDE.md` | 항상 적용되는 핵심 규칙 (아키텍처 CRITICAL, 프로세스, 금지사항) |
| `docs/PRD.md` | 제품 목표·사용자·핵심 기능·MVP 범위 |
| `docs/ARCHITECTURE.md` | 기술 스택·구조·패턴·명령어 |
| `docs/ADR.md` | 기술 결정 이력 (append-only) |
| `docs/DESIGN.md` | 디자인 시스템 (frontend / fullstack / mobile 일 때만) |

각 파일의 작성 가이드와 질문 카탈로그는 [`references/`](.claude/skills/harness/references/) 안의 동명 파일에 있다.

---

## phase 실행 (run_phases.py)

```bash
python3 scripts/run_phases.py {task-name}           # 순차 실행
python3 scripts/run_phases.py {task-name} --push    # 실행 후 git push
```

**자동 동작**:

- `feat-{task-name}` 브랜치 생성/체크아웃
- 가드레일 주입 — `CLAUDE.md` + `docs/*.md` 를 매 step 프롬프트에 자동 포함
- 컨텍스트 누적 — 완료된 step summary 를 다음 step 프롬프트에 전달
- 자가 교정 — 실패 시 최대 3회 재시도, 이전 에러를 프롬프트에 피드백
- 2단계 커밋 — `feat({phase}): step N — {name}` (코드) + `chore({phase}): step N output` (메타)
- 타임스탬프 — `started_at` · `completed_at` · `failed_at` · `blocked_at` 자동 기록
- JSON 손상 자가 복구 — index.json 이 깨지면 `git show HEAD` 로 복원

**종료 코드**:

| 코드 | 의미 |
|------|------|
| 0 | 모든 step 완료 |
| 1 | 일반 에러 (3회 재시도 실패, git 사용 불가, phase dir 없음 등) |
| 2 | step 이 `blocked` 상태 — 사용자 개입 필요 |
| 3 | 필수 문서 미작성 — A→B 단계로 돌아가서 채워야 함 |
| 4 | `claude` CLI 가 PATH 에 없음 |

**에러 복구**: `error` / `blocked` 발생 시 step status 를 `pending` 으로 되돌리는 한 줄 명령은 [`references/PHASES.md`](.claude/skills/harness/references/PHASES.md) "에러 복구 — 한 줄 명령" 절 참조.

---

## 안전 장치

세 겹의 가드레일이 위험한 동작을 사전에 차단한다.

### `.claude/hooks/bash-guard.sh` — 12 위험 패턴 차단

Claude Code 의 `PreToolUse[Bash]` 훅과 lefthook `pre-commit` 양쪽에서 같은 스크립트를 사용 (단일 진실 원본).

차단 대상: 광범위한 `rm -rf /·~·.·*`, `git push --force`, `git reset --hard`, `git clean -fd`, 보호 브랜치 삭제, `DROP TABLE` / `TRUNCATE TABLE`, `terraform destroy` / `helm uninstall` / `kubectl delete --all`, `curl|sh` 류 untrusted pipe, `dd if=`, `.env` 파일 출력, `npm publish`, `git commit --no-verify`.

### `.claude/hooks/quality-gate.sh` — 카테고리별 품질 검증

Claude Code 의 `Stop` 훅에서 실행. 카테고리를 자동 감지해 다음을 실행:

- **Node 계열** (fullstack/frontend/cli-library/mobile): `npm run typecheck && npm run lint && npm run build && npm test`
- **Python backend**: `ruff check`, `mypy`, `pytest`
- **Go backend**: `go vet`, `go test`
- **infra**: `terraform fmt -check`, `terraform validate`, `helm lint`
- **data-pipeline**: `dbt parse/test` 또는 `airflow dags list-import-errors`, `pytest`
- **ai-agent**: 위 + `npm run eval` (스크립트 있을 때)

### `lefthook.yml` — git 직접 사용 경로 가드

- **pre-commit**:
  - `branch-guard` — `main` / `master` / `develop` 직접 commit 차단
  - `secret-scan` — `.env` 파일 스테이징 차단(`.env.example` 만 허용), `OPENAI_API_KEY=sk-...` / `ANTHROPIC_API_KEY=sk-...` 패턴 차단
- **commit-msg**:
  - `conventional` — `feat|fix|docs|refactor|test|chore` prefix 강제 (Conventional Commits)

---

## 참조 문서

`.claude/skills/harness/references/` 안의 7개 파일이 워크플로우의 단일 진실 원본 역할을 한다.

| 파일 | 용도 |
|------|------|
| [`CLAUDE.md`](.claude/skills/harness/references/CLAUDE.md) | CLAUDE.md 작성 가이드 (B-1 질의 카탈로그) |
| [`PRD.md`](.claude/skills/harness/references/PRD.md) | PRD 템플릿 + B-2 카탈로그 |
| [`ARCHITECTURE.md`](.claude/skills/harness/references/ARCHITECTURE.md) | 아키텍처 템플릿 + B-3 공통/카테고리 분기 |
| [`ADR.md`](.claude/skills/harness/references/ADR.md) | ADR 템플릿 + B-4 카탈로그 (append-only 규칙 포함) |
| [`DESIGN.md`](.claude/skills/harness/references/DESIGN.md) | 디자인 시스템 템플릿 + B-5 톤앤매너 카탈로그 (UI 활성 시) |
| [`PHASES.md`](.claude/skills/harness/references/PHASES.md) | D 산출물 스키마, step.md 템플릿, 자기완결성 점검, AC 검증, 에러 복구 명령 |
| [`frameworks/<category>.md`](.claude/skills/harness/references/frameworks/) | A-3 에서 감지한 카테고리의 상세 가이드 (8종) |

---

## 동기화 정책

`scripts/run_phases.py` (대상 프로젝트) 와 `.claude/skills/harness/scripts/run_phases.py` (스킬 본체) 는 항상 동일하게 유지한다. 한쪽을 수정하면 즉시 반대편으로 복사 — drift 는 같은 결함의 재발을 막지 못한다.
