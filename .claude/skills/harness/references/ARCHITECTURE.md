# 아키텍처

> CLAUDE.md의 CRITICAL 규칙을 구체화한 **상세 아키텍처 문서**.
> 기술 스택, 프로젝트 구조, 패턴, 명령어를 한곳에 모은다.
> **필수 문서** — phase 시작 전에 채워야 한다 (`/harness` C 단계에서 게이트 작동).

## 필수 요소 (harness B-3 질의 카탈로그)

**공통 요소** (모든 카테고리 공통):

- 프로젝트 유형 — 신규 / 기존
- 언어
- 빌드 도구 · 패키지 매니저
- 테스트 프레임워크
- 프로젝트 구조 — 주요 디렉토리
- 명명·파일·스타일 규칙
- 명령어 — dev · build · test (`references/frameworks/<category>.md` "step.md AC 권장 커맨드"에서 후보 인용)

**카테고리 특화 요소**는 `references/frameworks/<category>.md`의 "추천 스택 옵션" 절을 그대로 인용해 객관식 옵션으로 제시한다:

- backend: 웹 프레임워크 / DB / ORM·Query / 마이그레이션 / 인증 / 로깅·관측
- frontend: UI 프레임워크 / 번들러 / CSS 시스템 / 상태 관리 / 라우팅 / 디자인 시스템
- fullstack: backend + frontend 요소 결합
- ai-agent: SDK / 모델 / 평가 프레임워크 / 툴 정의 / 메모리·세션 / token budget / 프롬프트 버저닝
- cli-library: 명령어 파서 / 배포 채널 / 호환성 범위
- mobile: 플랫폼 / UI 프레임워크 / 상태 관리 / 네이티브 브리지 / 배포 채널
- infra: IaC 도구 / 클라우드 / 오케스트레이션 / 시크릿 관리 / CI/CD / 정책 게이트
- data-pipeline: 오케스트레이션 / 변환 / 스토리지 / 스케줄·SLA / 품질 테스트

> 객관식이 가능한 단답형(언어·빌드 도구·테스트 프레임워크·DB 등)은 한 AskUserQuestion에 최대 4개까지 묶어도 무방.

## 프로젝트 유형
(신규/기존)

## 기술 스택
- 언어: {예: TypeScript strict mode}
- 프레임워크: {예: Next.js 15}
- 스타일링: {예: Tailwind CSS}
- 빌드 도구: ...
- 테스트 프레임워크: ...

## 프로젝트 구조
(주요 디렉터리와 파일의 트리 구조)

## 기존 패턴
- 라우팅: ...
- 상태 관리: ...
- API 계층: ...
- 데이터 저장소: ...
- 디자인 패턴: {예: Server Components 기본}

## 규칙
- 명명 규칙: ...
- 파일 구성 규칙: {예: 컴포넌트는 components/, 타입은 types/}
- 코드 스타일: ...

## 데이터 흐름
```
{데이터가 어떻게 흐르는지 (예:
사용자 입력 → Client Component → API Route → 외부 API → 응답 → UI 업데이트
)}
```

## 상태 관리
{상태 관리 방식 (예: 서버 상태는 Server Components, 클라이언트 상태는 useState/useReducer)}

## 제약 조건
(발견된 기술적 제약 조건, 예: 최소 버전, 플랫폼 요구 사항)

## 명령어
```bash
{예: npm run dev}      # 개발 서버
{예: npm run build}    # 프로덕션 빌드
```