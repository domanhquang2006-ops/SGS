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
        for item in (response({"invalid": True}), gemini(self.call, self.call),
                     gemini({"text": ""}), response(status=302), response(status=403)):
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
