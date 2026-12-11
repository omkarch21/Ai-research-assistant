import asyncio
import time
from pathlib import Path
import httpx
import pytest

from app.services.benchmarking.benchmark_resume_manager import BenchmarkResumeManager
from app.services.benchmarking.gemini_quota_manager import DailyQuotaExhaustedError, GeminiQuotaManager
from app.services.benchmarking.gemini_request_logger import GeminiRequestLogger


def _ok_payload(text: str = "ok") -> dict:
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def test_throttling_enforces_min_interval(tmp_path: Path):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(time.monotonic())
        return httpx.Response(200, json=_ok_payload("hello"))

    mgr = GeminiQuotaManager(
        model="gemini-3.5-flash-lite",
        rpm_limit=120,  # 0.5s min interval
        cache_path=tmp_path / "cache.json",
        logger=GeminiRequestLogger(tmp_path / "req.jsonl"),
        api_key="test-key-not-logged",
        transport=httpx.MockTransport(handler),
    )

    async def _run():
        await mgr.generate(user_prompt="q1")
        await mgr.generate(user_prompt="q2")

    asyncio.run(_run())
    assert len(calls) == 2
    assert (calls[1] - calls[0]) >= 0.45


def test_retries_and_retry_after_on_transient_429(tmp_path: Path):
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] < 3:
            return httpx.Response(
                429,
                headers={"Retry-After": "0.1"},
                json={"error": {"code": 429, "message": "Rate limit per minute exceeded"}},
            )
        return httpx.Response(200, json=_ok_payload("recovered"))

    logger = GeminiRequestLogger(tmp_path / "req.jsonl")
    mgr = GeminiQuotaManager(
        model="gemini-3.5-flash-lite",
        rpm_limit=600,
        max_retries=3,
        base_backoff_sec=0.1,
        cache_path=tmp_path / "cache.json",
        logger=logger,
        api_key="test-key-not-logged",
        transport=httpx.MockTransport(handler),
    )

    res = asyncio.run(mgr.generate(user_prompt="retry-me"))
    assert res == "recovered"
    assert attempts["n"] == 3
    assert logger.retries >= 2
    assert logger.successful_requests == 1


def test_daily_quota_exhaustion_pauses_cleanly(tmp_path: Path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"error": {"code": 429, "message": "You exceeded your current quota, please check your plan and billing details."}},
        )

    logger = GeminiRequestLogger(tmp_path / "req.jsonl")
    mgr = GeminiQuotaManager(
        model="gemini-3.5-flash-lite",
        rpm_limit=600,
        max_retries=3,
        cache_path=tmp_path / "cache.json",
        logger=logger,
        api_key="secret-key-xyz",
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(DailyQuotaExhaustedError):
        asyncio.run(mgr.generate(user_prompt="quota-hit"))

    assert logger.daily_quota_pauses == 1
    log_text = (tmp_path / "req.jsonl").read_text(encoding="utf-8")
    assert "secret-key-xyz" not in log_text


def test_cache_hits_only_on_identical_config(tmp_path: Path):
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, json=_ok_payload(f"resp-{calls['n']}"))

    logger = GeminiRequestLogger(tmp_path / "req.jsonl")
    mgr = GeminiQuotaManager(
        model="gemini-3.5-flash-lite",
        rpm_limit=600,
        cache_path=tmp_path / "cache.json",
        logger=logger,
        api_key="test-key",
        transport=httpx.MockTransport(handler),
    )

    r1 = asyncio.run(mgr.generate(user_prompt="same", temperature=0.2))
    r2 = asyncio.run(mgr.generate(user_prompt="same", temperature=0.2))
    r3 = asyncio.run(mgr.generate(user_prompt="same", temperature=0.5))

    assert r1 == r2 == "resp-1"
    assert r3 == "resp-2"
    assert calls["n"] == 2
    assert logger.cache_hits == 1


def test_resume_manager_tracks_batches_and_pause(tmp_path: Path):
    rm = BenchmarkResumeManager(tmp_path, [10, 20, 30], model="gemini-3.5-flash-lite")
    assert rm.remaining_paper_ids() == [10, 20, 30]

    fake_5_strats = [{"paper_id": 10, "strategy": s} for s in ("A", "B", "C", "D", "E")]
    rm.record_paper_results(10, fake_5_strats)
    rm.mark_paused("Daily quota exhausted")

    rm2 = BenchmarkResumeManager(tmp_path, [10, 20, 30], model="gemini-3.5-flash-lite")
    assert rm2.is_completed(10) is True
    assert rm2.remaining_paper_ids() == [20, 30]
    assert rm2.paused_due_to_quota is True
    assert rm2.status_summary()["completed_papers"] == 1
