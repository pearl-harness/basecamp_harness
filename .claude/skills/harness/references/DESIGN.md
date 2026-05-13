# DESIGN.md: {프로젝트명}

> AI를 1등 독자로 한 디자인 시스템 — 색·타이포·간격·모서리·컴포넌트를 한 파일에.
> **조건부 필수** — UI 활성 카테고리(frontend·fullstack·mobile)일 때만. 비-UI 카테고리(backend·ai-agent·cli-library·infra·data-pipeline)에서는 스킵.
> 비어있으면 `/harness` A/B 단계에서 사용자와 함께 채운다.

## 필수 요소 (harness B-5 톤앤매너 카탈로그)

UI 활성 카테고리에서만 채운다. A-5에서 UI 판정이 yes로 결정된 경우 다음 톤앤매너 핵심 5종을 별도 AskUserQuestion으로 묻는다.

**핵심 5종**

1. **분위기 / 정서** — 도구·대시보드 / 마케팅 친화 / 엔터프라이즈·신뢰감
2. **감정 반응** — 차분함 / 활기참 / 신뢰감 / 명료함 중 1~2개
3. **밀도** — dense (정보 밀도 높음) / spacious (여백 강조)
4. **다크/라이트 모드** — 다크 고정 / 라이트 고정 / 시스템 따름
5. **주조색 톤** — 무채색 + 포인트 / 단일 브랜드 컬러 / 다채로움

**보조 5종** (필요 시)

6. 폰트 전략 — 단일 폰트 / 본문+제목 2개 / 영문+한글 페어링
7. 곡률 톤 — sm 기술적·단정 / md 표준 / lg 친근 / full 알약
8. 레이아웃 정렬 — 좌측 정렬 기본 / 중앙 정렬 / 그리드형
9. Elevation 전략 — drop-shadow / tonal-layers / glassmorphism
10. 한 화면 강조 횟수 규칙 — primary 색을 한 화면에 N회 이하 사용

응답은 아래 본문 템플릿의 토큰·Overview·Colors·Typography·Layout·Elevation·Shapes·Components·Do's and Don'ts 절에 매핑해 작성한다. hex 등 세부는 사용자 응답 기반 합리적 기본값(예: 무채색 다크 → `surface #141414`)으로 채운다.

> 비-UI 카테고리에서는 이 파일을 생성하지 않는다. 경계 사례(admin UI 1페이지·데모 UI 등)는 A-5에서 사용자에게 yes/no로 확인한 뒤 결정한다.

## 토큰 (Tokens)

```yaml
name: "{예: Heritage}"
description: "{예: 차분한 미니멀 다크 대시보드}"

colors:
  primary: "{예: #1A1C1E}"
  primary-hover: "{예: #2A2C2E}"
  secondary: "{예: #6C7278}"
  tertiary: "{예: #B8422E}"
  neutral: "{예: #F7F5F2}"
  surface: "{예: #141414}"
  surface-elevated: "{예: #0F0F0F}"

typography:
  h1:
    fontFamily: "{예: Inter}"
    fontSize: "{예: 48px}"
    fontWeight: "{예: 600}"
    lineHeight: "{예: 1.1}"
    letterSpacing: "{예: -0.02em}"
  body-md:
    fontFamily: "{예: Inter}"
    fontSize: "{예: 16px}"
    fontWeight: "{예: 400}"
    lineHeight: "{예: 1.6}"
  label-sm:
    fontFamily: "{예: Inter}"
    fontSize: "{예: 12px}"
    fontWeight: "{예: 500}"
    letterSpacing: "{예: 0.05em}"

rounded:
  sm: "{예: 0.25rem}"
  md: "{예: 0.5rem}"
  lg: "{예: 0.75rem}"
  full: 9999px

spacing:
  xs: "{예: 4px}"
  sm: "{예: 8px}"
  md: "{예: 16px}"
  lg: "{예: 32px}"
  xl: "{예: 64px}"

components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.neutral}"
    rounded: "{rounded.md}"
    padding: "{예: 12px}"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{예: 24px}"
  input-field:
    backgroundColor: "{colors.surface-elevated}"
    rounded: "{rounded.md}"
    padding: "{예: 12px}"
```

## Overview (Brand & Style)

- 분위기: {예: "도구처럼 보여야 한다. 마케팅 페이지가 아니라 매일 쓰는 대시보드."}
- 사용자 정서: {예: dense(밀도 높음) / professional}
- 감정 반응: {예: 차분함, 신뢰감}

## Colors

