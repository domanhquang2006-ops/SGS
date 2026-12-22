from odoo import Command
from odoo.tests.common import TransactionCase, new_test_user

from ..controllers.dashboard import SgsDashboard


class TestSgsDashboard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.controller = SgsDashboard()
        cls.wh = cls.env["stock.warehouse"].create({
            "name": "SGS Report A", "code": "SGRA",
        })
        cls.actor = new_test_user(
            cls.env, login="sgs_reporter",
            groups="stock.group_stock_user,sgs.group_sgs_chat_user",
        )
        cls.actor.write({"allowed_warehouse_ids": [Command.set(cls.wh.ids)]})
        cls.product = cls.env["product.product"].create({
            "name": "SGS Dashboard test", "default_code": "SKU-SGS-REPORT",
            "type": "consu", "is_storable": True, "tracking": "none",
            "uom_id": cls.env.ref("uom.product_uom_unit").id,
        })

    def response(self, **params):
        actor = self.actor.with_user(self.actor).with_context(allowed_company_ids=[self.env.company.id])
        return self.controller._response(actor.env, params)

    def test_one_dashboard(self):
        action = self.env.ref("sgs.action_dashboard")
        self.assertEqual(self.env.ref("sgs.menu_dashboard").action, action)
        self.assertEqual(self.env["ir.actions.client"].search([("tag", "=", "sgs.dashboard")]), action)

    def test_warehouse_scope_and_contract(self):
        result = self.response()
        self.assertEqual(set(result), {"status", "data", "error_code", "message", "correlation_id"})
        self.assertEqual(result["status"], "ok")
        self.assertRegex(result["correlation_id"], r"^[0-9a-f]{32}$")
        data = result["data"]
        self.assertEqual([w["id"] for w in data["warehouses"]], self.wh.ids)
        products = {p["id"]: p for p in data["products"]}
        self.assertEqual(products[self.product.id]["stock"], {})
        for item in products.values():
            self.assertLessEqual(set(item["stock"]), {str(self.wh.id)})

    def test_extra_params_rejected(self):
        result = self.response(warehouse_id=self.wh.id)
        self.assertEqual(result["error_code"], "INVALID_INPUT")
        self.assertIsNone(result["data"])

    def test_revoked_scope(self):
        self.actor.write({"allowed_warehouse_ids": [Command.clear()]})
        self.assertEqual(self.response()["data"], {"warehouses": [], "products": []})

    def test_missing_role(self):
        user = new_test_user(self.env, login="sgs_no_role", groups="stock.group_stock_user")
        result = self.controller._response(user.with_user(user).env, {})
        self.assertEqual(result["error_code"], "ACCESS_DENIED")
        self.assertIsNone(result["data"])

    def test_summary_identifiers_are_opt_in(self):
        old = self.response()["data"]
        self.assertEqual(set(old["warehouses"][0]), {"id", "name"})
        self.assertEqual(set(old["products"][0]), {"id", "sku", "name", "stock"})
        new = self.response(include_identifiers=True)["data"]
        self.assertEqual(new["warehouses"][0]["code"], "SGRA")
        self.assertIn("barcode", new["products"][0])
        self.assertEqual(self.response(include_identifiers=1)["error_code"], "INVALID_INPUT")
