# CLI / Library 프로젝트 가이드

## 카테고리 정의

명령줄 도구 또는 다른 코드가 import해서 사용하는 라이브러리 프로젝트. UI 없음, 일반적으로 HTTP 서버도 없음. 공개 API/CLI 인터페이스의 안정성·호환성·문서가 가장 중요하다.

## 감지 신호

- 마니페스트
  - Python: `pyproject.toml` + `[project.scripts]` 또는 `console_scripts` entrypoint. `click`·`typer`·`argparse`·`fire` 의존성. (FastAPI/Django/Flask 없음)
  - Node: `package.json`에 `"bin"` 필드. `commander`·`yargs`·`oclif`·`citty`·`cac` 의존성.
  - Go: `go.mod` + `cmd/` 디렉토리 + `cobra`·`urfave/cli`. HTTP 핸들러 없음.
  - Rust: `Cargo.toml` + `[[bin]]` 또는 `clap`·`structopt`. 웹 프레임워크 없음.
- 디렉토리: `cli/`·`bin/`·`cmd/`·`src/cli/`·`commands/`
- 키워드: "CLI"·"라이브러리"·"SDK"·"패키지"·"npm package"·"PyPI"

## 추천 스택 옵션 (B-3 질의 선택지)

- **언어**: Python / Node.js / Go / Rust / Ruby / Bash
- **명령어 파서**: click · typer · argparse · fire · commander · yargs · oclif · cobra · urfave/cli · clap · thor
- **패키지·배포 채널**: npm · PyPI · Homebrew · cargo (crates.io) · Go modules (`go install`) · GitHub Releases (binary)
- **호환성 범위**: 지원 OS · 지원 언어 버전(예: Python 3.10+ · Node 20+ · Go 1.22+) · 지원 아키텍처 (x86_64·arm64)
- **테스트**: pytest · jest/vitest · go test · cargo test · bats(shell)
- **문서·헬프**: 자동 도움말 + README + CHANGELOG (Keep a Changelog) + man page (optional)

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "공개 API는 명시적 export만. internal helper는 비공개 모듈에 둔다 (`_internal/` 또는 `internal/`)."
  - "side effect는 lazy. import 시점에 네트워크·파일 I/O 실행 금지."
  - "의존성 최소화 — 가능한 한 표준 라이브러리만. 외부 패키지 추가는 ADR로."
- **개발 프로세스**
  - "Semantic Versioning. breaking change는 major 버전·ADR."
  - "CHANGELOG.md를 매 릴리스마다 갱신."
  - "모든 공개 함수·CLI 옵션에 doctest 또는 example."
- **금지 사항**
  - "공개 API 시그니처 silent change 금지 — deprecation 경고 1단계 거친 뒤 다음 major에서만 제거."
  - "환경변수·홈 디렉토리 임의 쓰기 금지 — `XDG_CONFIG_HOME` 등 표준 따름."
  - "stderr/stdout 혼동 금지 — 결과는 stdout, 메시지는 stderr."

## step.md AC 권장 커맨드

```bash
# Python
ruff check . && mypy . && pytest --cov=src -q && python -m build

# Node
npm run lint && npm run typecheck && npm test && npm pack --dry-run

# Go
go vet ./... && go test ./... -race && go build ./...

# Rust
cargo fmt --check && cargo clippy -- -D warnings && cargo test && cargo build --release

# Shell
shellcheck script.sh && bats tests/
```

## 산출물 디렉토리 권장

- `src/<package>/` 또는 `lib/` 또는 `internal/`
- `cmd/` 또는 `cli/` — 명령어 진입점
- `tests/` — unit + 통합 + golden file
- `examples/` — 사용 예제 (README에서 참조)
- `docs/` — 추가 문서 (mkdocs/typedoc)
- `CHANGELOG.md` · `README.md` · `LICENSE`
- 배포 설정: `pyproject.toml` · `package.json` · `goreleaser.yml` · `release-plz.toml`

## DESIGN.md 활성화

**no** — TUI(터미널 UI)를 본격적으로 만드는 경계 사례만 사용자에게 yes/no 확인.

## E 게이트 추가 확인

- 버전 bump 여부 (semver — major/minor/patch 어느 쪽?)
- CHANGELOG 갱신 step 포함 여부
- 공개 API 변경 시 deprecation 경고가 있는지
- 배포 채널 동기화 (npm·PyPI·Homebrew 등 다중 채널이면 모두 갱신)
- CI에서 다중 OS·다중 언어 버전 매트릭스 실행 여부

## 카테고리 특화 보안·운영 체크리스트

- 사용자가 넘긴 경로·파일을 그대로 셸로 보내지 마라 (command injection 방어). `shell=False` + 리스트 인자.
- 의존성 supply chain — lockfile 커밋, `npm audit`/`pip-audit`/`cargo audit` 주기 실행
- 시크릿 로깅 금지 — 출력에 환경변수·키 포함 금지
- 출구 코드 표준화 — 0(성공) · 1(일반 오류) · 2(잘못된 사용) · 64+(BSD sysexits)
- 표준 입력 처리 — TTY 여부에 따라 동작 분기 (예: pipe 친화)
- 깃 hook·CI 배포 시 토큰 권한 최소화
