import json
from typing import Any, Dict, List, Optional
import httpx
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential
from app.core.config import settings
from app.core.logging_config import logger
from app.services.ai_engine.fallback_synthesizer import generate_heuristic_ai_analysis


def _is_retryable_openai_error(exc: BaseException) -> bool:
    """Retry transient API/connection errors, but fail fast on exhausted quota/billing errors."""
    if isinstance(exc, RateLimitError):
        msg = str(exc).lower()
        if "insufficient_quota" in msg or "credit_balance_exhausted" in msg:
            return False
    return isinstance(exc, (APIError, APIConnectionError, RateLimitError))


def _get_system_prompt() -> str:
    from app.services.prompt_framework.anti_hallucination import ANTI_HALLUCINATION_SYSTEM_RULES
    return f"""
You are an expert full-stack AI Scientific Literature Analyst.
{ANTI_HALLUCINATION_SYSTEM_RULES}

Given the text or summary of a scientific research paper, analyze it thoroughly using exact terminology from the paper and generate a JSON object with EXACTLY the following 17 fields:

{{
  "executive_summary": "High-level 2-3 sentence executive summary of the paper",
  "research_problem": "Core problem or challenge the research aims to solve",
  "objectives": ["Objective 1", "Objective 2"],
  "methodology": "Detailed description of the proposed methodology and approach",
  "dataset_analysis": "Datasets used, sizes, and data preprocessing details",
  "algorithms_used": ["Algorithm 1", "Algorithm 2"],
  "evaluation_metrics": ["Metric 1", "Metric 2"],
  "results": "Key empirical results and performance highlights",
  "advantages": ["Advantage 1", "Advantage 2"],
  "limitations": ["Limitation 1", "Limitation 2"],
  "research_gap": "The key gap in prior literature that this paper addresses",
  "future_scope": "Potential future research directions suggested by authors",
  "applications": ["Application 1", "Application 2"],
  "novel_contributions": ["Contribution 1", "Contribution 2"],
  "difficulty_level": "Beginner | Intermediate | Advanced | Expert",
  "research_category": "Domain category (e.g., Computer Vision, NLP, Distributed Systems)",
  "confidence_score": 0.95
}}

NEVER output plain text, markdown blocks, or commentary. Output valid JSON only.
"""


SYSTEM_PROMPT = """You are an expert full-stack AI Scientific Literature Analyst."""


