# AI Agent 프로젝트 가이드

## 카테고리 정의

LLM SDK를 사용해 에이전트·툴 호출·평가·체이닝·검색·메모리·세션 관리 등을 구현하는 프로젝트. 모델 응답이 산출물의 일부이며, 결정성이 낮은 흐름을 다루므로 평가 셋(evals)과 프롬프트 버저닝이 일반 코드보다 비중이 크다.

## 감지 신호

- 마니페스트
  - Python: `anthropic`·`openai`·`langchain`·`langgraph`·`llama-index`·`crewai`·`autogen`·`instructor`·`dspy`·`pydantic-ai`
  - Node: `@anthropic-ai/sdk`·`openai`·`langchain`·`@langchain/*`·`ai`(Vercel AI SDK)·`@ai-sdk/*`
- 디렉토리: `evals/`·`prompts/`·`agents/`·`tools/`·`chains/`·`graphs/`(LangGraph)·`fixtures/`
- 키워드: "에이전트"·"프롬프트"·"평가 셋"·"툴 호출"·"체이닝"·"RAG"·"검색 증강"

## 추천 스택 옵션 (B-3 질의 선택지)

- **언어**: Python / TypeScript
- **SDK**: Anthropic SDK · OpenAI SDK · LangChain · LangGraph · LlamaIndex · CrewAI · AutoGen · Instructor · DSPy · Vercel AI SDK · Pydantic AI · Claude Agent SDK
- **모델**: Claude (Opus 4.7 / Sonnet 4.6 / Haiku 4.5) · GPT-5 · Gemini · Llama · 자체 호스팅 (vLLM/Ollama)
- **평가 프레임워크**: pytest 자체 fixture · Promptfoo · Ragas (RAG) · DeepEval · Inspect · LangSmith · LiteLLM proxy + 자체 grader · LLM-as-judge
- **벡터 DB (RAG일 경우)**: pgvector · Pinecone · Weaviate · Qdrant · Chroma · LanceDB
- **메모리·세션**: 로컬 KV (Redis) · 파일 기반 · 자체 schema
- **툴 정의**: 함수 자동 스키마(Pydantic·zod) · OpenAPI · JSON Schema
- **테스트**: pytest · vitest + LLM mocking (cassette) + 평가 셋 실행
- **관측**: LangSmith · Langfuse · 자체 로깅 + token usage 집계

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "모델 호출은 dedicated client(`lib/llm/*` 또는 `clients/`)에 격리. 핸들러·툴에서 SDK 직접 호출 금지."
  - "툴(function call) 정의는 schema-first. 모델 응답을 파싱하기 전 schema 검증."
  - "프롬프트는 `prompts/` 디렉토리에 버전 별 파일로 보관. 코드에 인라인 prompt 잔존 금지."
- **개발 프로세스**
  - "프롬프트·툴·체인을 바꾸면 반드시 `evals/`에서 회귀를 돌린다. 통과 못하면 머지 금지."
  - "평가 셋은 입력·기대·grader를 함께 저장. 단순 'output 길이'만 보는 평가 금지."
  - "token usage·latency는 모든 호출에서 기록. 비용 회귀 추적."
- **금지 사항**
  - "API 키는 환경변수만. 평가 fixture·로그·git 어디에도 금지."
  - "사용자 입력을 prompt에 그대로 합치기 전 sanitize. prompt injection 방어 — 시스템 명령 우회 패턴 차단."
  - "툴 결과를 검증 없이 다음 호출 prompt에 넣지 마라 — 악성 응답으로 prompt injection 가능."
  - "비결정 모드에서 testing 시 `temperature=0` + seed 고정 또는 cassette 사용."

## step.md AC 권장 커맨드

```bash
# Python
ruff check . && mypy . && pytest -q
pytest evals/ -q                          # 평가 셋 회귀
python -m evals.run --suite=core          # 통합 평가
# 선택: token 비용 회귀 (자체 스크립트)
python -m scripts.eval_budget --max-tokens 50000

# TypeScript
npm run lint && npm run typecheck && npm test
npm run eval                              # 평가 셋 (Promptfoo 등)
```

## 산출물 디렉토리 권장

- `prompts/` — 시스템 프롬프트·few-shot 버전별 (`v1.md`, `v2.md`)
- `agents/` 또는 `chains/` — 에이전트·체이닝 정의
- `tools/` — 함수 호출용 툴 정의 + schema
- `evals/` — 입력·기대·grader (`evals.json` + `assertions`)
- `evals/cassettes/` — 결정적 재생용 모델 응답 기록
- `lib/llm/` 또는 `clients/` — SDK wrapper, 재시도·rate limit·token usage 측정
- `fixtures/` — 평가용 입력 데이터셋
- `tests/` — 단위·통합

## DESIGN.md 활성화

**no** — 데모 UI(예: Streamlit·Gradio·Chainlit)를 함께 만드는 경계 사례만 사용자에게 yes/no 확인. 활성 시 톤앤매너 5종 적용.

## E 게이트 추가 확인

- 평가 셋 실행 비용 추정 — "이번 변경으로 evals/가 N회·약 $X 소비 예상" 한 줄 표시
- 모델 버전 변경이 step에 포함되면 "비용·지연·품질 회귀" 비교 항목 안내
- prompt 변경 step이라면 "회귀 평가 셋 통과 여부"가 AC에 들어있는지 확인
- API 키·시크릿 로테이션이 필요한 변경이면 사전 안내

## 카테고리 특화 보안·운영 체크리스트

- **API 키 관리**: 환경변수 · vault · 정기 로테이션 정책
- **Prompt injection 방어**:
  - 사용자 입력은 별도 섹션으로 분리(예: `<user>` 태그)
  - 시스템 명령 패턴 차단 ("ignore previous instructions" 등)
  - 툴 결과 sanitize
- **PII 처리**: 입력·로그에서 PII 마스킹, 모델 응답에 PII 노출 방지
- **Rate limit / 백오프**: SDK 단에서 재시도·지수 백오프 적용
- **Token budget**: 호출별 max_tokens 설정 + 누적 사용량 모니터링
- **재현성**: temperature·seed·system prompt 고정 → cassette 기반 테스트
- **모델 deprecation 추적**: 모델 ID 하드코딩 금지. ADR로 모델 선택 근거 기록
- **데이터 거버넌스**: 학습 데이터·평가 셋 라이선스·출처 명시
