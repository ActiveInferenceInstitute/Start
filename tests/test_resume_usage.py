"""Budget and usage accounting across checkpoint restores and retries."""

from __future__ import annotations

import json
from pathlib import Path

from src.pipeline import PipelineRunner, StageItemResult, StageResult, StageSpec


def _runner(root: Path, limit: float = 0.75) -> PipelineRunner:
    return PipelineRunner(
        [StageSpec("a"), StageSpec("b", depends_on=("a",))],
        work_root=root,
        run_id="usage",
        budget_limit_usd=limit,
        offline=True,
    )


def _first(_context) -> StageResult:
    return StageResult(
        "a",
        items={
            "lesson": StageItemResult(
                "lesson",
                usage={
                    "prompt_tokens": 10,
                    "completion_tokens": 2,
                    "estimated_cost_usd": 0.5,
                    "actual_cost_usd": 0.5,
                },
            )
        },
    )


def _second(_context) -> StageResult:
    return StageResult(
        "b",
        usage={
            "prompt_tokens": 7,
            "completion_tokens": 1,
            "estimated_cost_usd": 0.25,
            "actual_cost_usd": 0.25,
        },
    )


def test_resume_counts_restored_receipts_once_and_preserves_estimate(tmp_path: Path) -> None:
    runner = _runner(tmp_path)
    runner.manifest.usage = {"estimated_cost_usd": 0.125, "requests": 0}
    failed = runner.run({"a": _first, "b": lambda _: StageResult("b", errors=["retry"])})
    assert not failed.ok
    assert failed.usage["requests"] == 1

    resumed = _runner(tmp_path)
    result = resumed.run({"b": _second})
    assert result.ok and not resumed.cancellation_event.is_set()
    expected = {
        "prompt_tokens": 17,
        "completion_tokens": 3,
        "total_tokens": 20,
        "requests": 2,
        "estimated_cost_usd": 0.875,
        "actual_cost_usd": 0.75,
    }
    assert result.usage == expected
    assert json.loads(resumed.manifest_path.read_text())["usage"] == expected
    assert _runner(tmp_path).run({}).usage == expected


def test_resume_keeps_billed_failures_and_new_attempts(tmp_path: Path) -> None:
    runner = _runner(tmp_path, 1.0)

    def billed_failure(_context) -> StageResult:
        return StageResult("b", errors=["retry"], usage={"actual_cost_usd": 0.125})

    assert not runner.run({"a": _first, "b": billed_failure}).ok
    failed = runner.run({"b": billed_failure})
    assert not failed.ok
    assert failed.usage["actual_cost_usd"] == 0.75
    result = _runner(tmp_path, 1.0).run({"b": _second})
    assert result.ok
    assert result.usage["requests"] == 4
    assert result.usage["actual_cost_usd"] == 1.0


def test_over_budget_resume_does_not_execute_blocked_stage(tmp_path: Path) -> None:
    assert not _runner(tmp_path, 0.25).run({"a": _first, "b": _second}).ok
    resumed = _runner(tmp_path, 0.25)
    result = resumed.run({"b": _second})
    assert not result.ok
    assert resumed.cancellation_event.is_set()
    assert any("exceeds budget" in error for error in result.errors)
    assert result.usage["requests"] == 1
    assert result.usage["actual_cost_usd"] == 0.5


def test_resume_reconstructs_missing_aggregate_from_stage_receipts(tmp_path: Path) -> None:
    runner = _runner(tmp_path)
    assert not runner.run({"a": _first}).ok
    saved = json.loads(runner.manifest_path.read_text())
    del saved["usage"]
    runner.manifest_path.write_text(json.dumps(saved))

    result = _runner(tmp_path).run({"b": _second})
    assert result.ok
    assert result.usage["actual_cost_usd"] == 0.75
    assert result.usage["requests"] == 2
    assert result.usage["total_tokens"] == 20