class AIService:
    """Reusable, asynchronous AI Analysis Service with retry logic and JSON enforcement."""

    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        self.base_url = settings.OPENAI_BASE_URL.strip() if settings.OPENAI_BASE_URL else ""
        self.is_vertex_express = bool(self.api_key and self.api_key.startswith("AQ."))
        effective_key = self.api_key or ("ollama" if self.base_url else "")
        client_kwargs = {"api_key": effective_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        self.client = AsyncOpenAI(**client_kwargs) if effective_key else None
        self._quota_exhausted = False

    async def _call_vertex_express_api(self, user_content: str) -> str:
        """Calls native Gemini generateContent endpoint using x-goog-api-key for AQ.* Gemini keys."""
        model_id = self.model if "gemini" in (self.model or "").lower() else "gemini-2.5-flash"
        if "aiplatform.googleapis.com" in self.base_url:
            url = f"https://aiplatform.googleapis.com/v1/publishers/google/models/{model_id}:generateContent"
        else:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": _get_system_prompt()}]},
            "contents": [{"role": "user", "parts": [{"text": user_content}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        headers = { 
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code in (429, 503):
                for alt_model in ("gemini-flash-lite-latest", "gemini-2.5-flash-lite", "gemini-flash-latest"):
                    if alt_model != model_id:
                        alt_url = url.replace(f"models/{model_id}:", f"models/{alt_model}:")
                        resp = await client.post(alt_url, json=payload, headers=headers)
                        if resp.status_code == 200:
                            break
            if resp.status_code != 200:
                raise RuntimeError(f"Vertex Express API error {resp.status_code}: {resp.text[:300]}")
            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                return "{}"
            parts = candidates[0].get("content", {}).get("parts", [])
            return parts[0].get("text", "{}") if parts else "{}"

    @staticmethod
    def _parse_json_response(raw: str) -> Dict[str, Any]:
        """Parses JSON from LLM output, stripping optional markdown code fences."""
        text = (raw or "{}").strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return json.loads(text)

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception(_is_retryable_openai_error),
    )
    async def _call_openai_api(self, user_content: str) -> str:
        if not self.client:
            raise ValueError("OpenAI API key not configured")

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": _get_system_prompt()},
                {"role": "user", "content": user_content},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        return response.choices[0].message.content or "{}"

    async def analyze_paper_content(
        self, title: str, abstract: str, keywords: str, full_text: str = "", method_name: str = "Proposed"
    ) -> Dict[str, Any]:
        """
        Asynchronously generates 17-field AI analysis.
        Uses OpenAI API if key is present; gracefully recovers using fallback synthesizer if API key is missing or calls fail.
        """
        if not self.client or self._quota_exhausted:
            if self._quota_exhausted:
                logger.info(f"OpenAI quota circuit-breaker active. Utilizing fallback synthesizer for method: {method_name}.")
            else:
                logger.info(f"OPENAI_API_KEY not configured. Utilizing fallback synthesizer for method: {method_name}.")
            return generate_heuristic_ai_analysis(title, abstract, keywords, method_name=method_name)

        prompt_input = f"Strategy: {method_name}\nTitle: {title}\nAbstract: {abstract}\nKeywords: {keywords}\nInstruction: {full_text[:3000]}"

        try:
            if self.is_vertex_express:
                raw_json = await self._call_vertex_express_api(prompt_input)
            else:
                raw_json = await self._call_openai_api(prompt_input)
            data = self._parse_json_response(raw_json)
            logger.info(f"OpenAI AI analysis successfully generated for paper: {title}")
            return data
        except Exception as e:
            err_lower = str(e).lower()
            if "insufficient_quota" in err_lower or "credit_balance_exhausted" in err_lower or "invalid_api_key" in err_lower:
                self._quota_exhausted = True
                logger.warning("OpenAI quota/key error detected; tripping circuit-breaker to avoid repeated 2s network timeouts.")
            logger.warning(f"OpenAI API call failed or timed out: {str(e)}. Recovering with fallback synthesizer.")
            return generate_heuristic_ai_analysis(title, abstract, keywords, method_name=method_name)

    async def generate_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 700,
    ) -> Optional[str]:
        """
        Reusable conversational completion helper supporting OpenAI/Groq/Ollama AND Gemini AQ.* keys.
        Returns None if no provider is configured or quota is exhausted so callers can fall back cleanly.
        """
        if not self.client or self._quota_exhausted:
            return None

        if self.is_vertex_express:
            system_text = "\n\n".join(m["content"] for m in messages if m.get("role") == "system")
            contents = [
                {
                    "role": "model" if m.get("role") == "assistant" else "user",
                    "parts": [{"text": m.get("content", "")}],
                }
                for m in messages
                if m.get("role") != "system"
            ]
            model_id = self.model if "gemini" in (self.model or "").lower() else "gemini-3.5-flash-lite"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
            payload: Dict[str, Any] = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            }
            if system_text:
                payload["systemInstruction"] = {"parts": [{"text": system_text}]}
            headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
                if resp.status_code in (429, 503):
                    for alt_model in ("gemini-flash-lite-latest", "gemini-2.5-flash-lite", "gemini-flash-latest"):
                        if alt_model != model_id:
                            alt_url = url.replace(f"models/{model_id}:", f"models/{alt_model}:")
                            resp = await client.post(alt_url, json=payload, headers=headers)
                            if resp.status_code == 200:
                                break
                if resp.status_code != 200:
                    raise RuntimeError(f"Gemini Chat API error {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                candidates = data.get("candidates", [])
                parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
                return parts[0].get("text") if parts else None

        chat_res = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return chat_res.choices[0].message.content

    async def generate_structured_json_completion(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model_id: str = "gemini-3.5-flash-lite",
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout_seconds: float = 30.0,
    ) -> Dict[str, Any]:
        """
        Execute a structured JSON generation call matching Phase 28B C2/C3 settings.
        Returns text, resolved model_id, token usage metadata (None when unavailable),
        and explicit error categorization without silent substitutions.
        """
        if not self.client or self._quota_exhausted:
            return {
                "ok": False,
                "text": None,
                "model_id": model_id,
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "error_type": "quota_exhausted" if self._quota_exhausted else "provider_unconfigured",
                "error_message": (
                    "Provider quota circuit-breaker active."
                    if self._quota_exhausted
                    else "AI provider API key is not configured."
                ),
            }

        if self.is_vertex_express:
            target_model = model_id or "gemini-3.5-flash-lite"
            if "aiplatform.googleapis.com" in self.base_url:
                url = f"https://aiplatform.googleapis.com/v1/publishers/google/models/{target_model}:generateContent"
            else:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent"
            payload: Dict[str, Any] = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                    "responseMimeType": "application/json",
                },
            }
            headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
            try:
                async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                    resp = await client.post(url, json=payload, headers=headers)
            except httpx.TimeoutException as exc:
                return {
                    "ok": False,
                    "text": None,
                    "model_id": target_model,
                    "input_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "error_type": "timeout",
                    "error_message": f"Provider request timed out after {timeout_seconds}s: {exc}",
                }
            except Exception as exc:
                return {
                    "ok": False,
                    "text": None,
                    "model_id": target_model,
                    "input_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "error_type": "provider_error",
                    "error_message": str(exc),
                }

            if resp.status_code == 429:
                return {
                    "ok": False,
                    "text": None,
                    "model_id": target_model,
                    "input_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "error_type": "rate_limit",
                    "error_message": f"Provider rate limit exceeded (HTTP 429): {resp.text[:240]}",
                }
            if resp.status_code != 200:
                return {
                    "ok": False,
                    "text": None,
                    "model_id": target_model,
                    "input_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "error_type": f"http_{resp.status_code}",
                    "error_message": f"Provider HTTP {resp.status_code}: {resp.text[:240]}",
                }

            data = resp.json()
            candidates = data.get("candidates", [])
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            text = parts[0].get("text") if parts else None
            usage = data.get("usageMetadata") or {}
            in_tok = usage.get("promptTokenCount")
            out_tok = usage.get("candidatesTokenCount")
            tot_tok = usage.get("totalTokenCount")
            if tot_tok is None and isinstance(in_tok, int) and isinstance(out_tok, int):
                tot_tok = in_tok + out_tok
            return {
                "ok": bool(text),
                "text": text,
                "model_id": target_model,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": tot_tok,
                "error_type": None if text else "empty_response",
                "error_message": None if text else "Provider returned empty candidates.",
            }

        # OpenAI / OpenAI-compatible path
        try:
            target_model = self.model or model_id
            chat_res = await self.client.chat.completions.create(
                model=target_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout_seconds,
            )
            usage = getattr(chat_res, "usage", None)
            in_tok = getattr(usage, "prompt_tokens", None) if usage else None
            out_tok = getattr(usage, "completion_tokens", None) if usage else None
            tot_tok = getattr(usage, "total_tokens", None) if usage else None
            content = chat_res.choices[0].message.content if chat_res.choices else None
            return {
                "ok": bool(content),
                "text": content,
                "model_id": target_model,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": tot_tok,
                "error_type": None if content else "empty_response",
                "error_message": None if content else "Provider returned empty message.",
            }
        except RateLimitError as exc:
            return {
                "ok": False,
                "text": None,
                "model_id": self.model or model_id,
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "error_type": "rate_limit",
                "error_message": str(exc),
            }
        except Exception as exc:
            err_name = type(exc).__name__.lower()
            is_timeout = "timeout" in err_name or "timeout" in str(exc).lower()
            return {
                "ok": False,
                "text": None,
                "model_id": self.model or model_id,
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "error_type": "timeout" if is_timeout else "provider_error",
                "error_message": str(exc),
            }


ai_service = AIService()
