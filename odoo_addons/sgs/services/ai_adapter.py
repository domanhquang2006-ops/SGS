"""One adapter instance per authenticated chat request. No global conversation state."""
import json
import logging
import math
import os
import re
import time

import requests
from urllib3.exceptions import ReadTimeoutError
from urllib3.util import Timeout

from .ai import demo
from .ai.tool_schemas import declarations
from .chat_orchestrator import SgsContractError, _validate_tool_arguments, redact_secrets
from .prompts import build_system_prompt
from .providers import gemini as gemini_provider, grok as grok_provider

_logger = logging.getLogger(__name__)
_DEFAULT_TIMEOUT = 25
_AQ_KEY_RE = re.compile(r"AQ\.[0-9A-Za-z_.-]{16,}")


def _redact(text):
    return _AQ_KEY_RE.sub("[REDACTED]", redact_secrets(text))


class _FallbackableProviderError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _timeout_seconds(override=None):
    if override is not None:
        if isinstance(override, bool) or not isinstance(override, (int, float)):
            raise ValueError("invalid_timeout")
        value = float(override)
        if not math.isfinite(value) or value <= 0:
            raise ValueError("invalid_timeout")
        return min(value, float(_DEFAULT_TIMEOUT))
    raw = os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "").strip()
    if raw:
        try:
            value = float(raw)
        except ValueError:
            return float(_DEFAULT_TIMEOUT)
        if math.isfinite(value) and value > 0:
            return max(1.0, min(value, float(_DEFAULT_TIMEOUT)))
    return float(_DEFAULT_TIMEOUT)


def _provider(name):
    model = os.getenv(name + "_MODEL", "").strip()
    key = os.getenv(name + "_API_KEY", "").strip()
    if not key or key.startswith("your_") or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", model):
        return None
    return model, key


def is_configured():
    mode = os.getenv("SGS_AI_MODE")
    return os.getenv("SGS_CHAT_API_ENABLED") == "1" and (
        mode == "demo" or (mode == "live" and bool(_provider("GEMINI")))
    )


def get_ai_adapter(env):
    if not is_configured():
        return None
    env.user._sgs_check_chat_access()
    warehouses = env["stock.warehouse"].search([
        ("id", "in", env.user.allowed_warehouse_ids.ids),
        ("company_id", "=", env.company.id), ("active", "=", True),
    ])
    return AIAdapter({w.code: w.id for w in warehouses})


def _post(provider, config, prompt, turns, tools, budget):
    url, headers, body = provider.request(*config, prompt, turns, tools)
    with requests.Session() as session:
        session.trust_env = False
        with session.post(url, headers=headers, json=body, allow_redirects=False,
                          timeout=Timeout(total=budget, connect=min(4, budget)), stream=True) as response:
            if response.status_code == 402:
                raise _FallbackableProviderError("payment_required_402")
            if response.status_code == 429:
                raise _FallbackableProviderError("rate_limit_429")
            if 500 <= response.status_code < 600:
                raise _FallbackableProviderError(f"http_{response.status_code}")
            if response.status_code != 200:
                raise ValueError(f"http_{response.status_code}")
            raw = response.raw.read(262145, decode_content=True)
            if len(raw) > 262144:
                raise ValueError("response_too_large")
            try:
                payload = json.loads(raw)
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise _FallbackableProviderError("invalid_json") from None
            try:
                decoded = provider.decode(payload)
            except (KeyError, TypeError, ValueError):
                raise _FallbackableProviderError("malformed_response") from None
            if "reply" in decoded and (not isinstance(decoded["reply"], str) or not decoded["reply"].strip()):
                raise _FallbackableProviderError("empty_reply")
            return decoded


