# Phase·Step 산출물 가이드 (D 단계 종합)

> harness D 단계가 생성하는 모든 산출물의 스키마·템플릿·점검·복구 절차를 한곳에 모은다.
> SKILL.md는 흐름만 다루고, 구체 형식·검증 패턴·자동화 명령은 이 파일을 참조한다.

---

## 1. `phases/index.json` — 전체 현황

phase 디렉토리들의 진행 상태를 한눈에 보는 인덱스.

```json
{
  "phases": [
    { "dir": "0-mvp", "status": "pending" }
  ]
}
```

### 스키마 (의사 명세)

| 필드 | 타입 | 필수 | 비고 |
|------|------|------|------|
| `phases` | `Array<PhaseEntry>` | ✓ | 추가 시 append |
| `phases[].dir` | `string` | ✓ | task 디렉토리명 (kebab-case 권장, 인덱스 prefix는 자유) |
| `phases[].status` | `enum` | ✓ | `"pending" \| "completed" \| "error" \| "blocked"` |
| `phases[].completed_at` | `string` (ISO 8601) | 자동 | `run_phases.py`가 기록 |
| `phases[].failed_at` | `string` (ISO 8601) | 자동 | 동상 |
| `phases[].blocked_at` | `string` (ISO 8601) | 자동 | 동상 |

> 생성 시 타임스탬프는 넣지 않는다. `run_phases.py`가 상태 전이 시 채운다.

---

## 2. `phases/{task-name}/index.json` — task 상세

```json
{
  "project": "<프로젝트명>",
  "phase": "<task-name>",
  "steps": [
    { "step": 0, "name": "project-setup", "status": "pending" },
    { "step": 1, "name": "core-types",    "status": "pending" },
    { "step": 2, "name": "api-layer",     "status": "pending" }
  ]
}
```

### 스키마 (의사 명세)

| 필드 | 타입 | 필수 | 비고 |
|------|------|------|------|
| `project` | `string` | ✓ | CLAUDE.md 참조 |
| `phase` | `string` | ✓ | 디렉토리명과 일치 |
| `created_at` | `string` (ISO 8601) | 자동 | run_phases.py가 첫 실행 시 추가 |
| `completed_at` | `string` (ISO 8601) | 자동 | 전체 phase 완료 시 |
| `steps` | `Array<StepEntry>` | ✓ |  |
| `steps[].step` | `integer` | ✓ | 0부터 시작 |
| `steps[].name` | `string` | ✓ | kebab-case slug |
| `steps[].status` | `enum` | ✓ | `"pending" \| "completed" \| "error" \| "blocked"` (초기값 모두 `pending`) |
| `steps[].started_at` | `string` (ISO 8601) | 자동 |  |
| `steps[].completed_at` | `string` (ISO 8601) | 자동 |  |
| `steps[].failed_at` | `string` (ISO 8601) | 자동 |  |
| `steps[].blocked_at` | `string` (ISO 8601) | 자동 |  |
| `steps[].summary` | `string` | 조건부 | `status: completed`일 때 산출물 한 줄 요약 (자식 Claude 세션이 기록) |
| `steps[].error_message` | `string` | 조건부 | `status: error`일 때 |
| `steps[].blocked_reason` | `string` | 조건부 | `status: blocked`일 때 |

> phase·step 번호의 `0`은 워크플로우 단계와 무관한 인덱스다. 워크플로우 단계 0은 폐기되었으며 phase·step의 0부터 시작 관습은 그대로 유지한다.

### 상태 전이 표

| 전이 | 기록되는 필드 | 기록 주체 |
|------|-------------|----------|
| → `completed` | `completed_at`, `summary` | Claude 세션(summary) + `run_phases.py`(timestamp) |
| → `error` | `failed_at`, `error_message` | Claude 세션(message) + `run_phases.py`(timestamp) |
| → `blocked` | `blocked_at`, `blocked_reason` | Claude 세션(reason) + `run_phases.py`(timestamp) |

`summary`는 step 완료 시 산출물 한 줄 요약. `run_phases.py`가 다음 step에 컨텍스트로 누적 전달하므로 **생성된 파일·핵심 결정**을 담아야 한다.

---

## 3. `phases/{task-name}/step{N}.md` — step 템플릿