- **Primary ({예: #1A1C1E}):** {예: 헤드라인·본문에 쓰는 깊은 먹색}
- **Secondary ({예: #6C7278}):** {예: 보더·캡션·메타}
- **Tertiary ({예: #B8422E}):** {예: 주요 액션 강조 한 곳에만}
- **Neutral ({예: #F7F5F2}):** {예: 페이지 배경}
- **Surface ({예: #141414}):** {예: 카드 배경}
- **Surface-elevated ({예: #0F0F0F}):** {예: 입력 필드·코드 블록}

> 본문에 `이름 (#hex): 용도` 패턴으로 적어 AI가 이름·값·의미를 한번에 매칭한다.
> 토큰이 정답, 본문이 근거 — 충돌 시 위의 토큰 값이 이긴다.

## Typography

- 9~15개 레벨 권장. 너무 적으면 위계 부족, 너무 많으면 선택 혼란.
- 이름 관습: `headline`/`body`/`label` × `-sm/-md/-lg`
- 폰트 전략: {예: Inter 단일 — 배경이 복잡하면 폰트는 절제 / 기술+서사 분리 시 2개 병용}
- 색상·밑줄·대소문자는 여기 아닌 컴포넌트 또는 본문에서 처리.
- `lineHeight` 단위 없는 숫자 허용 — 글자 크기의 배수 의미 (권장 CSS 방식).

## Layout

- 전체 너비: {예: max-w-5xl}
- 정렬: {예: 좌측 정렬 기본. 중앙 정렬 금지}
- 간격: 8px 기준 스케일 — 4 · 8 · 16 · 24 · 32 · 64px
- 그리드: {예: 12컬럼 고정 / 유동형 margins + safe areas}

## Elevation & Depth

전략 택1: {drop-shadow / tonal-layers / glassmorphism}

- **drop-shadow**: blur {예: 20–40px}, 투명도 {예: 4–8%}. 순수 회색 그림자 금지 — 주조색을 1–2% 섞어 톤 통일.
- **tonal-layers**: 카드 배경을 페이지보다 한 단계 밝게. `surface` 토큰으로 층 표현.
- **glassmorphism**: `backdrop-filter: blur()` 사용. 색 토큰은 hex 유지, 반투명은 컴포넌트에서 `rgba()` 처리.

## Shapes

- 곡률 톤: sm(0.25rem) 기술적·단정 / md(0.5rem) 표준 / lg(0.75rem) 친근 / full(9999px) 알약
- 기본 적용 레벨: {예: rounded.md}
- 한 화면에 둥근 모서리와 각진 모서리 혼용 금지.

## Components

- 변형은 평면 키로: `button-primary` / `button-primary-hover` / `button-primary-disabled`
- 하위 속성 뼈대 8개: `backgroundColor` / `textColor` / `typography` / `rounded` / `padding` / `size` / `height` / `width`
- hover 등 변형은 **바뀌는 속성만** 기록 — 나머지는 원본에서 상속.
- 모든 색상·간격·모서리는 토큰 참조 `"{colors.*}"` / `"{spacing.*}"` / `"{rounded.*}"` 사용. hex 직박 금지.

## Do's and Don'ts

| 금지 사항 | 이유 |
|-----------|------|
| backdrop-filter: blur() (의도된 글래스 제외) | glass morphism은 AI 템플릿의 가장 흔한 징후 |
| gradient-text (배경 그라데이션 텍스트) | AI가 만든 SaaS 랜딩의 1번 특징 |
| "Powered by AI" 배지 | 기능이 아니라 장식. 사용자에게 가치 없음 |
| box-shadow 글로우 애니메이션 | 네온 글로우 = AI 슬롭 |
| 보라/인디고 브랜드 색상 (의도된 경우 제외) | "AI = 보라색" 클리셰 |
| 모든 카드에 동일한 rounded-2xl | 균일한 둥근 모서리는 템플릿 느낌 |
| 배경 gradient orb (blur-3xl 원형) | 모든 AI 랜딩 페이지에 있는 장식 |
| primary 색을 한 화면에 2회 이상 사용 | "가장 중요한 액션 한 곳"만 써야 강조가 산다 |
| 한 화면에 폰트 weight 2개 초과 | 위계 혼란 |
| 본문 텍스트 배경 대비 4.5:1 미만 | WCAG AA 미달 |
| 한 화면에 둥근/각진 모서리 혼용 | 톤 분열 |
| 컴포넌트에 hex 값 직박 | 토큰 참조 (`{colors.primary}`)를 써야 변경이 전파된다 |
