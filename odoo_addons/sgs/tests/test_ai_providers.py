import json
import os
from unittest.mock import MagicMock, patch

import requests

from odoo.tests.common import TransactionCase

from ..services.ai_adapter import AIAdapter
from ..services.chat_orchestrator import SgsContractError


def response(payload=None, status=200):
    reply = MagicMock()
    reply.__enter__.return_value = reply
    reply.status_code = status
    reply.raw.read.return_value = json.dumps(payload).encode()
    return reply


def gemini(*parts):
    return response({"candidates": [{"finishReason": "STOP", "content": {
        "role": "model", "parts": list(parts),
    }}]})


@patch.dict(os.environ, SGS_CHAT_API_ENABLED="1", SGS_AI_MODE="live", SGS_AI_FALLBACK="1",
            GEMINI_MODEL="test-g", GEMINI_API_KEY="test-primary", GROK_MODEL="test-x",
            GROK_API_KEY="test-secondary")
class TestAIProviders(TransactionCase):
    def setUp(self):
        super().setUp()
        mock_http = patch.object(requests.Session, "post")
        self.post = mock_http.start()
        self.addCleanup(mock_http.stop)
        self.adapter = AIAdapter({"A": 1})
        self.turns = [{"role": "user", "content": "Tồn trà password=hidden"}]
        self.call = {"functionCall": {"name": "find_products", "args": {"query": "trà"}, "id": "c1"},
                     "thoughtSignature": "signed-turn"}
        self.output = {"role": "tool", "name": "find_products",
                       "content": {"status": "ok", "data": [{"product_id": 8}], "correlation_id": "private"}}

    def ask(self):
        return self.adapter.chat(messages=self.turns, allowed_tools=["find_products", "get_stock_summary"],
                                 correlation_id="test")

    def test_signed_function_roundtrip(self):
        self.post.side_effect = [gemini(self.call), gemini({"text": "trà"})]
        self.assertEqual(self.ask()["tool_calls"][0]["arguments"]["query"], "trà")
        self.turns.append(self.output)
        self.assertEqual(self.ask()["reply"], "trà")
        body = self.post.call_args.kwargs["json"]
        self.assertNotIn("hidden", str(body))
        self.assertNotIn("private", str(body))
        self.assertNotIn("prepare_transfer_draft", str(body))
        self.assertEqual(body["contents"][-2]["parts"], [self.call])
        self.assertEqual(body["contents"][-1]["parts"][0]["functionResponse"]["id"], "c1")
        self.assertFalse(self.post.call_args.kwargs["allow_redirects"])

    def test_429_switch_once_and_pair_call_id(self):
        self.post.side_effect = [response(status=429), response({"status": "completed", "output": [{
            "type": "function_call", "name": "find_products", "call_id": "x1",
            "arguments": json.dumps({"query": "trà"}),
        }]}), response({"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": "Đã tìm thấy"}]}]})]
        self.ask()
        self.turns.append(self.output)
        self.assertEqual(self.ask()["reply"], "Đã tìm thấy")
        self.assertEqual(self.post.call_count, 3)
        body = self.post.call_args.kwargs["json"]
        self.assertFalse(body["store"])
        self.assertEqual([x["call_id"] for x in body["input"][-2:]], ["x1", "x1"])

    def test_timeout_after_lookup_preserves_result(self):
        self.post.side_effect = [gemini(self.call), requests.Timeout(), response({
            "status": "completed", "output": [{"type": "message", "content": [
                {"type": "output_text", "text": "OK"}]}]})]
        self.ask()
        self.turns.append(self.output)
        self.assertEqual(self.ask()["reply"], "OK")
        body = self.post.call_args.kwargs["json"]
        self.assertNotIn("signed-turn", str(body))
        self.assertIn("product_id", body["input"][-1]["output"])

    def test_disallowed_or_invalid_calls(self):
        for name, args in (("confirm", {}), ("prepare_transfer_draft", {}),
                           ("find_products", {"query": "tea", "context": {}})):
            self.post.return_value = gemini({"functionCall": {"name": name, "args": args}})
            with self.assertRaises(SgsContractError):
                self.ask()
        self.assertFalse(self.adapter.calls)

    def test_reject_malformed_and_parallel(self):
        with patch.dict(os.environ, SGS_AI_FALLBACK="0"):
            for item in (response({"invalid": True}), gemini(self.call, self.call),
                         gemini({"text": ""}), response(status=302), response(status=403)):
                self.adapter = AIAdapter({"A": 1})
                self.post.return_value = item
                with self.assertRaises(SgsContractError) as exc:
                    self.ask()
                self.assertEqual(exc.exception.error_code, "AI_UNAVAILABLE")
        self.assertEqual(self.post.call_count, 5)

    def test_no_fallback_by_default(self):
        self.post.side_effect = requests.Timeout("test-primary")
        with patch.dict(os.environ, SGS_AI_FALLBACK="0"), self.assertRaises(SgsContractError) as exc:
            self.ask()
        self.assertNotIn("test-primary", str(exc.exception))
        self.post.assert_called_once()

    def test_both_providers_unavailable(self):
        self.post.side_effect = [requests.Timeout(), requests.Timeout("test-secondary")]
        with self.assertRaises(SgsContractError) as exc:
            self.ask()
        self.assertNotIn("test-secondary", str(exc.exception))
        self.assertEqual(self.post.call_count, 2)

    def test_no_network_after_proposal(self):
        self.adapter.calls.append({"name": "prepare_transfer_draft"})
        self.assertIn("chờ xác nhận", self.ask()["reply"])
        self.post.assert_not_called()

    def test_raw_socket_timeout_uses_backup(self):
        from urllib3.exceptions import ReadTimeoutError
        first = response()
        first.raw.read.side_effect = ReadTimeoutError(None, "/", "read timeout")
        self.post.side_effect = [first, response({"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": "OK"}]},
        ]})]
        self.assertEqual(self.ask()["reply"], "OK")
        self.assertEqual(self.post.call_count, 2)

    def test_budget_exhausted(self):
        self.adapter.deadline = 0
        with self.assertRaises(SgsContractError):
            self.ask()
        self.post.assert_not_called()

    def test_invalid_json_fallback_to_grok(self):
        bad = response()
        bad.raw.read.return_value = b"{not-valid-json"
        self.post.side_effect = [bad, response({"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": "Fallback OK"}]},
        ]})]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="INFO") as logs:
            self.assertEqual(self.ask()["reply"], "Fallback OK")
        joined = "\n".join(logs.output)
        self.assertIn("cid=test", joined)
        self.assertIn("reason=invalid_json", joined)
        self.assertNotIn("test-primary", joined)
        self.assertNotIn("test-secondary", joined)
        self.assertEqual(self.post.call_count, 2)

    def test_malformed_payload_fallback_to_grok(self):
        self.post.side_effect = [response({"invalid": True}), response({"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": "Recovered"}]},
        ]})]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="INFO") as logs:
            self.assertEqual(self.ask()["reply"], "Recovered")
        joined = "\n".join(logs.output)
        self.assertIn("cid=test", joined)
        self.assertIn("reason=malformed_response", joined)
        self.assertEqual(self.post.call_count, 2)

    def test_both_malformed_returns_ai_unavailable(self):
        bad_g = response()
        bad_g.raw.read.return_value = b"{broken-gemini"
        bad_x = response()
        bad_x.raw.read.return_value = b"{broken-grok"
        self.post.side_effect = [bad_g, bad_x]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="WARNING") as logs:
            with self.assertRaises(SgsContractError) as exc:
                self.ask()
        self.assertEqual(exc.exception.error_code, "AI_UNAVAILABLE")
        joined = "\n".join(logs.output)
        self.assertIn("cid=test", joined)
        self.assertEqual(self.post.call_count, 2)

    def test_302_and_403_do_not_fallback(self):
        for status in (302, 403):
            self.post.reset_mock()
            self.adapter = AIAdapter({"A": 1})
            self.post.return_value = response(status=status)
            with self.assertRaises(SgsContractError) as exc:
                self.ask()
            self.assertEqual(exc.exception.error_code, "AI_UNAVAILABLE")
            self.post.assert_called_once()

    def test_503_fallback_to_grok(self):
        self.post.side_effect = [response(status=503), response({"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": "Grok OK"}]},
        ]})]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="INFO") as logs:
            self.assertEqual(self.ask()["reply"], "Grok OK")
        self.assertIn("reason=http_503", "\n".join(logs.output))
        self.assertEqual(self.post.call_count, 2)

    def test_timeout_config_and_override(self):
        with patch.dict(os.environ, AI_REQUEST_TIMEOUT_SECONDS="12"):
            self.assertEqual(AIAdapter({"A": 1}).timeout, 12.0)
        with patch.dict(os.environ, AI_REQUEST_TIMEOUT_SECONDS="99"):
            self.assertEqual(AIAdapter({"A": 1}).timeout, 25.0)
        with patch.dict(os.environ, AI_REQUEST_TIMEOUT_SECONDS="bad"):
            self.assertEqual(AIAdapter({"A": 1}).timeout, 25.0)
        self.assertEqual(AIAdapter({"A": 1}, timeout=10).timeout, 10.0)
        self.assertEqual(AIAdapter({"A": 1}, timeout=60).timeout, 25.0)
        self.post.return_value = gemini({"text": "ok"})
        self.assertEqual(
            self.adapter.chat(messages=self.turns, allowed_tools=["find_products"],
                              correlation_id="cid-t", timeout=5)["reply"],
            "ok",
        )
        timeout_arg = self.post.call_args.kwargs["timeout"]
        self.assertLessEqual(timeout_arg.total, 5.0)

    def test_logs_include_correlation_id_and_redact_secrets(self):
        fake_key = "AIza" + "SecretValue1234567890ABCD"
        self.post.return_value = gemini({"functionCall": {"name": fake_key, "args": {}}})
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="WARNING") as logs:
            with self.assertRaises(SgsContractError) as exc:
                self.adapter.chat(messages=self.turns, allowed_tools=["find_products"],
                                  correlation_id="cid-leak-check")
        self.assertEqual(exc.exception.error_code, "UNSUPPORTED_SCOPE")
        joined = "\n".join(logs.output)
        self.assertIn("cid=cid-leak-check", joined)
        self.assertNotIn(fake_key, joined)
        self.assertNotIn("test-primary", joined)
        self.assertNotIn("test-secondary", joined)
        self.assertNotIn("hidden", joined)

        self.adapter = AIAdapter({"A": 1})
        self.post.side_effect = [requests.Timeout("test-primary"), requests.Timeout("test-secondary")]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="WARNING") as logs2:
            with self.assertRaises(SgsContractError):
                self.adapter.chat(messages=self.turns, allowed_tools=["find_products"],
                                  correlation_id="cid-outage-check")
        joined2 = "\n".join(logs2.output)
        self.assertIn("cid=cid-outage-check", joined2)
        self.assertNotIn("test-primary", joined2)
        self.assertNotIn("test-secondary", joined2)

    def test_gemini_invalid_function_call_args_triggers_fallback(self):
        self.post.side_effect = [
            gemini({"functionCall": {"name": "find_products", "args": ["not-a-dict"]}}),
            response({"status": "completed", "output": [
                {"type": "message", "content": [{"type": "output_text", "text": "Fallback OK"}]},
            ]}),
        ]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="INFO") as logs:
            self.assertEqual(self.ask()["reply"], "Fallback OK")
        self.assertIn("reason=malformed_response", "\n".join(logs.output))
        self.assertEqual(self.post.call_count, 2)

    def test_402_fallback_to_grok(self):
        self.post.side_effect = [response(status=402), response({"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": "Fallback 402 OK"}]},
        ]})]
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="INFO") as logs:
            self.assertEqual(self.ask()["reply"], "Fallback 402 OK")
        joined = "\n".join(logs.output)
        self.assertIn("cid=test", joined)
        self.assertIn("reason=payment_required_402", joined)
        self.assertEqual(self.post.call_count, 2)

    def test_redacts_google_aq_key(self):
        fake_aq = "AQ.Ab8RNTestFakeKey1234567890"
        self.turns = [{"role": "user", "content": f"key {fake_aq}"}]
        self.post.return_value = gemini({"text": f"reply {fake_aq}"})
        res = self.ask()
        self.assertNotIn(fake_aq, str(self.post.call_args.kwargs["json"]))
        self.assertNotIn(fake_aq, res["reply"])
        self.post.return_value = gemini({"functionCall": {"name": fake_aq, "args": {}}})
        with self.assertLogs("odoo.addons.sgs.services.ai_adapter", level="WARNING") as logs:
            with self.assertRaises(SgsContractError) as exc:
                self.ask()
        self.assertEqual(exc.exception.error_code, "UNSUPPORTED_SCOPE")
        self.assertNotIn(fake_aq, "\n".join(logs.output))

    def test_prompts_providers_and_section20_contract(self):
        from ..services.ai.tool_schemas import declarations
        from ..services.prompts import build_system_prompt
        from ..services.providers import PROVIDERS, get_provider

        self.assertEqual(set(PROVIDERS), {"gemini", "grok"})
        for key in ("gemini", "grok"):
            provider = get_provider(key)
            self.assertTrue(callable(provider.request))
            self.assertTrue(callable(provider.decode))
        with self.assertRaises(KeyError):
            get_provider("unknown")

        prompt = build_system_prompt({"WHA": 1})
        self.assertIn("WHA", prompt)
        self.assertIn("Không xác nhận", prompt)

        tools = declarations([
            "find_products", "get_stock_summary", "prepare_transfer_draft",
            "confirm", "execute_sql",
        ])
        self.assertEqual(
            [tool["name"] for tool in tools],
            ["find_products", "get_stock_summary", "prepare_transfer_draft"],
        )
        by_name = {tool["name"]: tool["parameters"]["required"] for tool in tools}
        self.assertEqual(by_name["find_products"], ["query"])
        self.assertEqual(by_name["get_stock_summary"], ["product_id", "warehouse_id"])
        self.assertEqual(
            by_name["prepare_transfer_draft"],
            ["product_id", "source_warehouse_id", "destination_warehouse_id", "quantity"],
        )
