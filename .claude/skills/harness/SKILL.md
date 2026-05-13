---
name: harness
description: |
  이 프로젝트의 Harness 프레임워크 워크플로우 가이드. 새 기능 구현 단계를 설계하고
  phases/ 파일을 생성하거나, 문서 점검·논의·step 설계·실행 과정을 진행할 때 사용한다.
  사용자가 "하네스", "harness", "phase", "step 설계", "구현 계획", "run_phases", "/harness"를 언급하거나, phases/ 파일 생성·에러 복구·docs 점검을 요청할 때 반드시 이 스킬을 사용하라.
  UI 없는 작업에서도, 백엔드·프론트엔드·풀스택·AI Agent·CLI·라이브러리·모바일·인프라·데이터 파이프라인 어떤 카테고리에서도 적용된다.
---

## 개요

이 프로젝트는 `scripts/run_phases.py`가 step 파일을 순차 실행하는 Harness 프레임워크를 사용한다. 워크플로우는 **A → B → C → D → E** 5단계로 진행하며, **A는 항상 먼저 실행한다.**

C(Step 설계)와 E(실행) 진입 직전에는 반드시 사용자 승인 게이트를 거친다. A에서 이전 phase의 미완료·차단 상태를 모두 점검(resume guard)하고 프레임워크 카테고리를 자동 감지해 이후 분기에 사용한다. 카테고리별 상세 가이드는 `references/frameworks/<category>.md`에 있다.

```
A. 탐색  →  [resume guard / B 진행 여부 yes/no]    →  B. 논의
B. 논의  →  C 게이트 (★ 사용자 승인)                  →  C. Step 설계
C. 설계  →  D. 파일 생성
D. 생성  →  [step.md 자기완결성 자동 점검]           →  E 게이트 (★ 사용자 승인) → E. 실행
```

> **워크플로우 단계 0은 폐기되었다.** `phases/0-mvp/`나 `step 0` 같은 인덱스는 워크플로우 단계와 무관하다 (phase·step 번호는 0부터 시작하는 관습).

> **언어 가정**: 휴리스틱(placeholder 검사·step.md 자기완결성 점검 패턴·필수 섹션 정확 일치)은 한국어 작성을 가정해 의도적으로 좁게 둔다. 영어 패턴 추가는 references/ 템플릿의 의도적 영어 코드성 표기(`{colors.primary}`·`{spacing.*}` 등)에 false positive를 일으키므로 추가하지 않는다. 다국어 프로젝트라면 패턴을 별도로 확장한다.

---

## A. 탐색 — 상태 점검 + 카테고리 감지 + resume guard

A는 **읽기 전용 진단 단계**다. docs 파일을 자동 생성·덮어쓰지 않는다. 부족한 항목을 식별해 B 단계 큐에 적재한다.

### A-1. resume guard

`phases/index.json`이 존재하면 **모든 phase status를 스캔**한다. `error`·`blocked` 상태의 phase가 하나라도 있으면 사용자에게 **일괄 보고**한다:

> "다음 phase가 미해결입니다: `<dir1>` (error: ...) / `<dir2>` (blocked: ...). 새 phase를 시작하기 전에 해결을 권합니다. (1) 이전 건 모두 해결 / (2) 특정 건만 해결 / (3) 새 phase 강행"

기본은 (1)·(2)를 권한다. (3)은 사용자가 의도를 명확히 밝힐 때만. `run_phases.py`의 `_check_blockers()`도 차단하지만 SKILL이 사전에 한 번에 짚는다.

### A-2. 인프라 점검

- `scripts/run_phases.py`가 프로젝트에 존재하는지 확인. 없으면 `.claude/skills/harness/scripts/run_phases.py`에서 자동 복사하고 사용자에게 1회 알린다(승인 없이 — 의존성).
- `phases/` 디렉토리 존재 여부 확인. 없으면 D 단계에서 생성 예정으로 표시.

### A-3. 프레임워크 카테고리 자동 감지

| 카테고리 | 정의 | 핵심 마니페스트 |
|---------|------|---------------|
| `backend` | 서버측 API/서비스. UI 거의 없음 | FastAPI/Express/Spring 등 서버 프레임워크 |
| `frontend` | 브라우저 SPA·정적 사이트 | `package.json` + Vite/React/Vue/Svelte (풀스택 제외) |
| `fullstack` | UI + 서버 라우트 함께 | Next.js · Remix · Nuxt · SvelteKit · Django · Rails |
| `ai-agent` | LLM SDK 기반 에이전트·평가 | anthropic·openai·langchain + `evals/`·`prompts/` |
| `cli-library` | CLI 도구 또는 라이브러리·SDK | `[project.scripts]`·`bin`·`cmd/` |
| `mobile` | iOS/Android/크로스 앱 | `*.xcodeproj` · Android `build.gradle` · `pubspec.yaml` · `react-native` |
| `infra` | IaC·k8s·CI/CD | `*.tf` · `Pulumi.yaml` · `Chart.yaml` · `k8s/` |
| `data-pipeline` | ETL/ELT·DAG·dbt | `dbt_project.yml` · Airflow `dags/` · Dagster · Prefect |

