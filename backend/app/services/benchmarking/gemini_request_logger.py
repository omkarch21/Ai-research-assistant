import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class GeminiRequestLogger:
    """
    Request-level logger for Gemini API calls.
    Never logs API keys, authorization headers, or secrets.
    """

    def __init__(self, log_path: Optional[Path] = None) -> None:
        self.log_path = log_path
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.successful_requests = 0
        self.failed_requests = 0
        self.retries = 0
        self.cache_hits = 0
        self.daily_quota_pauses = 0
        self.estimated_input_tokens = 0
        self.estimated_output_tokens = 0

    def log_event(
        self,
        *,
        model: str,
        strategy: str,
        paper_id: Optional[int],
        status_code: int,
        latency_ms: float,
        cache_hit: bool = False,
        retry_attempt: int = 0,
        input_tokens: int = 0,
        output_tokens: int = 0,
        error: str = "",
    ) -> None:
        if cache_hit:
            self.cache_hits += 1
        elif 200 <= status_code < 300:
            self.successful_requests += 1
        else:
            self.failed_requests += 1

        if retry_attempt > 0:
            self.retries += 1

        self.estimated_input_tokens += max(0, input_tokens)
        self.estimated_output_tokens += max(0, output_tokens)

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "strategy": strategy,
            "paper_id": paper_id,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 2),
            "cache_hit": cache_hit,
            "retry_attempt": retry_attempt,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "error": (error or "")[:200],
        }
        if self.log_path:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def record_quota_pause(self) -> None:
        self.daily_quota_pauses += 1

    def summary(self) -> Dict[str, Any]:
        return {
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "retries": self.retries,
            "cache_hits": self.cache_hits,
            "daily_quota_pauses": self.daily_quota_pauses,
            "estimated_input_tokens": self.estimated_input_tokens,
            "estimated_output_tokens": self.estimated_output_tokens,
            "estimated_total_tokens": self.estimated_input_tokens + self.estimated_output_tokens,
        }
