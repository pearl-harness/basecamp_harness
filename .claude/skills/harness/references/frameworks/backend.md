# Backend 프로젝트 가이드

## 카테고리 정의

서버 측 API·서비스를 만드는 프로젝트. HTTP/gRPC 엔드포인트, DB 액세스, 인증·인가, 비즈니스 로직을 다루지만 자체 UI는 거의 없다 (admin 한두 페이지가 있을 수는 있으나 주된 산출물이 아님).

## 감지 신호

- 마니페스트
  - Python: `pyproject.toml`/`requirements.txt` + `fastapi`·`flask`·`django`·`starlette`·`sanic`·`litestar`
  - Node: `package.json` + `express`·`fastify`·`nestjs`·`koa`·`hono` (단, `next`/`remix`는 fullstack)
  - Go: `go.mod` + `net/http`·`gin`·`echo`·`chi`·`fiber` 또는 `cmd/`에 HTTP 핸들러
  - Rust: `Cargo.toml` + `axum`·`actix-web`·`rocket`·`warp`
  - Java/Kotlin: `pom.xml`/`build.gradle*` + Spring Boot/Quarkus/Micronaut
  - Ruby: `Gemfile` + `rails`(API mode)·`sinatra`·`hanami`
- 디렉토리: `app/api/`·`internal/handler/`·`src/controllers/`·`routes/`·`migrations/`·`alembic/`
- 키워드: "REST API"·"엔드포인트"·"마이크로서비스"·"GraphQL"·"gRPC"

## 추천 스택 옵션 (B-3 질의 선택지)

- **언어**: Python / Node.js / Go / Rust / Java / Kotlin / C# / Ruby
- **웹 프레임워크**: FastAPI · Express · NestJS · Gin · Echo · Axum · Spring Boot · ASP.NET Core · Rails(API) — 언어에 맞춰 후보 제시
- **DB**: PostgreSQL / MySQL / SQLite / MongoDB / DynamoDB / Redis(보조)
- **ORM / Query Builder**: SQLAlchemy · Prisma · TypeORM · Drizzle · GORM · sqlx · sqlc · Diesel · Hibernate / 또는 raw SQL
- **마이그레이션**: Alembic · Prisma Migrate · golang-migrate · Flyway · Liquibase
- **인증**: JWT · 세션 쿠키 · OAuth2 / OIDC · API key · mTLS
- **테스트**: pytest · jest/vitest · go test · cargo test · JUnit · RSpec
- **로깅·관측**: structlog · pino · zap · slog · Logback / OpenTelemetry · Prometheus · Sentry

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "Layered/Hexagonal — handler · service · repository 분리. 비즈니스 로직은 service에만 위치하며 handler·repository에는 두지 않는다."
  - "DB 접근은 repository를 통해서만. 핸들러에서 raw SQL/ORM 직접 호출 금지."
  - "외부 호출(HTTP·SMTP·S3 등)은 client adapter로 격리. 단위 테스트에서 mock 가능해야 한다."
- **개발 프로세스**
  - "마이그레이션 파일은 한 번 머지되면 수정·삭제 금지. 새 변경은 새 마이그레이션으로."
  - "외부 의존 코드는 통합 테스트로, 도메인 로직은 단위 테스트로 분리."
  - "OpenAPI/스키마 우선. 핸들러를 추가하기 전 스키마를 갱신한다."
- **금지 사항**
  - "SQL 문자열 결합 금지. 파라미터 바인딩 또는 ORM 사용."
  - "시크릿(API 키·DB 패스워드)은 환경변수만. 코드·커밋 금지."
  - "사용자 입력을 검증 없이 외부 시스템(파일·셸·DNS·HTTP)에 전달 금지 (SSRF·command injection 방어)."

## step.md AC 권장 커맨드

```bash
# Python (예: FastAPI)
ruff check . && mypy . && pytest -q

# Node.js (예: Express/NestJS)
npm run lint && npm run typecheck && npm test

# Go
go vet ./... && go test ./... -race -count=1

# Rust
cargo fmt --check && cargo clippy -- -D warnings && cargo test

# Java (Maven)
mvn -B verify
```

## 산출물 디렉토리 권장

- `src/` 또는 `app/` — 도메인 코드
- `migrations/` 또는 `alembic/versions/` — 스키마 변경
- `tests/` — unit·integration·e2e 분리
- `docs/api/` — OpenAPI/스키마 산출물
- `infra/` 또는 `deploy/` — Dockerfile·k8s manifest (또는 별도 infra 리포)

## DESIGN.md 활성화

**no** — admin UI 한두 페이지 같은 경계 사례만 사용자에게 yes/no 확인. 활성 시 톤앤매너 5종 질의 적용.

## E 게이트 추가 확인

- DB 마이그레이션 step이 포함되면 "rollback 절차가 step.md에 명시되었는지" 한 줄 안내
- 인증·인가 변경이 포함되면 "기존 토큰/세션 호환성" 확인
- 외부 API 호출이 새로 추가되면 "환경변수·시크릿 등록" 사전 확인

## 카테고리 특화 보안·운영 체크리스트

- SQL 인젝션 방어 — 파라미터 바인딩 / prepared statement
- 인증 우회 — 모든 보호 라우트에 미들웨어 적용 확인
- 입력 검증 — 스키마 기반(pydantic·zod·struct tag 등)
- 비밀번호 — bcrypt/argon2id, 평문 저장 금지
- Rate limiting · CORS · CSRF (브라우저 클라이언트가 있는 경우)
- 로그에 PII·시크릿 노출 금지
- 헬스체크 엔드포인트 (`/healthz`, `/readyz`)
- 에러 응답 표준화 (예: RFC 7807 problem+json)
