import asyncio
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional
import httpx

from app.core.config import settings
from app.services.benchmarking.gemini_request_logger import GeminiRequestLogger


class DailyQuotaExhaustedError(RuntimeError):
    """Raised when Gemini HTTP 429 indicates daily/tier quota exhaustion so execution pauses safely."""


def _is_daily_quota_error(status_code: int, body_text: str) -> bool:
    if status_code != 429:
        return False
    low = (body_text or "").lower()
    return any(
        tok in low
        for tok in (
            "exceeded your current quota",
            "perday",
            "rpd",
            "daily",
            "quota exceeded",
            "generativelanguage.googleapis.com/generate_content_free_tier_requests",
        )
    )


def _parse_retry_after(headers: Any, default_delay: float) -> float:
    raw = None
    if headers is not None:
        raw = headers.get("Retry-After") or headers.get("retry-after")
    if raw is not None:
        try:
            val = float(str(raw).strip())
            if val > 0:
                return min(val, 120.0)
        except ValueError:
            pass
    return default_delay


class GeminiQuotaManager:
    """
    Quota-aware Gemini client wrapper:
    - Enforces configurable RPM throttling (no silent model switching).
    - Respects Retry-After headers and capped exponential backoff on 429/503.
    - Caches identical requests (exact model, temperature, max_tokens, mime_type, prompts).
    - Pauses cleanly via DailyQuotaExhaustedError when daily quota is exhausted.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        rpm_limit: int = 15,
        max_retries: int = 3,
        base_backoff_sec: float = 2.0,
        cache_path: Optional[Path] = None,
        logger: Optional[GeminiRequestLogger] = None,
        api_key: Optional[str] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self.model = model or settings.OPENAI_MODEL or "gemini-3.5-flash-lite"
        self.rpm_limit = max(1, rpm_limit)
        self.min_interval_sec = 60.0 / float(self.rpm_limit)
        self.max_retries = max(0, max_retries)
        self.base_backoff_sec = max(0.1, base_backoff_sec)
        self.cache_path = cache_path
        self.logger = logger or GeminiRequestLogger()
        self._api_key = api_key if api_key is not None else (settings.OPENAI_API_KEY or "")
        self._transport = transport
        self._lock = asyncio.Lock()
        self._last_request_ts = 0.0
        self._cache: Dict[str, str] = {}
        self._load_cache()

    def _load_cache(self) -> None:
        if self.cache_path and self.cache_path.exists():
            try:
                data = json.loads(self.cache_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._cache = {str(k): str(v) for k, v in data.items()}
            except Exception:
                self._cache = {}

    def _save_cache(self) -> None:
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self._cache, indent=2, ensure_ascii=False), encoding="utf-8")

    def build_cache_key(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        response_mime_type: str,
    ) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "response_mime_type": response_mime_type,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    async def _throttle(self) -> None:
        async with self._lock:
            now = time.monotonic()
            wait_sec = self.min_interval_sec - (now - self._last_request_ts)
            if wait_sec > 0:
                await asyncio.sleep(wait_sec)
            self._last_request_ts = time.monotonic()

    async def generate(
        self,
        *,
        user_prompt: str,
        system_prompt: str = "",
        temperature: float = 0.2,
        max_tokens: int = 700,
        response_mime_type: str = "text/plain",
        strategy: str = "",
        paper_id: Optional[int] = None,
    ) -> str:
        if not self._api_key:
            raise RuntimeError("Gemini API key is not configured.")

        key = self.build_cache_key(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            response_mime_type=response_mime_type,
        )
        in_toks = max(1, (len(system_prompt) + len(user_prompt)) // 4)
        if key in self._cache:
            cached = self._cache[key]
            self.logger.log_event(
                model=self.model,
                strategy=strategy,
                paper_id=paper_id,
                status_code=200,
                latency_ms=0.0,
                cache_hit=True,
                input_tokens=in_toks,
                output_tokens=max(1, len(cached) // 4),
            )
            return cached

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if response_mime_type != "text/plain":
            payload["generationConfig"]["responseMimeType"] = response_mime_type
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        headers = {"Content-Type": "application/json", "x-goog-api-key": self._api_key}
        client_kwargs: Dict[str, Any] = {"timeout": 30.0}
        if self._transport is not None:
            client_kwargs["transport"] = self._transport

        last_err = ""
        for attempt in range(self.max_retries + 1):
            await self._throttle()
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(**client_kwargs) as client:
                    resp = await client.post(url, json=payload, headers=headers)
            except Exception as exc:
                lat_ms = (time.perf_counter() - t0) * 1000.0
                last_err = str(exc)
                self.logger.log_event(
                    model=self.model,
                    strategy=strategy,
                    paper_id=paper_id,
                    status_code=0,
                    latency_ms=lat_ms,
                    retry_attempt=attempt,
                    error=last_err,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(self.base_backoff_sec * (2 ** attempt))
                    continue
                raise RuntimeError(f"Gemini request failed after {self.max_retries + 1} attempts: {last_err}") from exc

            lat_ms = (time.perf_counter() - t0) * 1000.0
            if resp.status_code == 200:
                data = resp.json()
                cands = data.get("candidates", [])
                parts = cands[0].get("content", {}).get("parts", []) if cands else []
                text = (parts[0].get("text", "") if parts else "").strip()
                out_toks = max(1, len(text) // 4)
                self._cache[key] = text
                self._save_cache()
                self.logger.log_event(
                    model=self.model,
                    strategy=strategy,
                    paper_id=paper_id,
                    status_code=200,
                    latency_ms=lat_ms,
                    retry_attempt=attempt,
                    input_tokens=in_toks,
                    output_tokens=out_toks,
                )
                return text

            body_snippet = resp.text[:300]
            self.logger.log_event(
                model=self.model,
                strategy=strategy,
                paper_id=paper_id,
                status_code=resp.status_code,
                latency_ms=lat_ms,
                retry_attempt=attempt,
                error=body_snippet,
            )

            if _is_daily_quota_error(resp.status_code, resp.text):
                self.logger.record_quota_pause()
                raise DailyQuotaExhaustedError(
                    f"Gemini daily/tier quota exhausted for model '{self.model}' (HTTP 429): {body_snippet}"
                )

            if resp.status_code in (429, 503) and attempt < self.max_retries:
                delay = _parse_retry_after(resp.headers, self.base_backoff_sec * (2 ** attempt))
                await asyncio.sleep(delay)
                continue

            raise RuntimeError(f"Gemini API error {resp.status_code} on '{self.model}': {body_snippet}")

        raise RuntimeError(f"Gemini API failed: {last_err}")
