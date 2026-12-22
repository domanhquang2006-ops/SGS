from unittest.mock import Mock

from odoo import Command
from odoo.tests.common import TransactionCase, new_test_user

from ..services.chat_orchestrator import ChatOrchestrator
from ..services.tool_registry import execute_tool


class TestSgsTools(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.a, cls.b = cls.env["stock.warehouse"].create([
            {"name": "Tool A", "code": "T29A"}, {"name": "Tool B", "code": "T29B"},
        ])
        cls.staff = new_test_user(cls.env, login="tool29_staff",
                                  groups="stock.group_stock_user,sgs.group_sgs_chat_user")
        cls.manager = new_test_user(cls.env, login="tool29_manager",
                                    groups="stock.group_stock_user,sgs.group_sgs_transfer_approver")
        cls.staff.write({"allowed_warehouse_ids": [Command.set(cls.a.ids)]})
        cls.manager.write({"allowed_warehouse_ids": [Command.set((cls.a | cls.b).ids)]})
        cls.product, cls.other = cls.env["product.product"].create([
            {"name": name, "default_code": "SKU-T29-DUP", "type": "consu", "is_storable": True}
            for name in ("T29 Coffee", "T29 Tea")
        ])

    def call(self, name, args, actor=None):
        env = self.env(user=actor or self.staff)
        reply = execute_tool(env, name, args, correlation_id="tool29")
        self.assertEqual(reply["correlation_id"], "tool29")
        return reply

    def test_deny_non_tools(self):
        for name in ("confirm", "cancel", "status", "transfer.confirm", "transfer.status",
                     "sgs_confirm_proposal", "transfer.cancel", "execute_sql", "unknown"):
            with self.subTest(name=name):
                res = self.call(name, {"proposal_id": 1}, self.manager)
                self.assertEqual(res["error_code"], "UNSUPPORTED_SCOPE")
                self.assertIsNone(res["data"])

    def test_reject_overrides(self):
        for args in ({"query": "x", "limit": 21}, {"query": "x", "limit": True},
                     {"query": "x", "domain": []}, {"query": "x", "context": {}}, {"query": " "}):
            self.assertEqual(self.call("find_products", args)["error_code"], "INVALID_INPUT")

    def test_search_choice_and_limit(self):
        args = {"query": "SKU-T29-DUP"}
        res = self.call("find_products", args)
        self.assertEqual(res["status"], "needs_input")
        self.assertEqual({r["product_id"] for r in res["data"]}, {self.product.id, self.other.id})
        self.assertEqual(set(res["data"][0]), {"product_id", "code", "name"})
        truncated = self.call("find_products", dict(args, limit=1))
        self.assertEqual(truncated["status"], "needs_input")
        self.assertIsNone(truncated["data"])

    def test_unique_and_archived(self):
        args = {"query": "T29 Coffee"}
        row, = self.call("find_products", args)["data"]
        self.assertEqual(row["product_id"], self.product.id)
        self.assertEqual(row["uom_id"], self.product.uom_id.id)
        self.product.active = False
        self.assertEqual(self.call("find_products", args)["status"], "needs_input")
        denied = self.call("get_stock_summary", {"product_id": self.product.id, "warehouse_id": self.a.id})
        self.assertEqual(denied["error_code"], "ACCESS_DENIED")

    def test_empty_vs_denied(self):
        args = {"product_id": self.product.id, "warehouse_id": self.a.id}
        data = self.call("get_stock_summary", args)["data"]
        self.assertEqual([data[k] for k in ("on_hand_qty", "reserved_qty", "unreserved_qty")], [0, 0, 0])
        self.assertTrue(data["observed_at"].endswith("Z"))
        denied = self.call("get_stock_summary", dict(args, warehouse_id=self.b.id))
        self.assertEqual(denied["error_code"], "ACCESS_DENIED")
        self.assertIsNone(denied["data"])

    def test_missing_chat_group(self):
        actor = new_test_user(self.env, login="tool29_plain", groups="stock.group_stock_user")
        self.assertEqual(self.call("find_products", {"query": "Tea"}, actor)["error_code"], "ACCESS_DENIED")

    def test_prepare_requires_role_and_never_confirms(self):
        args = {"source_warehouse_id": self.a.id, "destination_warehouse_id": self.b.id,
                "quantity": 2, "product_id": self.product.id}
        self.staff.write({"allowed_warehouse_ids": [Command.set((self.a | self.b).ids)]})
        before = self.env["stock.picking"].search_count([])
        self.assertEqual(self.call("prepare_transfer_draft", args)["error_code"], "ACCESS_DENIED")
        res = self.call("prepare_transfer_draft", args, self.manager)
        self.assertEqual(res["status"], "ok")
        proposal = self.env["sgs.transfer.proposal"].browse(res["data"]["proposal_id"])
        self.assertEqual(proposal.state, "pending")
        self.assertFalse(proposal.picking_id)
        self.assertEqual(self.env["stock.picking"].search_count([]), before)

    def test_chat_discovers_registry_and_returns_choices(self):
        adapter = Mock()
        adapter.chat.return_value = {"tool_calls": [{"name": "find_products", "arguments": {"query": "SKU-T29-DUP"}}]}
        chat = ChatOrchestrator(self.env(user=self.staff), ai_adapter=adapter)
        self.assertEqual(chat.handle_chat_message("SKU-T29-DUP")["status"], "needs_input")
        adapter.chat.assert_called_once()
