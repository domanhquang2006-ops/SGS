"""One adapter instance per authenticated chat request. No global conversation state."""
import json
import os
import re
import time

import requests
from urllib3.exceptions import ReadTimeoutError
from urllib3.util import Timeout

from .ai import demo, gemini_provider, grok_provider
from .ai.system_prompt import instructions
from .ai.tool_schemas import declarations
from .chat_orchestrator import SgsContractError, _validate_tool_arguments, redact_secrets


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
            if response.status_code == 429:
                raise requests.Timeout()
            if response.status_code != 200:
                raise ValueError("Provider request failed")
            raw = response.raw.read(262145, decode_content=True)
            if len(raw) > 262144:
                raise ValueError("Provider response too large")
            return provider.decode(json.loads(raw))


class AIAdapter:
    def __init__(self, warehouses):
        self.warehouses = warehouses
        self.calls = []
        self.deadline = time.monotonic() + 25
        self.fallback = False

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
                turns.append({"role": item["role"], "content": redact_secrets(item["content"])})
        return turns

    def _request(self, turns, tools):
        if os.getenv("SGS_AI_MODE") == "demo":
            return demo.answer(turns, self.warehouses)
        if os.getenv("SGS_AI_MODE") != "live":
            raise ValueError("Disabled")
        backup = _provider("GROK") if os.getenv("SGS_AI_FALLBACK") == "1" else None
        prompt = instructions(self.warehouses)
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError()
        if not self.fallback:
            try:
                return _post(gemini_provider, _provider("GEMINI"), prompt, turns, tools,
                             min(15, remaining) if backup else remaining)
            except (requests.Timeout, ReadTimeoutError):
                if not backup:
                    raise
                self.fallback = True
        remaining = self.deadline - time.monotonic()
        if not backup or remaining <= 0:
            raise TimeoutError()
        return _post(grok_provider, backup, prompt, turns, tools, remaining)

    def chat(self, *, messages, allowed_tools, correlation_id):
        # Once prepared, never retry a write or send the confirmation card to a provider.
        if self.calls and self.calls[-1]["name"] == "prepare_transfer_draft":
            label = "[Demo] " if os.getenv("SGS_AI_MODE") == "demo" else ""
            return {"reply": label + "Đề xuất đang chờ xác nhận. Chưa tạo phiếu."}
        try:
            if not is_configured():
                raise ValueError("Disabled")
            tools = declarations(allowed_tools)
            result = self._request(self._turns(messages), tools)
            if time.monotonic() >= self.deadline:
                raise TimeoutError()
            if "reply" in result:
                reply = result["reply"].strip()
                if not reply:
                    raise ValueError("Empty reply")
                return {"reply": redact_secrets(reply)[:2000]}
            name = result["name"]
            if name not in [tool["name"] for tool in tools]:
                raise SgsContractError("UNSUPPORTED_SCOPE", "Công cụ không được phép.")
            args = _validate_tool_arguments(name, result["arguments"])
            self.calls.append(result)
            return {"tool_calls": [{"name": name, "arguments": args}]}
        except SgsContractError:
            raise
        except Exception:
            # Do not propagate provider payloads, headers or transport diagnostics.
            raise SgsContractError("AI_UNAVAILABLE", "Dịch vụ AI tạm thời không khả dụng.") from None
