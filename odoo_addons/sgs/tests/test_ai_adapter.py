import os
from unittest.mock import patch

from odoo import Command
from odoo.tests.common import TransactionCase, new_test_user

from ..models.ir_http import _chat_api_ready
from ..services.ai_adapter import get_ai_adapter
from ..services.chat_orchestrator import ChatOrchestrator


@patch.dict(os.environ, SGS_CHAT_API_ENABLED="1", SGS_AI_MODE="demo")
class TestAIAdapter(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        wh_a, wh_b = cls.env["stock.warehouse"].create([
            {"name": "SGS-16 A", "code": "A16"}, {"name": "SGS-16 B", "code": "B16"},
        ])
        cls.env["product.product"].create({
            "name": "SGS-16 Tea", "default_code": "SKU-A16-TEA",
            "type": "consu", "is_storable": True,
        })
        cls.staff = new_test_user(cls.env, login="sgs16staff",
                                  groups="stock.group_stock_user,sgs.group_sgs_chat_user")
        cls.manager = new_test_user(cls.env, login="sgs16manager",
                                    groups="stock.group_stock_user,sgs.group_sgs_transfer_approver")
        cls.staff.write({"allowed_warehouse_ids": [Command.set(wh_a.ids)]})
        cls.manager.write({"allowed_warehouse_ids": [Command.set((wh_a | wh_b).ids)]})

    def ask(self, message, user=None):
        with patch("requests.Session.post", side_effect=AssertionError("unexpected HTTP")) as post:
            data = ChatOrchestrator(self.env(user=user or self.staff)).handle_chat_message(message)
            post.assert_not_called()
            return data

    def test_demo_lookup_uses_real_tools(self):
        self.assertTrue(_chat_api_ready(self.env(user=self.staff)))
        result = self.ask("Tồn SKU-A16-TEA A16")
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["data"]["tools_used"], ["find_products", "get_stock_summary"])
        self.assertIn("chưa giữ 0", result["data"]["reply"])

    def test_warehouse_visibility(self):
        adapter = get_ai_adapter(self.env(user=self.staff))
        self.assertEqual(list(adapter.warehouses), ["A16"])
        result = self.ask("Tồn SKU-A16-TEA B16")
        self.assertEqual(result["data"]["tools_used"], ["find_products"])
        self.assertNotIn("B16", result["data"]["reply"])

    def test_approval_stays_manual(self):
        picking = self.env["stock.picking"]
        before = picking.search_count([])
        result = self.ask("Chuyển SKU-A16-TEA 3 A16 B16", self.manager)
        self.assertEqual(result["status"], "ok", result)
        card = result["data"]["proposal"]
        self.assertTrue(card["confirmation_required"])
        self.assertEqual(card["quantity"], 3)
        self.assertEqual(self.env["sgs.transfer.proposal"].browse(card["proposal_id"]).state, "pending")
        self.assertEqual(picking.search_count([]), before)

    def test_chat_user_cannot_prepare(self):
        self.staff.write({"allowed_warehouse_ids": [Command.set(self.manager.allowed_warehouse_ids.ids)]})
        self.assertEqual(self.ask("Chuyển SKU-A16-TEA 3 A16 B16")["error_code"], "UNSUPPORTED_SCOPE")

    def test_no_implicit_confirmation(self):
        result = self.ask("Xác nhận phiếu 123")
        self.assertEqual(result["data"]["tools_used"], [])

    def test_off_and_missing_credentials(self):
        for mode, enabled in (("demo", "0"), ("live", "1"), ("other", "1")):
            with self.subTest(mode=mode), patch.dict(os.environ, SGS_AI_MODE=mode,
                    SGS_CHAT_API_ENABLED=enabled, GEMINI_API_KEY="your_gemini_api_key_here"):
                self.assertFalse(_chat_api_ready(self.env(user=self.staff)))
                self.assertEqual(self.ask("Tồn SKU-A16-TEA A16")["error_code"], "AI_UNAVAILABLE")
