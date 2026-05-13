# Fullstack 프로젝트 가이드

## 카테고리 정의

같은 리포에 UI(브라우저)와 API(서버 라우트)를 함께 두는 프레임워크 기반 프로젝트. 한 코드베이스에서 SSR/SSG·서버 액션·API 라우트·UI 컴포넌트를 모두 다룬다.

## 감지 신호

- 마니페스트
  - `package.json` + `next` → **Next.js**
  - + `@remix-run/*` → **Remix**
  - + `nuxt` → **Nuxt**
  - + `@sveltejs/kit` → **SvelteKit**
  - + `astro` → **Astro** (정적 + 서버 라우트)
  - + `solid-start` → **SolidStart**
  - Python: `pyproject.toml` + `django` (템플릿 렌더링 함께) — Django 풀스택
  - Ruby: `Gemfile` + `rails` (API + view) — Rails 풀스택
- 디렉토리: `app/`(Next App Router)·`pages/`·`app/api/`·`server/`·`routes/`·`templates/`(Django)
- 키워드: "SSR"·"풀스택"·"서버 컴포넌트"·"서버 액션"

## 추천 스택 옵션 (B-3 질의 선택지)

**프론트엔드 측**:
- 언어: TypeScript / JavaScript
- 풀스택 프레임워크: Next.js · Remix · Nuxt · SvelteKit · Astro · SolidStart · Django · Rails
- 스타일링: Tailwind CSS · CSS Modules · vanilla-extract · 일반 CSS
- 상태: useState/useReducer · Zustand · Jotai · TanStack Query · server state(서버 컴포넌트)
- 디자인 시스템: shadcn/ui · Radix · Headless UI · 자체

**백엔드 측**:
- DB: PostgreSQL · MySQL · SQLite · MongoDB
- ORM/Query: Prisma · Drizzle · Kysely · TypeORM · SQLAlchemy(Django는 ORM 내장)
- 인증: NextAuth/Auth.js · Lucia · Clerk · Supabase Auth · Django auth · Devise
- 마이그레이션: Prisma Migrate · Drizzle Kit · Alembic · Active Record Migrations

**테스트**: Vitest · Jest · Playwright (e2e) · pytest · RSpec

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "서버 라우트(`app/api/*`·`server/`·`routes/+server.*`)에서만 외부 API·DB 호출. 클라이언트 컴포넌트에서 직접 호출 금지."
  - "도메인 로직은 `lib/` 또는 `core/`에 격리. UI(`components/`·`pages/`)와 분리."
  - "React/Vue/Svelte는 기본 Server Component·SSR. 상태·이벤트 필요 시에만 클라이언트 전환(`'use client'` 등)."
- **개발 프로세스**
  - "API 라우트 입력은 진입부에서 schema 검증 (zod/valibot/pydantic)."
  - "디자인 토큰(DESIGN.md)을 어기는 hex 직박 금지."
  - "환경변수 — 클라이언트 노출 변수와 서버 전용 변수의 prefix를 명확히 구분."
- **금지 사항**
  - "클라이언트 번들에 서버 전용 SDK(예: OpenAI·DB 클라이언트) import 금지."
  - "신뢰 경계 — 사용자 입력 URL/경로를 검증 없이 fetch·readFile 금지(SSRF·path traversal)."
  - "SQL 문자열 결합 금지 — ORM/parameter binding 사용."

## step.md AC 권장 커맨드

```bash
# Next/Remix/SvelteKit
npm run lint && npm run typecheck && npm run build && npm test

# Django
ruff check . && mypy . && pytest -q && python manage.py check

# Rails
bundle exec rubocop && bundle exec rspec
```

## 산출물 디렉토리 권장

- `app/` 또는 `pages/` — 페이지·라우트
- `app/api/` 또는 `server/` 또는 `routes/+server.ts` — 서버 라우트
- `components/` — UI 컴포넌트
- `lib/` 또는 `core/` — 도메인 로직 (extractor·analyzer 등)
- `prisma/`·`drizzle/`·`migrations/` — 스키마
- `types/` — 공유 타입
- `tests/`·`e2e/`

## DESIGN.md 활성화

**yes** — UI 비중이 크므로 톤앤매너 5종 + 보조 5종 질의 권장.

## E 게이트 추가 확인

- DB 마이그레이션이 step에 포함되면 "production 마이그레이션 순서 — 코드 배포 vs 마이그레이션 선후" 안내
- 서버 액션·API 라우트의 인증 미들웨어 적용 여부
- 환경변수 (서버 전용 / 클라이언트 노출) 분리 점검
- 이미지 최적화(`next/image` 등) 사용 여부

## 카테고리 특화 보안·운영 체크리스트

- 모든 서버 라우트에 입력 검증 + 인증 미들웨어
- 환경변수 노출 prefix 검토 (예: `NEXT_PUBLIC_`·`VITE_`·`PUBLIC_`)
- CSRF 보호 — 서버 액션·POST 라우트
- SSRF — 사용자 URL fetch는 호스트 허용리스트
- XSS — 사용자 HTML 렌더 금지 또는 sanitize
- 데이터 페칭 캐시 정책 (stale-while-revalidate 등) 명시
- 빌드 산출물 크기·hydration 비용 모니터링
- 한국어·다국어·SEO meta 점검
