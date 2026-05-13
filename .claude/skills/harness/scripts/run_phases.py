#!/usr/bin/env python3
"""
Harness Phase Runner — phase 내 step을 순차 실행하고 자가 교정한다.

Usage:
    python3 scripts/run_phases.py <phase-dir> [--push]

Execution Flow (Markdown-style flowchart):

main()
├-> Parse command-line args (phase_dir, --push)
├-> Create PhaseRunner instance
└-> Call PhaseRunner.run()
    ├-> print_header()
    ├-> check_blockers()
    │   └-> Blocker found?
    │       - Yes: Exit
    │       - No: Continue
    │
    ├-> check_required_docs()
    │   └-> 필수 문서 누락/미작성?
    │       - Yes: Exit (code 3)
    │       - No: Continue
    │
    ├-> checkout_branch()
    ├-> load_context_docs()
    ├-> run_pending_steps() (Loop)
    │   └-> Any pending steps?
    │       │
    │       - Yes: run_step() (Retry Loop)
    │       │   ├-> build_preamble()
    │       │   ├-> invoke_claude()
    │       │   └-> Check step status
    │       │       ├-> completed?
    │       │       |   - Yes: commit_step() -> Continue `run_pending_steps` loop
    │       │       |
    │       │       ├-> blocked?
    │       │       |   - Yes: Exit
    │       │       |
    │       │       └-> error?
    │       │           └-> Retries left?
    │       │               - Yes: Retry `run_step`
    │       │               - No: Exit
    │       │
    │       - No: All steps done. Break loop.
    │
    └-> finalize()
        ├-> Mark phase as complete
        ├-> Final commit
        ├-> auto_push enabled?
        |   - Yes: git push
        |
        ├-> Print completion message
        └-> End
"""

import argparse
import contextlib
import json
import re
import shutil
import subprocess
import sys
import threading
import time
import types
from datetime import datetime
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent


@contextlib.contextmanager
def progress_indicator(label: str):
    """터미널에 진행 상태를 표시하는 컨텍스트 관리자. with 문으로 사용하며 .elapsed 로 경과 시간을 읽는다."""
    frames = "◐◓◑◒"
    stop = threading.Event()
    t0 = time.monotonic()

    def _animate():
        idx = 0
        while not stop.wait(0.12):
            sec = int(time.monotonic() - t0)
            sys.stderr.write(f"\r{frames[idx % len(frames)]} {label} [{sec}s]")
            sys.stderr.flush()
            idx += 1
        sys.stderr.write("\r" + " " * (len(label) + 20) + "\r")
        sys.stderr.flush()

    th = threading.Thread(target=_animate, daemon=True)
    th.start()
    info = types.SimpleNamespace(elapsed=0.0)
    try:
        yield info
    finally:
        stop.set()
        th.join()
        info.elapsed = time.monotonic() - t0