**상세 감지 신호**(디렉토리 패턴·의존성 키워드·키워드 매칭 등)는 `references/frameworks/<category>.md`의 "감지 신호" 절에 단일 진실 소스로 둔다.

판정 우선순위:
1. 가장 강한 신호(예: `dbt_project.yml` → `data-pipeline`)부터 검사
2. 풀스택 프레임워크가 보이면 frontend·backend가 아니라 `fullstack`
3. 여러 카테고리 신호가 겹치면 사용자에게 객관식으로 확인

> **모노레포**: sub-path마다 다른 카테고리가 보이면 sub-path 단위로 별도 phase를 만드는 것을 권장한다. 본격적 다중 카테고리 phase 지원은 별도 plan에서 다룬다.

감지된 카테고리를 `<category>`라 하자. **이 시점에 `references/frameworks/<category>.md`를 Read 도구로 읽어 둔다.** 이후 B·C·D·E 분기·추천 옵션·AC 커맨드·CRITICAL 후보·체크리스트가 모두 이 파일에서 나온다.

### A-4. 필수 문서 진단

다음 4개 파일을 점검 (보강 문서 카테고리는 폐지 — REQUIREMENTS·CLARIFY는 필수 문서·step.md에 흡수):

| 파일 | 역할 |
|------|------|
| `CLAUDE.md` | 항상 적용되는 핵심 규칙 |
| `docs/PRD.md` | 제품 목표·사용자·핵심 기능·MVP 범위 |
| `docs/ARCHITECTURE.md` | 기술 스택·구조·패턴·명령어 |
| `docs/ADR.md` | 기술 결정 이력 (append-only) |

각 파일별로 (1) 존재 여부, (2) placeholder 휴리스틱(한국어 `{한글}` 5개 이상) + 섹션 단위 빈 항목 추적을 수행한다. 5개 이하 placeholder만으로 통과시키지 않는다. `run_phases.py`의 `_check_required_docs()`보다 SKILL의 A-4가 더 깐깐하므로 통과 시 run_phases.py도 통과.

### A-5. UI 판정 (카테고리 기반)

- `frontend`·`fullstack`·`mobile` → **UI 작업** 자동 판정. `docs/DESIGN.md` 보강 큐에 포함
- `backend`·`ai-agent`·`cli-library`·`infra`·`data-pipeline` → **비-UI** 자동. DESIGN.md 스킵
- 경계 사례(admin UI 1페이지·데모 UI·본격 TUI 등) → 사용자에게 yes/no 1회

### A-6. 진단 요약 보고

```
- 카테고리: <category>
- 신규 생성: [파일 목록 — 0건 이상]
- 요소 보강: [파일별 누락 섹션 — 0건 이상]
- UI 판정: yes / no / 경계
- run_phases.py: OK / 자동 복사함
- 미해결 phase: clean / 해결 필요 (사유 목록)
```

### A-7. B 진입 여부 yes/no

- 부족 항목이 있으면 B 필수
- 부족 항목 0건이어도 **"보강 없이 C로 진행할지" 매번 사용자에게 yes/no**

### A-8. 차단 게이트

필수 문서 비어 있거나 미작성이면 C 진입 차단. B에서 채워야 한다.

---

## B. 논의 — 사용자 질의로 필수 문서 채우기

A에서 식별한 부족 항목을 **요소 단위로 별도 AskUserQuestion** 호출로 채운다. 같은 파일 안의 응답은 모아 한 번에 파일에 쓴다. 모든 보강 질문에 "(현재 값 유지)" 옵션 포함.

각 파일별 요소 카탈로그는 references/에 위임한다:

- **B-1. CLAUDE.md** — `references/CLAUDE.md` "필수 요소 (harness B-1 질의 카탈로그)"
- **B-2. PRD.md** — `references/PRD.md` "필수 요소 (harness B-2 질의 카탈로그)"
- **B-3. ARCHITECTURE.md** — `references/ARCHITECTURE.md` "필수 요소 (harness B-3 질의 카탈로그)"의 공통 요소 + `references/frameworks/<category>.md` "추천 스택 옵션"의 카테고리 특화 요소
- **B-4. ADR.md** — `references/ADR.md` "필수 요소 (harness B-4 질의 카탈로그)"
- **B-5. DESIGN.md** — (UI 활성 카테고리만) `references/DESIGN.md` "필수 요소 (harness B-5 톤앤매너 카탈로그)"의 핵심 5 + 보조 5

