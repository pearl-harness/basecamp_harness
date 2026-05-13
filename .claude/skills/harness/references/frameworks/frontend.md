# Frontend 프로젝트 가이드

## 카테고리 정의

브라우저에서 동작하는 단일 페이지·정적 사이트 등 UI 중심 프로젝트. API는 별도 백엔드에 호출만 한다 (자체 서버 라우트가 주된 산출물이 아님). 풀스택 프레임워크(Next.js·Remix 등)는 fullstack 카테고리.

## 감지 신호

- 마니페스트
  - `package.json` + `react`/`vue`/`svelte`/`solid`/`preact` (단, `next`/`remix`/`nuxt`/`sveltekit`/`astro`는 fullstack)
  - 번들러: `vite`·`webpack`·`parcel`·`rspack`·`esbuild`
- 디렉토리: `src/components/`·`src/pages/`·`src/routes/`·`public/`·`index.html`
- 키워드: "SPA"·"클라이언트 사이드"·"정적 사이트"·"대시보드"

## 추천 스택 옵션 (B-3 질의 선택지)

- **언어**: TypeScript / JavaScript
- **UI 프레임워크**: React · Vue · Svelte · Solid · Preact · Lit · 바닐라
- **번들러**: Vite · webpack · Parcel · Rspack
- **CSS 시스템**: Tailwind CSS · CSS Modules · styled-components · vanilla-extract · UnoCSS · SCSS · 일반 CSS
- **상태 관리**: useState/useReducer + Context · Zustand · Jotai · Redux Toolkit · Pinia · Svelte stores · TanStack Query (서버 상태)
- **라우팅**: React Router · TanStack Router · Vue Router · SvelteKit router (fullstack) · Wouter
- **데이터 페칭**: fetch + TanStack Query · SWR · Apollo (GraphQL) · 자체 client
- **테스트**: Vitest · Jest · Testing Library · Playwright (e2e)
- **디자인 시스템 (외부)**: shadcn/ui · Radix · Headless UI · Material UI · Chakra UI · Mantine · 자체 디자인 시스템(DESIGN.md)

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "API 호출은 dedicated client(`lib/api/*`)에서만. 컴포넌트에서 fetch 직접 호출 금지."
  - "상태는 가능한 한 콜로케이션. 페이지 전역 상태가 필요할 때만 store 사용."
  - "컴포넌트는 presentational·container 구분 또는 hook 추출로 책임 분리."
- **개발 프로세스**
  - "디자인 토큰(DESIGN.md)을 어기는 hex 직박 금지."
  - "접근성 — 이미지 alt, 버튼 라벨, 키보드 포커스 필수."
  - "Lighthouse / Web Vitals 회귀 체크."
- **금지 사항**
  - "환경변수에 시크릿(서버 키) 노출 금지 — 모든 `NEXT_PUBLIC_`·`VITE_`·`PUBLIC_` 접두 변수는 클라이언트 번들에 포함된다."
  - "런타임에 `eval`·`new Function` 사용 금지 (XSS)."
  - "콘솔 `console.log` 잔존 금지 (build 시 strip 권장)."

## step.md AC 권장 커맨드

```bash
npm run lint && npm run typecheck && npm run build && npm test

# 또는 (yarn/pnpm/bun에 맞춰 치환)
pnpm lint && pnpm typecheck && pnpm build && pnpm test

# e2e가 별도 명령이면 추가
npm run test:e2e
```

## 산출물 디렉토리 권장

- `src/components/` — 재사용 UI 컴포넌트
- `src/pages/` 또는 `src/routes/` — 라우트
- `src/lib/api/` — 백엔드 API client
- `src/lib/hooks/` — 커스텀 훅
- `src/styles/` — 글로벌 스타일·토큰 매핑
- `public/` — 정적 자산
- `tests/` 또는 `__tests__/` — Vitest/Jest
- `e2e/` — Playwright

## DESIGN.md 활성화

**yes** — 톤앤매너 5종 + 보조 5종 질의로 작성.

## E 게이트 추가 확인

- 비주얼 회귀 테스트(있다면) 실행 권장 안내
- Web Vitals / Lighthouse 점수 회귀 체크 권장 안내
- 접근성(axe-core 등) 점검 step이 있는지 확인
- 환경별 빌드 (`build:dev`·`build:prod`) 분리 여부 확인

## 카테고리 특화 보안·운영 체크리스트

- XSS — 사용자 입력을 `dangerouslySetInnerHTML` 등으로 렌더 금지
- 시크릿이 클라이언트 번들에 들어가지 않도록 환경변수 prefix 점검
- CSP(Content Security Policy) 헤더 — 서버에서 설정
- 의존성 audit — `npm audit` / `pnpm audit`
- 번들 사이즈 — 진입 청크 < 200KB (gzip) 권장
- 다크/라이트 모드 토큰 일관성 (DESIGN.md와 일치)
- 한국어·다국어 폰트 fallback 점검