class PhaseRunner:
    """Phase 디렉토리 안의 step들을 순차 실행하는 하네스."""

    MAX_RETRIES = 3
    STEP_TIMEOUT_SEC = 1800
    FEAT_MSG = "feat({phase}): step {num} — {name}"
    CHORE_MSG = "chore({phase}): step {num} output"
    REQUIRED_DOCS = ["CLAUDE.md", "docs/PRD.md", "docs/ARCHITECTURE.md", "docs/ADR.md"]

    def __init__(self, phase_dir_name: str, *, auto_push: bool = False):
        """
        PhaseRunner를 초기화하고, phase 설정 파일을 읽어들인다.
        - phase 디렉토리 존재 여부와 index.json 파일 유효성을 검사한다.
        """
        self._root = str(ROOT)
        self._phases_dir = ROOT / "phases"
        self._phase_dir = self._phases_dir / phase_dir_name
        self._phase_dir_name = phase_dir_name
        self._top_index_file = self._phases_dir / "index.json"
        self._auto_push = auto_push

        if not self._phase_dir.is_dir():
            print(f"ERROR: {self._phase_dir} not found")
            sys.exit(1)

        self._index_file = self._phase_dir / "index.json"
        if not self._index_file.exists():
            print(f"ERROR: {self._index_file} not found")
            sys.exit(1)

        idx = self._read_index_safe()
        self._project = idx.get("project", "project")
        self._phase_name = idx.get("phase", phase_dir_name)
        self._total = len(idx["steps"])

    def run(self):
        """전체 step 실행 프로세스를 조율하는 메인 메소드."""
        self._print_header()
        self._check_claude_cli()
        self._check_blockers()
        self._check_required_docs()
        self._checkout_branch()
        context_docs = self._load_context_docs()
        self._ensure_created_at()
        self._run_pending_steps(context_docs)
        self._finalize()

    # --- claude CLI 사전 체크 ---

    @staticmethod
    def _check_claude_cli():
        """`claude` CLI가 PATH에 있는지 사전 검증. 없으면 안내 후 종료한다."""
        if shutil.which("claude") is None:
            print("\n  ✗ `claude` CLI를 찾을 수 없습니다. PATH에 설치되어 있어야 phase를 실행할 수 있습니다.")
            print("  설치 안내: https://docs.anthropic.com/claude/docs/claude-code")
            sys.exit(4)

    # --- timestamps ---

    def _stamp(self) -> str:
        """현재 시간을 타임스탬프 문자열(ISO 8601 형식, 로컬 타임존)로 반환한다."""
        return datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")

    # --- JSON I/O ---

    @staticmethod
    def _read_json(p: Path) -> dict:
        """JSON 파일을 읽어 dict로 반환한다."""
        return json.loads(p.read_text(encoding="utf-8"))

    @staticmethod
    def _write_json(p: Path, data: dict):
        """dict 데이터를 JSON 파일로 저장한다."""
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def _read_index_safe(self) -> dict:
        """phases/<phase>/index.json을 읽되 JSONDecodeError 시 last-known-good으로 자가 복구.

        F13 fix: 자식 Claude 세션이 index.json 텍스트 편집 시 마지막 객체의 닫는
        `}`/`,`를 빠뜨려 JSONDecodeError로 즉사하던 결함을 방어한다.
        손상이 감지되면 git HEAD 본문(직전 chore commit 시점)으로 파일을 복원하고
        그 데이터를 반환한다. 그러면 _run_pending_steps가 직전 step status에서
        재시작해 retry 로직이 자동으로 작동한다.
        """
        try:
            return self._read_json(self._index_file)
        except json.JSONDecodeError as exc:
            rel = self._index_file.relative_to(ROOT).as_posix()
            head = self._run_git("show", f"HEAD:{rel}")
            if head.returncode == 0:
                try:
                    data = json.loads(head.stdout)
                except json.JSONDecodeError:
                    raise exc
                self._write_json(self._index_file, data)
                print(f"  ⚠ {rel} JSON 손상 감지 — HEAD 본문으로 복구함 ({exc.msg})")
                return data
            raise

    # --- git ---

    def _run_git(self, *args) -> subprocess.CompletedProcess:
        """git 명령어를 실행하고 결과를 담은 CompletedProcess 객체를 반환한다."""
        cmd = ["git"] + list(args)
        return subprocess.run(cmd, cwd=self._root, capture_output=True, text=True)

    def _checkout_branch(self):
        """
        작업할 git 브랜치(feat-PHASE_NAME)를 확인하고,
        없으면 생성하여 checkout한다.
        """
        branch = f"feat-{self._phase_name}"

        r = self._run_git("rev-parse", "--abbrev-ref", "HEAD")
        if r.returncode != 0:
            print(f"  ERROR: git을 사용할 수 없거나 git repo가 아닙니다.")
            print(f"  {r.stderr.strip()}")
            sys.exit(1)

        if r.stdout.strip() == branch:
            return

        r = self._run_git("rev-parse", "--verify", branch)
        r = self._run_git("checkout", branch) if r.returncode == 0 else self._run_git("checkout", "-b", branch)

        if r.returncode != 0:
            print(f"  ERROR: 브랜치 '{branch}' checkout 실패.")
            print(f"  {r.stderr.strip()}")
            print(f"  Hint: 변경사항을 stash하거나 commit한 후 다시 시도하세요.")
            sys.exit(1)

        print(f"  Branch: {branch}")

    def _commit_step(self, step_num: int, step_name: str):
        """
        step 실행으로 변경된 코드와 산출물 로그를 별도의 커밋으로 생성한다.
        - 코드는 feat 커밋, 산출물/로그는 chore 커밋으로 분리한다.
        """
        output_rel = f"phases/{self._phase_dir_name}/step{step_num}-output.json"
        index_rel = f"phases/{self._phase_dir_name}/index.json"

        self._run_git("add", "-A")
        self._run_git("reset", "HEAD", "--", output_rel)
        self._run_git("reset", "HEAD", "--", index_rel)

        if self._run_git("diff", "--cached", "--quiet").returncode != 0:
            msg = self.FEAT_MSG.format(phase=self._phase_name, num=step_num, name=step_name)
            r = self._run_git("commit", "-m", msg)
            if r.returncode == 0:
                print(f"  Commit: {msg}")
            else:
                print(f"  WARN: 코드 커밋 실패: {r.stderr.strip()}")

        self._run_git("add", "-A")
        if self._run_git("diff", "--cached", "--quiet").returncode != 0:
            msg = self.CHORE_MSG.format(phase=self._phase_name, num=step_num)
            r = self._run_git("commit", "-m", msg)
            if r.returncode != 0:
                print(f"  WARN: housekeeping 커밋 실패: {r.stderr.strip()}")

    # --- top-level index ---

    def _update_top_index(self, status: str):
        """최상위 `phases/index.json` 파일에 현재 phase의 상태와 타임스탬프를 업데이트한다."""
        if not self._top_index_file.exists():
            return
        top = self._read_json(self._top_index_file)
        ts = self._stamp()
        for phase in top.get("phases", []):
            if phase.get("dir") == self._phase_dir_name:
                phase["status"] = status
                ts_key = {"completed": "completed_at", "error": "failed_at", "blocked": "blocked_at"}.get(status)
                if ts_key:
                    phase[ts_key] = ts
                break
        self._write_json(self._top_index_file, top)

    # --- 필수 문서 게이트 ---

    @staticmethod
    def _is_placeholder_only(path: Path) -> bool:
        """문서가 placeholder만 남은 미작성 상태인지 판정 (휴리스틱).

        references/ 템플릿이 사용하는 placeholder는 `{프로젝트명}`,
        `{이 프로젝트가 해결하려는 문제}`, `{기능 1}`처럼 중괄호 안에 한국어
        문자가 들어 있다. 한국어를 포함하지 않는 `{ code, message }` 같은 TS/
        JSON 객체 리터럴이나 `{id}` 같은 토큰은 placeholder가 아니다.
        펜스 코드 블록 안의 내용도 제거한 뒤 검사한다.
        """
        if not path.exists():
            return True
        text = path.read_text(encoding="utf-8").strip()
        if len(text) < 80:
            return True
        body = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        # 중괄호 안에 한글이 하나라도 있고 80자 이내로 닫히면 placeholder로 본다.
        brace_placeholders = len(re.findall(r"\{[^{}\n]*[가-힣][^{}\n]{0,80}?\}", body))
        return brace_placeholders >= 5

    def _check_required_docs(self):
        """필수 문서가 존재하고 채워져 있는지 확인. 미충족 시 종료한다."""
        missing, unfilled = [], []
        for rel in self.REQUIRED_DOCS:
            p = ROOT / rel
            if not p.exists():
                missing.append(rel)
            elif self._is_placeholder_only(p):
                unfilled.append(rel)
        if missing or unfilled:
            print("\n  ✗ 필수 문서 누락/미작성 — phase 실행을 차단합니다.")
            for m in missing:
                print(f"    - 없음: {m}")
            for u in unfilled:
                print(f"    - placeholder만 있음: {u}")
            print("  /harness 워크플로우의 A·B 단계에서 위 문서를 먼저 채우세요.")
            sys.exit(3)

    # --- context docs & preamble ---

    def _load_context_docs(self) -> str:
        """
        CLAUDE.md + docs/*.md 전체를 매 step 프롬프트에 자동 주입한다.
        누락 방지가 우선이므로 모든 docs를 포함한다.
        필수 문서 검증은 _check_required_docs()에서 별도로 수행한다.
        """
        sections = ["# 자동 주입 컨텍스트 (모든 step 공통)"]
        claude_md = ROOT / "CLAUDE.md"
        if claude_md.exists():
            sections.append(f"## 프로젝트 규칙 (CLAUDE.md)\n\n{claude_md.read_text(encoding='utf-8')}")
        docs_dir = ROOT / "docs"
        if docs_dir.is_dir():
            for doc in sorted(docs_dir.glob("*.md")):
                text = doc.read_text(encoding="utf-8")
                if len(text.strip()) < 40:
                    print(f"  WARN: docs/{doc.name} 가 거의 비어있음 — step에 컨텍스트가 부족할 수 있음", file=sys.stderr)
                sections.append(f"## {doc.stem}\n\n{text}")
        return "\n\n---\n\n".join(sections) if len(sections) > 1 else ""

    @staticmethod
    def _build_completed_summaries(index: dict) -> str:
        """완료된 이전 step들의 요약 정보(summary)를 컨텍스트 문자열로 구성한다."""
        lines = [
            f"- Step {s['step']} ({s['name']}): {s['summary']}"
            for s in index["steps"]
            if s["status"] == "completed" and s.get("summary")
        ]
        if not lines:
            return ""
        return "## 이전 Step 산출물\n\n" + "\n".join(lines) + "\n\n"

    def _build_preamble(self, context_docs: str, step_context: str,
                        prev_error: Optional[str] = None) -> str:
        """
        Claude에게 전달할 프롬프트의 서문(preamble)을 생성한다.
        - 컨텍스트 문서, 이전 step 요약, 작업 규칙, 재시도 시 에러 정보 등을 포함한다.
        """
        commit_example = self.FEAT_MSG.format(
            phase=self._phase_name, num="N", name="<step-name>"
        )
        retry_section = ""
        if prev_error:
            retry_section = (
                f"\n## ⚠ 이전 시도 실패 — 아래 에러를 반드시 참고하여 수정하라\n\n"
                f"{prev_error}\n\n---\n\n"
            )
        return (
            f"당신은 {self._project} 프로젝트의 개발자입니다. 아래 step을 수행하세요.\n\n"
            f"{context_docs}\n\n---\n\n"
            f"{step_context}{retry_section}"
            f"## 작업 규칙\n\n"
            f"1. 이전 step에서 작성된 코드를 확인하고 일관성을 유지하라.\n"
            f"2. 이 step에 명시된 작업만 수행하라. 추가 기능이나 파일을 만들지 마라.\n"
            f"3. 기존 테스트를 깨뜨리지 마라.\n"
            f"4. AC(Acceptance Criteria) 검증을 직접 실행하라.\n"
            f"5. /phases/{self._phase_dir_name}/index.json의 해당 step status를 업데이트하라:\n"
            f"   - AC 통과 → \"completed\" + \"summary\" 필드에 이 step의 산출물을 한 줄로 요약\n"
            f"   - {self.MAX_RETRIES}회 수정 시도 후에도 실패 → \"error\" + \"error_message\" 기록\n"
            f"   - 사용자 개입이 필요한 경우 (API 키, 인증, 수동 설정 등) → \"blocked\" + \"blocked_reason\" 기록 후 즉시 중단\n"
            f"6. 모든 변경사항을 커밋하라:\n"
            f"   {commit_example}\n"
            f"7. phases/{self._phase_dir_name}/index.json을 편집한 직후 반드시 "
            f"`python3 -c \"import json; json.load(open('phases/{self._phase_dir_name}/index.json'))\"`로 "
            f"자가 검증하라. 파싱이 실패하면 즉시 수정하라. JSON이 깨지면 다음 step 진입이 차단된다.\n\n---\n\n"
        )

    # --- Claude 호출 ---

    def _invoke_claude(self, step: dict, preamble: str) -> dict:
        """
        Claude CLI를 호출하여 현재 step을 실행하고, 그 결과를 JSON 파일로 저장한다.
        - 타임아웃은 STEP_TIMEOUT_SEC(기본 30분)로 설정되어 있다.
        """
        step_num, step_name = step["step"], step["name"]
        step_file = self._phase_dir / f"step{step_num}.md"

        if not step_file.exists():
            print(f"  ERROR: {step_file} not found")
            sys.exit(1)

        prompt = preamble + step_file.read_text(encoding="utf-8")
        timed_out = False
        try:
            result = subprocess.run(
                ["claude", "-p", "--dangerously-skip-permissions", "--output-format", "json", prompt],
                cwd=self._root, capture_output=True, text=True, timeout=self.STEP_TIMEOUT_SEC,
            )
            returncode = result.returncode
            stdout = result.stdout
            stderr = result.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            returncode = -1
            stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            print(f"\n  ✗ Claude 호출이 {self.STEP_TIMEOUT_SEC}s 타임아웃을 초과했습니다.")

        if returncode != 0 and not timed_out:
            print(f"\n  WARN: Claude가 비정상 종료됨 (code {returncode})")
            if stderr:
                print(f"  stderr: {stderr[:500]}")

        output = {
            "step": step_num, "name": step_name,
            "exitCode": returncode,
            "timeout": timed_out,
            "stdout": stdout, "stderr": stderr,
        }
        out_path = self._phase_dir / f"step{step_num}-output.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        return output

    # --- 헤더 & 검증 ---

    def _print_header(self):
        """스크립트 실행 시 터미널에 Phase 정보 헤더를 출력한다."""
        print(f"\n{'='*60}")
        print(f"  Harness Phase Runner")
        print(f"  Phase: {self._phase_name} | Steps: {self._total}")
        if self._auto_push:
            print(f"  Auto-push: enabled")
        print(f"{'='*60}")

    def _check_blockers(self):
        """
        실행 전, 이전 기록을 확인하여 'error'나 'blocked' 상태의 step이 있으면
        실행을 중단하고 사용자에게 조치를 안내한다.
        """
        index = self._read_index_safe()
        for s in reversed(index["steps"]):
            if s["status"] == "error":
                print(f"\n  ✗ Step {s['step']} ({s['name']}) failed.")
                print(f"  Error: {s.get('error_message', 'unknown')}")
                print(f"  Fix and reset status to 'pending' to retry.")
                sys.exit(1)
            if s["status"] == "blocked":
                print(f"\n  ⏸ Step {s['step']} ({s['name']}) blocked.")
                print(f"  Reason: {s.get('blocked_reason', 'unknown')}")
                print(f"  Resolve and reset status to 'pending' to retry.")
                sys.exit(2)
            if s["status"] != "pending":
                break

    def _ensure_created_at(self):
        """phase `index.json`에 `created_at` 타임스탬프가 없으면 새로 추가한다."""
        index = self._read_index_safe()
        if "created_at" not in index:
            index["created_at"] = self._stamp()
            self._write_json(self._index_file, index)

    # --- 실행 루프 ---

    def _run_step(self, step: dict, context_docs: str) -> bool:
        """
        단일 step을 실행하고, 결과에 따라 상태를 처리한다.
        - 성공 시: 'completed'로 변경하고 True 반환.
        - 실패 시: 최대 MAX_RETRIES 만큼 재시도. 모두 실패하면 'error'로 변경하고 실행 중단.
        - 중단 필요 시: 'blocked'로 변경하고 실행 중단.
        """
        step_num, step_name = step["step"], step["name"]
        done = sum(1 for s in self._read_index_safe()["steps"] if s["status"] == "completed")
        prev_error = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            index = self._read_index_safe()
            step_context = self._build_completed_summaries(index)
            preamble = self._build_preamble(context_docs, step_context, prev_error)

            tag = f"Step {step_num}/{self._total - 1} ({done} done): {step_name}"
            if attempt > 1:
                tag += f" [retry {attempt}/{self.MAX_RETRIES}]"

            with progress_indicator(tag) as pi:
                invocation = self._invoke_claude(step, preamble)
                elapsed = int(pi.elapsed)

            index = self._read_index_safe()
            status = next((s.get("status", "pending") for s in index["steps"] if s["step"] == step_num), "pending")
            ts = self._stamp()

            invocation_timed_out = bool(invocation.get("timeout"))

            if status == "completed":
                for s in index["steps"]:
                    if s["step"] == step_num:
                        s["completed_at"] = ts
                self._write_json(self._index_file, index)
                self._commit_step(step_num, step_name)
                print(f"  ✓ Step {step_num}: {step_name} [{elapsed}s]")
                return True

            if status == "blocked":
                for s in index["steps"]:
                    if s["step"] == step_num:
                        s["blocked_at"] = ts
                self._write_json(self._index_file, index)
                reason = next((s.get("blocked_reason", "") for s in index["steps"] if s["step"] == step_num), "")
                print(f"  ⏸ Step {step_num}: {step_name} blocked [{elapsed}s]")
                print(f"    Reason: {reason}")
                self._update_top_index("blocked")
                sys.exit(2)

            err_msg = next(
                (s.get("error_message", "Step did not update status") for s in index["steps"] if s["step"] == step_num),
                "Step did not update status",
            )
            if invocation_timed_out:
                err_msg = f"Step exceeded {self.STEP_TIMEOUT_SEC}s timeout — Claude 호출이 자동 종료됨"

            if attempt < self.MAX_RETRIES:
                for s in index["steps"]:
                    if s["step"] == step_num:
                        s["status"] = "pending"
                        s.pop("error_message", None)
                self._write_json(self._index_file, index)
                prev_error = err_msg
                print(f"  ↻ Step {step_num}: retry {attempt}/{self.MAX_RETRIES} — {err_msg}")
            else:
                for s in index["steps"]:
                    if s["step"] == step_num:
                        s["status"] = "error"
                        s["error_message"] = f"[{self.MAX_RETRIES}회 시도 후 실패] {err_msg}"
                        s["failed_at"] = ts
                self._write_json(self._index_file, index)
                self._commit_step(step_num, step_name)
                print(f"  ✗ Step {step_num}: {step_name} failed after {self.MAX_RETRIES} attempts [{elapsed}s]")
                print(f"    Error: {err_msg}")
                self._update_top_index("error")
                sys.exit(1)

    def _run_pending_steps(self, context_docs: str):
        """'pending' 상태인 모든 step을 찾아 순차적으로 실행한다."""
        while True:
            index = self._read_index_safe()
            pending = next((s for s in index["steps"] if s["status"] == "pending"), None)
            if pending is None:
                print("\n  All steps completed!")
                return

            step_num = pending["step"]
            for s in index["steps"]:
                if s["step"] == step_num and "started_at" not in s:
                    s["started_at"] = self._stamp()
                    self._write_json(self._index_file, index)
                    break

            self._run_step(pending, context_docs)

    def _finalize(self):
        """
        모든 step이 완료된 후, phase를 완료 처리하고 최종 커밋을 생성한다.
        --push 옵션이 있으면 원격 저장소로 push한다.
        """
        index = self._read_index_safe()
        index["completed_at"] = self._stamp()
        self._write_json(self._index_file, index)
        self._update_top_index("completed")

        self._run_git("add", "-A")
        if self._run_git("diff", "--cached", "--quiet").returncode != 0:
            msg = f"chore({self._phase_name}): mark phase completed"
            r = self._run_git("commit", "-m", msg)
            if r.returncode == 0:
                print(f"  ✓ {msg}")

        if self._auto_push:
            branch = f"feat-{self._phase_name}"
            r = self._run_git("push", "-u", "origin", branch)
            if r.returncode != 0:
                print(f"\n  ERROR: git push 실패: {r.stderr.strip()}")
                sys.exit(1)
            print(f"  ✓ Pushed to origin/{branch}")

        print(f"\n{'='*60}")
        print(f"  Phase '{self._phase_name}' completed!")
        print(f"{'='*60}")


def main():
    """스크립트의 메인 실행 함수. 커맨드라인 인자를 파싱하고 PhaseRunner를 실행한다."""
    parser = argparse.ArgumentParser(description="Harness Phase Runner")
    parser.add_argument("phase_dir", help="Phase directory name (e.g. 0-mvp)")
    parser.add_argument("--push", action="store_true", help="Push branch after completion")
    args = parser.parse_args()

    PhaseRunner(args.phase_dir, auto_push=args.push).run()


if __name__ == "__main__":
    main()