class AIAdapter:
    def __init__(self, warehouses, timeout=None):
        self.warehouses = warehouses
        self.calls = []
        self.timeout = _timeout_seconds(timeout)
        self.deadline = time.monotonic() + self.timeout
        self.fallback = False
        self.active_provider = "demo" if os.getenv("SGS_AI_MODE") == "demo" else "gemini"

    def _turns(self, messages):
        turns = []
        calls = iter(self.calls)
        for item in messages:
            if item["role"] == "tool":
                call = next(calls)
                if item["name"] != call["name"] or item["content"]["status"] != "ok":
                    raise ValueError("Mismatched result")
                data = item["content"]["data"]
                turns.append({"role": "tool", "call": call, "data": data})
            elif item["role"] in ("user", "assistant"):
                turns.append({"role": item["role"], "content": _redact(item["content"])})
        return turns

    def _request(self, turns, tools, correlation_id, deadline):
        mode = os.getenv("SGS_AI_MODE")
        if mode == "demo":
            self.active_provider = "demo"
            return demo.answer(turns, self.warehouses)
        if mode != "live":
            raise ValueError("disabled")
        backup = _provider("GROK") if os.getenv("SGS_AI_FALLBACK") == "1" else None
        prompt = build_system_prompt(self.warehouses)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError()
        if not self.fallback:
            primary = _provider("GEMINI")
            if not primary:
                raise ValueError("missing_primary")
            self.active_provider = "gemini"
            try:
                return _post(gemini_provider, primary, prompt, turns, tools,
                             min(15, remaining) if backup else remaining)
            except (requests.Timeout, ReadTimeoutError, _FallbackableProviderError) as exc:
                reason = exc.reason if isinstance(exc, _FallbackableProviderError) else "timeout"
                if not backup:
                    raise
                self.fallback = True
                self.active_provider = "grok"
                _logger.warning("SGS AI fallback cid=%s from=gemini to=grok reason=%s", correlation_id, reason)
        remaining = deadline - time.monotonic()
        if not backup or remaining <= 0:
            raise TimeoutError()
        self.active_provider = "grok"
        return _post(grok_provider, backup, prompt, turns, tools, remaining)

    def chat(self, *, messages, allowed_tools, correlation_id, timeout=None):
        # Once prepared, never retry a write or send the confirmation card to a provider.
        if self.calls and self.calls[-1]["name"] == "prepare_transfer_draft":
            label = "[Demo] " if os.getenv("SGS_AI_MODE") == "demo" else ""
            return {"reply": label + "Đề xuất đang chờ xác nhận. Chưa tạo phiếu."}
        started = time.monotonic()
        try:
            deadline = self.deadline if timeout is None else min(self.deadline, started + _timeout_seconds(timeout))
            if not is_configured():
                raise ValueError("disabled")
            tools = declarations(allowed_tools)
            result = self._request(self._turns(messages), tools, correlation_id, deadline)
            if time.monotonic() >= deadline:
                raise TimeoutError()
            latency_ms = int((time.monotonic() - started) * 1000)
            if "reply" in result:
                reply = result["reply"].strip()
                if not reply:
                    raise ValueError("empty_reply")
                _logger.info("SGS AI response cid=%s provider=%s latency_ms=%d outcome=reply",
                             correlation_id, self.active_provider, latency_ms)
                return {"reply": _redact(reply)[:2000]}
            name = result["name"]
            if name not in [tool["name"] for tool in tools]:
                _logger.warning("SGS AI disallowed tool cid=%s provider=%s tool=%s",
                                correlation_id, self.active_provider, _redact(str(name))[:64])
                raise SgsContractError("UNSUPPORTED_SCOPE", "Công cụ không được phép.")
            args = _validate_tool_arguments(name, result["arguments"])
            self.calls.append(result)
            _logger.info("SGS AI response cid=%s provider=%s latency_ms=%d outcome=tool_call tool=%s",
                         correlation_id, self.active_provider, latency_ms, name)
            return {"tool_calls": [{"name": name, "arguments": args}]}
        except SgsContractError:
            raise
        except Exception as exc:
            if isinstance(exc, _FallbackableProviderError):
                reason = exc.reason
            elif isinstance(exc, (TimeoutError, requests.Timeout, ReadTimeoutError)):
                reason = "timeout"
            else:
                reason = type(exc).__name__
            _logger.warning("SGS AI unavailable cid=%s provider=%s reason=%s",
                            correlation_id, self.active_provider, reason)
            # Do not propagate provider payloads, headers or transport diagnostics.
            raise SgsContractError("AI_UNAVAILABLE", "Dịch vụ AI tạm thời không khả dụng.") from None