> **질문 압축 가이드**: 단답·객관식 항목은 한 AskUserQuestion에 최대 4개까지 묶어도 무방. 서술형은 별도로 묻는다.

### B-6. 기존 파일 보강

A에서 추적한 비어있는 섹션만 질문한다. 채워진 섹션은 손대지 않는다.

### B-7. 일관성 가벼운 검사

B 종료 직전 PRD·ARCHITECTURE·DESIGN.md 사이 명백한 모순(다크모드 vs 라이트 토큰, CLI 도구 vs 디자인 시스템 풀 세트 등)을 grep 수준 1회 확인. 충돌 시 한 줄 경고만 — 자동 수정 안 함.

---

## C. Step 설계 — 구현 계획 작성

### C 게이트 (★ 사용자 승인 필수)

C 본문 시작 전 한 번 사용자에게 명시적 승인을 받는다. 제시 내용:

- 필수 문서 최종 상태 한 줄 (모두 OK / N개 부족 — 부족 시 C 진입 차단)
- 카테고리 · UI 판정 한 줄
- 제안 step 분할 방향 한 줄 (예: "프로젝트 셋업 → 핵심 타입/모델 → API → UI → 테스트, 총 5 step")

응답: **진행** → C 본문 / **수정 요청** → 분할 재조정 후 다시 게이트 / **보류** → 워크플로우 종료

### 설계 원칙

1. **Scope 최소화** — 하나의 step에서 하나의 레이어/모듈만. 여러 모듈을 동시에 수정해야 하면 쪼갠다
2. **자기완결성** — 각 step은 독립된 Claude 세션에서 실행. "이전 대화에서 논의한 바와 같이" 같은 외부 참조 금지. 필요한 정보는 전부 파일 안에
3. **사전 준비 강제** — 관련 문서 경로와 이전 step에서 생성/수정된 파일 경로 명시
4. **시그니처 수준 지시** — 함수/클래스 인터페이스만 제시, 내부 구현은 에이전트 재량. 단, 설계 의도를 깨는 핵심 규칙은 명시
5. **AC는 실행 가능한 커맨드** — `references/frameworks/<category>.md` "step.md AC 권장 커맨드"에서 가져온 실제 실행 가능한 검증 커맨드
6. **주의사항은 구체적으로** — "조심해라" 대신 "X를 하지 마라. 이유: Y"
7. **네이밍** — step name은 kebab-case slug (예: `project-setup`, `api-layer`)

### Step 개수 가이드 (카테고리·규모 조정)

절대치(3~7)가 아니라 카테고리·규모에 맞춘다:

- **MVP**: 3~5 step
- **풀스택 신규 기능**: 5~8 step
- **인프라 변경·리팩토링·hotfix**: 1~3 step

너무 많으면 오버헤드, 너무 적으면 자기완결성이 깨진다.

> 기존 REQUIREMENTS.md가 다루던 기능 단위 입출력/제약은 이제 step.md "작업" 절 시그니처 + "금지사항" 절에서 다룬다.

---

## D. 파일 생성

사용자가 계획을 승인하면 산출물을 생성한다.

산출물 스키마(`phases/index.json` · `phases/{task}/index.json`), step.md 템플릿, JSON Schema 명세, 자기완결성 자동 점검 패턴, AC 실행 가능성 가벼운 검증, decisions.md 형식, 에러 복구 한 줄 명령은 모두 **`references/PHASES.md`**에 모여 있다. D 단계 전체에서 이 파일을 참조한다.

D 출구에서 자기완결성 자동 점검을 수행하고, 위반 항목은 자동 수정 없이 모아 E 게이트 보고에 함께 전달한다.

---

## E. 실행

### E 게이트 (★ 포괄 번들 — 사용자 승인 필수)

E 본문 시작 전 다음 정보를 한 번에 묶어 보여주고 yes/no:

- 생성된 phase 디렉토리 트리 한 줄
- step 목록: `step0 (name) — pending`, …
- 예상 브랜치: `feat-{task-name}`
- `--push` 옵션 여부 (yes/no)
- claude CLI 존재 확인: `which claude` 결과 (없으면 안내 후 멈춤)
- step.md 자기완결성 점검 결과: 위반 0건 / N건 (N건이면 무시할지 수정할지 사용자 결정)
- **phase 예상 비용** 한 줄 — step 수 × 기본 호출당 평균(~50k tokens, ~90s) 휴리스틱 추정. ai-agent·infra처럼 비싼 카테고리는 카테고리 가이드 권장치를 우선
- **종료 조건 안내** — completed 후 다음 흐름 (다음 phase / 머지·PR / 배포 / 회고). `references/PHASES.md` "종료 조건" 참조

추가로 카테고리별 점검을 `references/frameworks/<category>.md` "E 게이트 추가 확인"에서 가져와 함께 표시:

- **backend**: DB 마이그레이션 rollback 절차, 인증·인가 변경의 토큰 호환성
- **frontend / fullstack / mobile**: 비주얼 회귀·접근성·Web Vitals 회귀 안내
- **ai-agent**: 평가 셋·token budget 사전 추정
- **infra**: 적용 환경 (dev/stage/prod), state lock·롤백, blast radius
- **data-pipeline**: 백필·재처리, 다운스트림 lineage, 스키마 호환성

### E 본문

```bash
python3 scripts/run_phases.py {task-name}        # 순차 실행
python3 scripts/run_phases.py {task-name} --push  # 실행 후 push
```

run_phases.py가 자동으로 처리하는 것:
- `feat-{task-name}` 브랜치 생성/checkout
- 가드레일 주입 — CLAUDE.md + docs/*.md를 매 step 프롬프트에 포함
- 컨텍스트 누적 — 완료된 step summary를 다음 step에 전달
- 자가 교정 — 실패 시 최대 3회 재시도하며 이전 에러를 프롬프트에 피드백
- 2단계 커밋 — 코드(`feat`)와 메타데이터(`chore`) 분리
- 타임스탬프 — `started_at`·`completed_at`·`failed_at`·`blocked_at` 자동 기록

### 에러 복구

- `error`/`blocked` 발생 시 `references/PHASES.md` "에러 복구 — 한 줄 명령"의 자동화 명령을 사용해 해당 step `status`를 `pending`으로 되돌리고 재실행
- **JSON 손상 시 (F13 fix)**: `_read_index_safe()`가 git HEAD 본문으로 자동 복구 — 사용자 개입 불필요
- **timeout (1800s)**: 자동 error 처리·재시도
- **`claude` CLI 미설치 (exit code 4)**: 설치 후 재시작

---

## 결정 이력 (decisions.md) — 권장·옵션

C 게이트·E 게이트 응답, B 단계 사용자 답변 요지, A-5 UI 판정 근거를 `phases/{task-name}/decisions.md`에 한 줄씩 기록하면 사후 분석이 쉬워진다. 형식은 `references/PHASES.md` "decisions.md" 참조.

> **필수 아님**: 사용자가 decisions.md를 만들지 않아도 워크플로우는 동일하게 동작한다. run_phases.py는 이 파일을 읽지 않는다. 매 phase에 잡일을 줄이고 싶으면 생략 가능.
> **위치 주의**: `docs/` 안이 아닌 `phases/{task-name}/` 안에 둔다. docs/*.md는 매 step 프롬프트에 자동 주입되므로 거기 두면 노이즈가 된다.

---

## 동기화 정책

`scripts/run_phases.py`(프로젝트)와 `.claude/skills/harness/scripts/run_phases.py`(스킬)는 동일하게 유지한다. 한쪽을 수정하면 즉시 반대편으로 복사 — drift는 같은 결함의 재발을 막지 못한다.

---

## 참조 문서 (references/)

- `references/CLAUDE.md` — CLAUDE.md 작성 가이드 (B-1)
- `references/PRD.md` — PRD 템플릿 + B-2 카탈로그
- `references/ARCHITECTURE.md` — 아키텍처 템플릿 + B-3 공통·카테고리 분기
- `references/ADR.md` — ADR 템플릿 + B-4 카탈로그
- `references/DESIGN.md` — 디자인 시스템 템플릿 + B-5 톤앤매너 (UI 활성 시)
- `references/PHASES.md` — D 산출물 스키마·step.md 템플릿·자기완결성 점검·AC 검증·decisions.md 형식·에러 복구 명령·종료 조건
- `references/frameworks/<category>.md` — A-3에서 감지한 카테고리의 상세 가이드 (감지 신호·추천 스택·AC 커맨드·CRITICAL 후보·산출물 디렉토리·E 게이트 추가 확인·보안 체크리스트)

지원 카테고리: `backend`, `frontend`, `fullstack`, `ai-agent`, `cli-library`, `mobile`, `infra`, `data-pipeline`.
