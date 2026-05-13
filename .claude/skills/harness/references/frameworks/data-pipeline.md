# Data Pipeline 프로젝트 가이드

## 카테고리 정의

배치·스트리밍 데이터 처리, 워크플로우 오케스트레이션, 데이터 모델링·변환·적재(ELT/ETL) 프로젝트. 산출물은 코드(파이프라인 DAG·SQL 모델·테스트)와 함께 데이터(테이블·뷰·feature store)이며 스케줄과 SLA가 핵심이다.

## 감지 신호

- 마니페스트
  - `airflow/`·`dags/`·`requirements-airflow.txt` → **Airflow**
  - `dagster.yaml`·`asset.py`·`Definitions(...)` → **Dagster**
  - `prefect.yaml`·`@flow`·`@task` → **Prefect**
  - `dbt_project.yml` + `models/`·`tests/` → **dbt** (Core / Cloud)
  - `Mage.yaml` + `data_loaders/`·`transformers/` → **Mage**
  - `kedro_pipeline.yml` → **Kedro**
  - `pyproject.toml` + `pyspark`·`databricks-connect` → **Spark**
  - `apache-beam` → **Beam** (Dataflow)
  - Flink: `flink-conf.yaml` + `*.java`/`*.py` jobs
  - Kafka 컨슈머/프로듀서: `confluent-kafka`·`kafkajs`·`kafka-python`
- 디렉토리: `dags/`·`models/`·`pipelines/`·`assets/`·`schemas/`·`seeds/`·`marts/`·`staging/`
- 키워드: "ETL"·"ELT"·"DAG"·"파이프라인"·"웨어하우스"·"feature store"·"백필"

## 추천 스택 옵션 (B-3 질의 선택지)

- **오케스트레이션**: Airflow · Dagster · Prefect · Mage · Argo Workflows · Step Functions · 자체 cron
- **변환·모델링**: dbt (Core/Cloud) · SQLMesh · PySpark · Apache Beam · Polars · pandas · Snowpark · Databricks Notebook
- **스트리밍**: Apache Kafka + Flink/Spark Streaming · Pulsar · Kinesis · Pub/Sub · Materialize · RisingWave
- **스토리지**:
  - Data Warehouse: Snowflake · BigQuery · Redshift · ClickHouse · Postgres
  - Data Lake: S3 · GCS · Azure Blob + Parquet/Delta/Iceberg/Hudi
  - Feature Store: Feast · Tecton · 자체
- **카탈로그·메타데이터**: DataHub · OpenMetadata · Amundsen · Unity Catalog · Glue Data Catalog
- **품질·테스트**: dbt tests · Great Expectations · Soda · pytest · pandera (DataFrame validation)
- **CDC**: Debezium · Fivetran · Airbyte · Singer · Meltano · 자체
- **관측**: Datadog · Monte Carlo · Bigeye · OpenLineage + Marquez · 자체 audit 테이블

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "Medallion(Bronze→Silver→Gold) 또는 staging→intermediate→marts 계층 분리. 원천 raw 데이터를 직접 mart에서 참조 금지."
  - "멱등성 — 같은 입력으로 재실행해도 같은 결과. 다운스트림 안전한 백필 보장."
  - "스키마·계약 우선 — 다운스트림과 합의된 schema는 명시적 변경 절차(ADR)로만 깨뜨린다."
- **개발 프로세스**
  - "모든 모델·DAG에 데이터 품질 테스트(not null·unique·범위·참조 무결성)."
  - "테스트 데이터셋 — production sample sanitize 또는 fixture 사용. PII 마스킹."
  - "DAG/모델 변경 시 prod 적용 전 staging에서 동일 시간 범위로 검증."
- **금지 사항**
  - "raw PII를 mart 계층에 그대로 노출 금지 — 마스킹·해싱."
  - "스토리지 비용 폭증 유발 — `SELECT *`로 큰 파티션 풀스캔 금지. 파티션 키·클러스터링 키 명시."
  - "한 DAG에서 여러 책임 묶기 금지 — 분기·재시도 단위 작게."

## step.md AC 권장 커맨드

```bash
# Python 공통
ruff check . && mypy . && pytest -q

# dbt
dbt deps && dbt parse && dbt compile
dbt build --select state:modified+ --defer --state ./target-prod
dbt test

# Airflow
python -m pytest tests/dags/
airflow dags test <dag_id> <execution_date>      # 로컬 dry-run

# Dagster
dagster dev --check          # asset/sensor 정의 검증
pytest assets/

# Prefect
prefect deployment build flows/<flow>.py:<flow_fn> -n local --dry-run

# Spark
pytest spark_jobs/
spark-submit --master local jobs/<job>.py --dry-run

# Data quality
great_expectations checkpoint run <checkpoint_name>
soda scan -d <datasource> checks.yml
```

## 산출물 디렉토리 권장

- `dags/` 또는 `flows/` · `assets/` · `pipelines/`
- `models/staging/` · `models/intermediate/` · `models/marts/` (dbt)
- `seeds/` · `macros/` · `snapshots/`
- `tests/data_quality/` — Great Expectations / Soda / 자체
- `schemas/` 또는 `contracts/` — Avro · Protobuf · JSON Schema
- `docs/lineage/` — DAG·lineage 다이어그램
- `notebooks/` — 탐색 (검토용, 운영 코드는 아니어야 함)

## DESIGN.md 활성화

**no** — 별도 분석 대시보드 UI를 본격 구축하는 경계 사례만 사용자에게 yes/no.

## E 게이트 추가 확인

- **백필 / 재처리** 여부 — 과거 N일/월 데이터 재계산이 필요한 변경인지
- **다운스트림 영향** — 어떤 mart/대시보드가 영향을 받는지 lineage 확인
- **스키마 변경** — breaking인지 backward-compatible인지
- **스케줄·SLA** — 새 DAG의 cron·alert 정책 정의 여부
- **비용 추정** — 큰 백필이면 웨어하우스 credit·스토리지 비용 예상
- **PII 정책** 변경 여부

## 카테고리 특화 보안·운영 체크리스트

- **PII 처리**:
  - 마스킹·해싱 정책 — 사용자 ID·이메일·전화번호
  - 컴플라이언스 — GDPR/CCPA/개인정보보호법 보존·삭제 권리
  - 행 단위 액세스 제어 (BigQuery row-level security 등)
- **권한·접근**: 데이터 카탈로그 기반 RBAC, 서비스 어카운트 최소 권한
- **시크릿**: warehouse 비밀번호·API 키는 시크릿 매니저
- **품질 게이트**: 다운스트림 적재 전 row count·null 비율·중복·범위 검증
- **재현성**: 같은 입력·같은 코드는 같은 출력. 외부 의존성 시간 고정.
- **재시도·idempotency**: 부분 실패 후 재실행 시 중복 적재 금지 (upsert 키 명시)
- **알림·SLA**: DAG 지연·실패 시 슬랙/PagerDuty
- **데이터 보존 정책**: 파티션·테이블 TTL 명시
- **테스트 데이터**: prod sample → sanitize → fixture. raw prod 직접 사용 금지.
- **lineage·observability**: OpenLineage 등으로 상류·하류 자동 추적
