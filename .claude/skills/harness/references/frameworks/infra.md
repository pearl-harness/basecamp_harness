# Infra / DevOps 프로젝트 가이드

## 카테고리 정의

인프라스트럭처를 코드(IaC)로 관리하고 배포·운영 자동화를 제공하는 프로젝트. 클라우드 리소스 정의, 컨테이너 오케스트레이션 매니페스트, CI/CD 파이프라인, 시크릿·정책·관측 설정이 주된 산출물이다. 적용 시 환경(dev/stage/prod)에 실제 변경을 일으키므로 가장 큰 blast radius를 가진다.

## 감지 신호

- 마니페스트
  - `*.tf`·`*.tfvars` + `terraform/`·`modules/` → **Terraform**
  - `Pulumi.yaml`·`__main__.py`/`index.ts` → **Pulumi**
  - `cdk.json`·`bin/`·`lib/<Stack>.ts` → **AWS CDK**
  - `Chart.yaml`·`values.yaml`·`templates/` → **Helm**
  - `kustomization.yaml`·`k8s/*.yaml` → **kubectl / Kustomize**
  - `Dockerfile` 단독 + 다중 매니페스트 부재면 인프라 비중 약 → 다른 카테고리일 수 있음
  - `.github/workflows/`·`.gitlab-ci.yml`·`Jenkinsfile`·`bitbucket-pipelines.yml`·`buildkite/` → CI/CD 중심
  - `argocd/`·`flux/` → GitOps
  - `ansible/`·`*.yml` playbook → Configuration management
- 키워드: "Terraform"·"k8s"·"클러스터"·"파이프라인"·"릴리스"·"환경 분리"

## 추천 스택 옵션 (B-3 질의 선택지)

- **IaC 도구**: Terraform · OpenTofu · Pulumi · AWS CDK · Azure Bicep · Google Cloud Config Connector · Ansible (provisioning)
- **클라우드**: AWS · GCP · Azure · Cloudflare · DigitalOcean · Fly.io · Vercel · Railway · 자체 데이터센터
- **컨테이너 오케스트레이션**: Kubernetes (EKS/GKE/AKS) · Nomad · ECS · Fly Machines · Cloud Run · App Runner
- **패키징·배포**: Helm · Kustomize · Argo CD · Flux · Spinnaker
- **CI/CD**: GitHub Actions · GitLab CI · CircleCI · Buildkite · Jenkins · Drone · Tekton
- **시크릿 관리**: AWS Secrets Manager · GCP Secret Manager · HashiCorp Vault · SOPS · sealed-secrets · external-secrets-operator
- **정책**: OPA / Gatekeeper · Kyverno · Checkov · tfsec · trivy
- **관측**: Prometheus + Grafana · Datadog · New Relic · CloudWatch · OpenTelemetry Collector · Loki · Tempo
- **레지스트리**: ECR · GCR/Artifact Registry · GHCR · Docker Hub · Harbor

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "환경 분리 — dev/stage/prod 별 state·variable 분리. 한 코드로 prod에 우발 적용 금지."
  - "모듈화 — 재사용 가능한 단위로 모듈 분리. root 모듈은 호출만."
  - "GitOps — 모든 변경은 PR을 통해서. 콘솔에서 직접 변경 금지."
- **개발 프로세스**
  - "변경 전 `plan`/dry-run 첨부. PR 본문에 plan diff 포함."
  - "State 파일은 remote backend(S3+DynamoDB lock 등) 사용. local state 금지."
  - "정책 게이트 — Checkov/tfsec/Kyverno 통과해야 머지."
- **금지 사항**
  - "시크릿을 평문 변수·tfvars에 저장 금지. 시크릿 매니저 또는 SOPS 암호화 후 커밋."
  - "수동 `apply --auto-approve` 금지. 사람 승인 게이트 거친다."
  - "리소스 import 없이 기존 리소스를 새로 만드는 변경 금지 — drift 유발."

## step.md AC 권장 커맨드

```bash
# Terraform / OpenTofu
terraform fmt -recursive -check
terraform validate
terraform plan -out=tfplan
tfsec . && checkov -d .
# apply는 사람 승인 게이트 뒤에서만:
# terraform apply tfplan

# Pulumi
pulumi preview --stack=dev

# Helm
helm lint chart/ && helm template chart/ | kubectl apply --dry-run=client -f -

# kubectl/Kustomize
kubectl --context=dev apply --dry-run=server -k overlays/dev/

# CDK
cdk synth && cdk diff

# GitHub Actions
actionlint .github/workflows/*.yml
```

## 산출물 디렉토리 권장

- `infra/terraform/` 또는 `terraform/`
  - `modules/` — 재사용 모듈
  - `envs/dev`·`envs/stage`·`envs/prod` — root 모듈
- `k8s/` 또는 `manifests/`
  - `base/` + `overlays/<env>/`
- `helm/<chart>/` · `argocd/applications/`
- `.github/workflows/` — CI/CD
- `policy/` — OPA/Conftest/Kyverno
- `secrets/` — SOPS 암호화 파일 (평문 금지)
- `docs/runbooks/` — 운영 절차 (장애 대응·롤백)

## DESIGN.md 활성화

**no** — 별도 운영 대시보드 UI를 본격적으로 만드는 경계 사례만 사용자에게 yes/no.

## E 게이트 추가 확인

- **적용 환경**: dev / stage / prod 어디에 적용하는지 명시 (prod면 더 엄격 확인)
- **state lock** — remote backend의 lock 충돌 없는지
- **롤백 절차**: step.md에 롤백·이전 버전 복귀 절차가 명시되어 있는지
- **변경 영향**: 새 리소스 생성 / 기존 수정 / 삭제 — 삭제는 특히 사람 확인
- **다운타임 가능성** — DB 마이그레이션·LB 교체·네트워크 변경
- **시크릿 회전** 필요 여부
- **모니터링·알림** 사전 점검 — 변경 적용 후 즉시 감지할 알람이 있는지

## 카테고리 특화 보안·운영 체크리스트

- IAM 최소 권한 (least privilege) — 와일드카드 `*` 권한 금지
- VPC·subnet·security group — 0.0.0.0/0 개방 금지 (제외 사례는 명시)
- 암호화 — at-rest (S3 SSE·EBS·RDS) + in-transit (TLS 1.2+)
- KMS 키 회전 정책
- 컨테이너 이미지 — pin tag(SHA digest) · 취약점 스캔(trivy)
- 백업·복구 (RPO/RTO) 정의 + 정기 복구 훈련
- 멀티 AZ / 멀티 리전 — 가용성 목표(SLO)와 일치
- 비용 가드레일 — 예산 알람·태깅 강제
- 로그 보존 정책 + 감사 로그(CloudTrail 등) 별도 보관
- 변경 전후 비교 — `terraform plan` 산출물 PR 첨부
- DR(재해 복구) runbook 갱신
