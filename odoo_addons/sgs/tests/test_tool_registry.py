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


class TestSgsReadToolsSgs19(TransactionCase):
    """Comprehensive SGS-19 acceptance suite for find_products, get_stock_summary & prompts."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.wh_a, cls.wh_b = cls.env["stock.warehouse"].create([
            {"name": "SGS-19 WH-A", "code": "S19A", "company_id": cls.company.id},
            {"name": "SGS-19 WH-B", "code": "S19B", "company_id": cls.company.id},
        ])
        cls.zone_1 = cls.env["stock.location"].create({
            "name": "S19-Zone-1",
            "usage": "internal",
            "location_id": cls.wh_a.lot_stock_id.id,
            "company_id": cls.company.id,
        })
        cls.outside_loc = cls.env["stock.location"].create({
            "name": "S19-Outside-Stock",
            "usage": "internal",
            "location_id": cls.wh_a.view_location_id.id,
            "company_id": cls.company.id,
        })
        cls.ext_owner = cls.env["res.partner"].create({"name": "SGS-19 External Owner"})
        cls.staff_a = new_test_user(
            cls.env,
            login="sgs_qa_staff_a_s19",
            groups="stock.group_stock_user,sgs.group_sgs_chat_user",
        )
        cls.staff_a.write({"allowed_warehouse_ids": [Command.set(cls.wh_a.ids)]})
        cls.staff_env = cls.env(user=cls.staff_a)

        cls.sku_std = cls.env["product.product"].create({
            "name": "SGS-19 Sữa Tươi",
            "default_code": "SKU-S19-STD",
            "type": "consu",
            "is_storable": True,
        })
        cls.sku_dup_1, cls.sku_dup_2 = cls.env["product.product"].create([
            {
                "name": "SGS-19 Nước Khoáng 500ml",
                "default_code": "SKU-S19-DUP-01",
                "type": "consu",
                "is_storable": True,
            },
            {
                "name": "SGS-19 Nước Khoáng 1500ml",
                "default_code": "SKU-S19-DUP-02",
                "type": "consu",
                "is_storable": True,
            },
        ])
        cls.sku_no_stock = cls.env["product.product"].create({
            "name": "SGS-19 Trà Không Tồn",
            "default_code": "SKU-S19-NO-STOCK",
            "type": "consu",
            "is_storable": True,
        })
        cls.sku_neg = cls.env["product.product"].create({
            "name": "SGS-19 Cà Phê Tồn Âm",
            "default_code": "SKU-S19-NEG",
            "type": "consu",
            "is_storable": True,
        })
        cls.sku_shared = cls.env["product.product"].create({
            "name": "SGS-19 Dùng Chung",
            "default_code": "SKU-S19-SHARED",
            "type": "consu",
            "is_storable": True,
            "company_id": False,
        })

        # Seed SKU-S19-STD via standard inventory adjustments & pickings:
        # WH-A/Stock: 12 on hand, 3 reserved
        # WH-A/Stock/S19-Zone-1: 8 on hand, 2 reserved
        # Excluded: outside internal location (25), external owner (7), WH-B (50)
        Quant = cls.env["stock.quant"]

        def _apply_inv(product, location, qty, owner=False):
            vals = {
                "product_id": product.id,
                "location_id": location.id,
                "inventory_quantity": qty,
            }
            if owner:
                vals["owner_id"] = owner.id
            Quant.with_context(inventory_mode=True).create(vals).action_apply_inventory()

        _apply_inv(cls.sku_std, cls.wh_a.lot_stock_id, 12.0)
        _apply_inv(cls.sku_std, cls.zone_1, 8.0)
        _apply_inv(cls.sku_std, cls.outside_loc, 25.0)
        _apply_inv(cls.sku_std, cls.wh_a.lot_stock_id, 7.0, owner=cls.ext_owner)
        _apply_inv(cls.sku_std, cls.wh_b.lot_stock_id, 50.0)

        Picking = cls.env["stock.picking"]
        for src_loc, qty, origin in (
            (cls.wh_a.lot_stock_id, 3.0, "SGS19-RES-STOCK"),
            (cls.zone_1, 2.0, "SGS19-RES-ZONE1"),
        ):
            picking = Picking.create({
                "picking_type_id": cls.wh_a.int_type_id.id,
                "location_id": src_loc.id,
                "location_dest_id": cls.wh_b.lot_stock_id.id,
                "origin": origin,
                "move_ids": [Command.create({
                    "product_id": cls.sku_std.id,
                    "product_uom": cls.sku_std.uom_id.id,
                    "product_uom_qty": qty,
                    "location_id": src_loc.id,
                    "location_dest_id": cls.wh_b.lot_stock_id.id,
                })],
            })
            picking.action_confirm()
            picking.action_assign()

        # Seed SKU-S19-NEG (-2/0/-2) via standard validated outgoing transfer
        customer_loc = cls.env.ref("stock.stock_location_customers")
        out_picking = Picking.create({
            "picking_type_id": cls.wh_a.out_type_id.id,
            "location_id": cls.wh_a.lot_stock_id.id,
            "location_dest_id": customer_loc.id,
            "origin": "SGS19-NEG-STOCK",
            "move_ids": [Command.create({
                "product_id": cls.sku_neg.id,
                "product_uom": cls.sku_neg.uom_id.id,
                "product_uom_qty": 2.0,
                "quantity": 2.0,
                "location_id": cls.wh_a.lot_stock_id.id,
                "location_dest_id": customer_loc.id,
            })],
        })
        out_picking.action_confirm()
        out_picking.with_context(skip_backorder=True).button_validate()

        # Seed two variants under one template (TC-SGS-014)
        attr = cls.env["product.attribute"].create({"name": "SGS-19 Size", "create_variant": "always"})
        val_s, val_l = cls.env["product.attribute.value"].create([
            {"name": "S", "attribute_id": attr.id},
            {"name": "L", "attribute_id": attr.id},
        ])
        tmpl = cls.env["product.template"].create({
            "name": "SGS-19 Thùng",
            "type": "consu",
            "is_storable": True,
            "attribute_line_ids": [Command.create({
                "attribute_id": attr.id,
                "value_ids": [Command.set([val_s.id, val_l.id])],
            })],
        })
        cls.var_1, cls.var_2 = tmpl.product_variant_ids.sorted("id")
        cls.var_1.default_code = "SKU-S19-VAR-S"
        cls.var_2.default_code = "SKU-S19-VAR-L"
        _apply_inv(cls.var_1, cls.wh_a.lot_stock_id, 10.0)
        _apply_inv(cls.var_2, cls.wh_a.lot_stock_id, 4.0)

    def test_tc_sgs_002_std_stock_20_5_15_with_sublocation_and_exclusions(self):
        from ..services.tool_registry import find_products, get_stock_summary

        found = find_products(self.staff_env, "SKU-S19-STD", correlation_id="s19-002-f")
        self.assertEqual(found["status"], "ok", found)
        self.assertEqual(found["correlation_id"], "s19-002-f")
        row, = found["data"]
        self.assertEqual(row["product_id"], self.sku_std.id)
        self.assertEqual(row["code"], "SKU-S19-STD")
        self.assertEqual(row["uom_id"], self.sku_std.uom_id.id)
        self.assertTrue(row["uom_name"])

        stock = get_stock_summary(self.staff_env, row["product_id"], self.wh_a.id, correlation_id="s19-002-s")
        self.assertEqual(stock["status"], "ok", stock)
        self.assertEqual(stock["correlation_id"], "s19-002-s")
        data = stock["data"]
        self.assertEqual(data["on_hand_qty"], 20.0)
        self.assertEqual(data["reserved_qty"], 5.0)
        self.assertEqual(data["unreserved_qty"], 15.0)
        self.assertEqual(data["uom_id"], self.sku_std.uom_id.id)
        self.assertTrue(data["scope_description"])
        self.assertTrue(data["observed_at"].endswith("Z"))

    def test_tc_sgs_003_duplicate_sku_returns_needs_input_choices(self):
        from ..services.tool_registry import find_products

        res = find_products(self.staff_env, "SKU-S19-DUP", correlation_id="s19-003")
        self.assertEqual(res["status"], "needs_input", res)
        self.assertEqual({r["code"] for r in res["data"]}, {"SKU-S19-DUP-01", "SKU-S19-DUP-02"})
        for item in res["data"]:
            self.assertEqual(set(item), {"product_id", "code", "name"})

    def test_tc_sgs_013_no_stock_0_0_0_vs_404_not_found(self):
        from ..services.tool_registry import find_products, get_stock_summary

        empty = get_stock_summary(self.staff_env, self.sku_no_stock.id, self.wh_a.id, correlation_id="s19-013-0")
        self.assertEqual(empty["status"], "ok", empty)
        self.assertEqual(
            [empty["data"][k] for k in ("on_hand_qty", "reserved_qty", "unreserved_qty")],
            [0, 0, 0],
        )

        missing = find_products(self.staff_env, "SKU-S19-404", correlation_id="s19-013-404")
        self.assertEqual(missing["status"], "needs_input", missing)
        self.assertIsNone(missing["data"])

    def test_tc_sgs_021_negative_stock_preserved(self):
        from ..services.tool_registry import get_stock_summary

        res = get_stock_summary(self.staff_env, self.sku_neg.id, self.wh_a.id, correlation_id="s19-021")
        self.assertEqual(res["status"], "ok", res)
        self.assertEqual(
            [res["data"][k] for k in ("on_hand_qty", "reserved_qty", "unreserved_qty")],
            [-2.0, 0.0, -2.0],
        )

    def test_tc_sgs_006_cross_warehouse_denied(self):
        from ..services.tool_registry import get_stock_summary

        denied = get_stock_summary(self.staff_env, self.sku_std.id, self.wh_b.id, correlation_id="s19-006")
        self.assertEqual(denied["status"], "error", denied)
        self.assertEqual(denied["error_code"], "ACCESS_DENIED")
        self.assertIsNone(denied["data"])

    def test_tc_sgs_014_015_variant_isolation_and_shared_company_product(self):
        from ..services.tool_registry import find_products, get_stock_summary

        v1_stock = get_stock_summary(self.staff_env, self.var_1.id, self.wh_a.id, correlation_id="s19-014")
        self.assertEqual(v1_stock["status"], "ok", v1_stock)
        self.assertEqual(v1_stock["data"]["on_hand_qty"], 10.0)

        shared_found = find_products(self.staff_env, "SKU-S19-SHARED", correlation_id="s19-015-f")
        self.assertEqual(shared_found["status"], "ok", shared_found)
        shared_stock = get_stock_summary(self.staff_env, self.sku_shared.id, self.wh_a.id, correlation_id="s19-015-s")
        self.assertEqual(shared_stock["status"], "ok", shared_stock)
        self.assertEqual(shared_stock["data"]["on_hand_qty"], 0)

    def test_demo_mvp_skus_end_to_end_when_seeded(self):
        from ..services.tool_registry import find_products, get_stock_summary

        wh_a = self.env.ref("sgs.warehouse_wh_a", raise_if_not_found=False)
        wh_b = self.env.ref("sgs.warehouse_wh_b", raise_if_not_found=False)
        sku_std = self.env.ref("sgs.product_sku_std_01", raise_if_not_found=False)
        sku_no = self.env.ref("sgs.product_sku_no_stock", raise_if_not_found=False)
        sku_neg = self.env.ref("sgs.product_sku_neg_stock", raise_if_not_found=False)
        if not (wh_a and wh_b and sku_std and sku_no and sku_neg):
            self.skipTest("MVP demo XML records not loaded in this database")

        demo_staff = new_test_user(
            self.env,
            login="sgs_qa_staff_a_demo_s19",
            groups="stock.group_stock_user,sgs.group_sgs_chat_user",
        )
        demo_staff.write({"allowed_warehouse_ids": [Command.set(wh_a.ids)]})
        env = self.env(user=demo_staff)

        std_res = get_stock_summary(env, sku_std.id, wh_a.id, correlation_id="s19-demo-std")
        self.assertEqual(
            [std_res["data"][k] for k in ("on_hand_qty", "reserved_qty", "unreserved_qty")],
            [20.0, 5.0, 15.0],
        )
        dup_res = find_products(env, "SKU-DUP", correlation_id="s19-demo-dup")
        self.assertEqual(dup_res["status"], "needs_input")
        self.assertEqual({r["code"] for r in dup_res["data"]}, {"SKU-DUP-01", "SKU-DUP-02"})

        no_res = get_stock_summary(env, sku_no.id, wh_a.id, correlation_id="s19-demo-no")
        self.assertEqual(
            [no_res["data"][k] for k in ("on_hand_qty", "reserved_qty", "unreserved_qty")],
            [0, 0, 0],
        )
        neg_res = get_stock_summary(env, sku_neg.id, wh_a.id, correlation_id="s19-demo-neg")
        self.assertEqual(
            [neg_res["data"][k] for k in ("on_hand_qty", "reserved_qty", "unreserved_qty")],
            [-2.0, 0.0, -2.0],
        )
        missing_res = find_products(env, "SKU-404", correlation_id="s19-demo-404")
        self.assertEqual(missing_res["status"], "needs_input")
        self.assertIsNone(missing_res["data"])

        denied_res = get_stock_summary(env, sku_std.id, wh_b.id, correlation_id="s19-demo-whb")
        self.assertEqual(denied_res["error_code"], "ACCESS_DENIED")

    def test_system_prompt_rules_and_zero_sudo(self):
        import inspect
        from ..services import inventory_service, tool_registry
        from ..services.prompts import build_system_prompt

        prompt = build_system_prompt({"WHA": 1})
        self.assertIn("Chỉ trả lời số tồn từ kết quả công cụ", prompt)
        self.assertIn("Không tự chọn khi trùng nhiều SKU", prompt)
        self.assertIn("Không xác nhận", prompt)
        self.assertIn("WHA", prompt)

        for module in (tool_registry, inventory_service):
            self.assertNotIn(".sudo(", inspect.getsource(module))