```markdown
# Step {N}: {이름}

## 읽어야 할 파일

`CLAUDE.md`와 `docs/*.md`는 run_phases.py가 자동 주입한다. 이 섹션은 이 step이
**특히 의식해서 따라야 할** 문서나 이전 step 산출물을 강조하기 위한 곳이다.

- `/docs/ARCHITECTURE.md` — 코드 작성 step의 기본
- {필요 시: `/docs/DESIGN.md` (UI), `/docs/ADR.md` (기술 결정 근거), `/docs/PRD.md` (제품 결정)}
- {이전 step에서 생성/수정된 파일 경로}

이전 step에서 만들어진 코드를 꼼꼼히 읽고, 설계 의도를 이해한 뒤 작업하라.

## 작업

{구체적인 구현 지시. 파일 경로, 클래스/함수 시그니처, 로직 설명 포함.
코드 스니펫은 인터페이스/시그니처 수준만 제시하고 구현체는 에이전트에게 맡겨라.
단, 설계 의도에서 벗어나면 안 되는 핵심 규칙은 명확히 박아넣어라.
기존 REQUIREMENTS.md가 다루던 기능 단위 입력/출력/제약을 여기 시그니처로 흡수한다.}

## 인수 기준 (AC)

`references/frameworks/<category>.md`의 "step.md AC 권장 커맨드"에서 카테고리에 맞춰 가져온다.

\`\`\`bash
# fullstack/frontend 예시
npm run lint && npm run typecheck && npm run build && npm test

# backend (Python) 예시
ruff check . && mypy . && pytest -q

# ai-agent 예시
pytest -q && pytest evals/

# infra 예시
terraform fmt -check && terraform validate && terraform plan
\`\`\`

## 검증 절차

1. 위 AC 커맨드를 실행한다.
2. 아키텍처 체크리스트 확인:
   - ARCHITECTURE.md 디렉토리 구조를 따르는가?
   - ADR 기술 스택을 벗어나지 않았는가?
   - CLAUDE.md CRITICAL 규칙을 위반하지 않았는가?
3. 결과에 따라 `phases/{task-name}/index.json`의 해당 step을 업데이트:
   - 성공 → `"status": "completed"`, `"summary": "산출물 한 줄 요약"`
   - 수정 3회 실패 → `"status": "error"`, `"error_message": "구체적 에러 내용"`
   - 사용자 개입 필요 → `"status": "blocked"`, `"blocked_reason": "구체적 사유"` 후 즉시 중단

## 금지사항

- {이 step에서 하지 말아야 할 것. "X를 하지 마라. 이유: Y" 형식}
- 기존 테스트를 깨뜨리지 마라
- (기존 REQUIREMENTS.md "제약 조건"·"입력/출력 제약"을 여기에 흡수)
```

---

## 4. step.md 자기완결성 자동 점검 (D 단계 출구)

모든 step{N}.md 작성 직후 D 단계 출구에서 grep 수준으로 다음을 자동 점검한다. 위반은 자동 수정하지 않고 모아 E 게이트 보고에 함께 표시한다.

> **언어 가정**: 이하 패턴은 한국어 작성을 가정한다. 의도적으로 false positive를 최소화하기 위해 영어 패턴은 포함하지 않는다. 다국어 프로젝트라면 패턴을 별도로 확장한다.

### 4-1. 외부 참조 금지 문구

다음 문구가 step.md 본문에 등장하면 위반:

- `이전 대화`
- `앞서 논의한`
- `위에서 말한`
- `조금 전`
- `이전에 언급한`

step.md는 독립된 Claude 세션에서 실행되므로 이런 외부 참조는 자기완결성을 깬다.

### 4-2. 필수 섹션 헤더 존재

다음 5개 헤더가 모두 등장해야 한다 (정확 일치):

- `## 읽어야 할 파일`
- `## 작업`
- `## 인수 기준`
- `## 검증 절차`
- `## 금지사항`

### 4-3. AC 형식

`## 인수 기준` 절 안에 코드 블록(```` ``` ````) 또는 백틱 명령(`` `... ` ``)이 1개 이상 있어야 한다.

### 4-4. AC 실행 가능성 가벼운 검증 (#15)

`## 인수 기준` 절의 코드 블록에서 명령 첫 단어를 추출해 다음을 점검한다.

- **node 카테고리** (frontend·fullstack 일부·cli-library 일부·mobile-RN/Expo)
  - 첫 단어가 `npm`·`pnpm`·`yarn`·`bun`이고 `run` 다음에 오는 스크립트명이 `package.json`의 `scripts` 키에 존재하는지
  - 없으면 위반 후보 (사용자가 추가 예정일 수 있으므로 경고 수준)
- **python 카테고리** (backend·ai-agent·data-pipeline의 Python 위주)
  - 첫 단어가 `python`·`python3` 뒤의 `-m <module>` 모듈이 `pyproject.toml` `[project.scripts]` 또는 표준 사용 라이브러리(`pytest`·`ruff`·`mypy` 등)인지

**적용 범위 명시**: 위 두 카테고리의 **사용자 정의 스크립트**만 검사한다. `go test`·`cargo test`·`terraform plan`·`dbt build` 같은 표준 명령은 명령 자체가 도구이므로 검증 생략 — false positive 방지.

---

## 5. `phases/{task-name}/decisions.md` — 결정 이력 (권장·옵션)

각 phase 디렉토리 안에 두는 순수 관측 로그. C 게이트·E 게이트 응답, B 단계 사용자 답변 요지, A-5 UI 판정 근거 등을 한 줄씩 누적한다.

> **권장이지만 필수 아님**: 사용자가 decisions.md를 만들지 않아도 워크플로우는 동일하게 동작한다. `run_phases.py`는 이 파일을 읽지 않는다. 매 phase에 잡일을 줄이고 싶다면 생략.

> **위치 주의**: `docs/` 안이 아닌 `phases/{task-name}/` 안에 둔다. `docs/*.md`는 run_phases.py가 매 step 프롬프트에 자동 주입하므로 decisions.md를 거기 두면 컨텍스트 비대화·노이즈 위험.

### 형식

```markdown
# Decisions — phases/{task-name}

## A 단계
- 2026-05-12 카테고리 자동 감지: fullstack (signals: package.json + next.config.ts)
- 2026-05-12 UI 판정: yes (자동)
- 2026-05-12 이전 phase 상태: clean

## B 단계
- 2026-05-12 PRD "디자인 방향": 다크모드 고정 / 무채색 + 포인트
- 2026-05-12 ARCHITECTURE 스택: TypeScript / Next.js 15 / Tailwind / Vitest

## C 게이트
- 2026-05-12 분할 방향 승인: project-setup → core-types → api → ui → tests (5 step)

## E 게이트
- 2026-05-12 --push: yes, 예상 토큰 ~250k, 예상 시간 ~8분
- 2026-05-12 step.md 자기완결성 점검: 위반 0건
```

자유 형식이지만 날짜 + 한 줄 결정 형태를 권장. 사후에 "왜 이렇게 결정했는지" 추적이 가능해진다.

---

## 6. 에러 복구 — 한 줄 명령 (#20)

run_phases.py는 `error`/`blocked`를 자동으로 풀지 않는다. 사용자가 직접 `status`를 `pending`으로 되돌려야 한다. 다음 한 줄 명령으로 자동화한다 (Python 3 필요).

### 6-1. 특정 step을 pending으로 되돌리기

```bash
python3 -c "
import json, sys
p = 'phases/<task>/index.json'
n = <step_number>
d = json.load(open(p))
for s in d['steps']:
    if s['step'] == n:
        s['status'] = 'pending'
        s.pop('error_message', None)
        s.pop('blocked_reason', None)
json.dump(d, open(p, 'w'), indent=2, ensure_ascii=False)
"
```

`<task>`와 `<step_number>`를 채워 실행한다. 직후 `python3 scripts/run_phases.py <task>` 재실행.

### 6-2. JSON 손상 — 자동 복구 (F13 fix)

`run_phases.py`의 `_read_index_safe()`가 git HEAD 본문으로 자동 복구. 사용자 개입 불필요. 복구 사실은 로그에 한 줄 안내된다.

### 6-3. timeout

`STEP_TIMEOUT_SEC=1800`(30분) 초과 시 자동으로 error 처리·재시도 로직에 진입. 3회 실패 시 사용자가 6-1로 복구.

### 6-4. `claude` CLI 미설치 (exit code 4)

CLI 설치 후 동일 명령으로 재시작.

---

## 7. 종료 조건 (#23)

phase의 모든 step이 `completed`로 끝나면 `run_phases.py`가 phase 자체를 `completed`로 마킹하고 종료한다. 그 직후 권장 흐름:

- **다음 phase가 있다면**: `phases/index.json`을 확인해 다음 `pending` phase를 식별 → A 단계부터 다시 시작
- **마지막 phase였다면**: feature 브랜치 머지 / PR 생성 / 배포 / 회고 — 프로젝트 정책에 따라 선택
- **회고용 산출물 점검**: `phases/{task}/decisions.md` (있다면) + 각 step의 `summary`를 모아 사후 분석

종료 조건이 모호하면 사용자에게 명시적으로 묻는다 — 새 phase 시작 / 머지·배포 / 워크플로우 종료 중 어느 쪽인지.
