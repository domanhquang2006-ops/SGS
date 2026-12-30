from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase, tagged

from ..services.inventory_service import warehouse_totals
from ..controllers.dashboard import SgsDashboard


@tagged("post_install", "-at_install", "sgs_roles")
class TestRoleAccess(TransactionCase):
    """FR-AUTH-003: exercise real role users rather than administrator menus."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.wh = cls.env.ref("sgs.warehouse_wh_central")
        cls.other = cls.env.ref("sgs.warehouse_wh_hn")
        cls.product = cls.env["product.product"].create({
            "name": "Role test", "default_code": "SKU-ROLE", "is_storable": True,
            "type": "consu", "standard_price": 123,
        })
        cls.vendor = cls.env["res.partner"].create({"name": "SGS Supplier"})
        cls.seller = cls.env["product.supplierinfo"].create({
            "partner_id": cls.vendor.id, "product_tmpl_id": cls.product.product_tmpl_id.id,
            "price": 125,
        })
        for role in ("warehouse", "sales", "purchase", "scm_manager", "admin"):
            user = cls.env["res.users"].create({
                "login": "sgs_role_" + role, "name": role,
                "group_ids": [Command.set([cls.env.ref("sgs.group_sgs_" + role).id,
                                           cls.env.ref("base.group_allow_export").id])],
                "allowed_warehouse_ids": [Command.set([cls.wh.id])],
            })
            setattr(cls, role, user.with_user(user))

    def test_role_matrix(self):
        """Only SCM approves by default, only Admin assigns roles."""
        for role in (self.warehouse, self.sales, self.purchase, self.scm_manager, self.admin):
            with self.subTest(user=role.name):
                self.assertEqual(role.has_group("base.group_erp_manager"), role == self.admin)
                self.assertEqual(role.has_group("sgs.group_sgs_transfer_approver"), role == self.scm_manager)
                self.assertEqual(role.has_group("sgs.group_sgs_cost_viewer"), role in (self.purchase, self.scm_manager))
                for model, excluded in [("sale.order", (self.warehouse, self.purchase)),
                                        ("purchase.order", (self.warehouse, self.sales)),
                                        ("stock.picking", (self.purchase, self.sales))]:
                    self.assertEqual(role.env[model].has_access("create"), role not in excluded, model)
        with self.assertRaises(ValidationError):
            self.sales.with_env(self.env).write({
                "group_ids": [Command.link(self.env.ref("sgs.group_sgs_warehouse").id)],
            })

    def test_cost_denied(self):
        """Block UI metadata, explicit reads, RPC-style context, export and aggregates."""
        for role in (self.warehouse, self.sales):
            product = self.product.with_user(role).with_context(sgs_valuing=True)
            for record, field in [(product, "standard_price"), (product.product_tmpl_id, "standard_price"),
                                  (product, "total_value"), (product, "avg_cost"), (self.seller.with_user(role), "price")]:
                self.assertNotIn(field, record.fields_get([field]))
                with self.assertRaises(AccessError):
                    record.read([field])
            with self.assertRaises(AccessError):
                product.export_data(["standard_price"])
            with self.assertRaises(AccessError):
                role.env["stock.quant"]._read_group([], aggregates=["value:sum"])
            with self.assertRaises(AccessError):
                product.search([("standard_price", ">", 0)])
            with self.assertRaises(AccessError):
                role.env["stock.quant"].action_apply_inventory()
            self.assertNotIn('name="standard_price"', product.get_view(view_type="form")["arch"])
            self.assertNotIn('name="standard_price_uom"', product.product_tmpl_id.get_view(view_type="form")["arch"])
        for role in (self.purchase, self.scm_manager):
            self.assertEqual(self.product.with_user(role).standard_price, 123)

    def test_warehouse_and_dashboard(self):
        """Assignment changes must invalidate previously cached record rules."""
        for role in (self.warehouse, self.purchase):
            self.assertEqual(role.env["stock.warehouse"].search([]), self.wh)
            with self.assertRaises(AccessError):
                self.other.lot_stock_id.with_user(role).read(["name"])
            with self.assertRaises(AccessError):
                warehouse_totals(role.env, self.other.id, self.product)
            self.assertEqual(warehouse_totals(role.env, self.wh.id, self.product), {})
            self.assertEqual(SgsDashboard()._response(role.env, {})["status"], "ok")
        foreign = self.env["res.company"].create({"name": "SGS Other Company"})
        foreign_wh = self.env["stock.warehouse"].search([("company_id", "=", foreign.id)], limit=1)
        self.assertTrue(foreign_wh)
        with self.assertRaises(AccessError):
            warehouse_totals(self.sales.env, foreign_wh.id, self.product)
        self.assertIn(self.other, self.sales._sgs_visible_warehouses())
        self.assertEqual(warehouse_totals(self.sales.env, self.other.id, self.product), {})
        self.warehouse.with_env(self.env).write({"allowed_warehouse_ids": [Command.set([self.other.id])]})
        self.assertEqual(self.warehouse.env["stock.warehouse"].search([]), self.other)

    def test_purchase_receipt_and_delivery(self):
        """Purchase confirms, warehouse receives and ships without viewing cost."""
        po = self.purchase.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_qty": 4})],
        })
        po.button_confirm()
        receipt = po.picking_ids.with_user(self.warehouse)
        with self.assertRaises(AccessError):
            po.picking_ids.button_validate()
        with self.assertRaises(AccessError):
            po.order_line.with_user(self.warehouse).read(["price_unit"])
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            receipt.write({"location_dest_id": self.other.lot_stock_id.id})
        receipt.move_ids.quantity = 4
        receipt.button_validate()
        self.assertEqual(receipt.state, "done")
        with self.assertRaises(AccessError):
            receipt.move_ids.read(["value"])
        self.assertEqual(warehouse_totals(self.warehouse.env, self.wh.id, self.product)[self.product.id], [4, 0])
        order = self.sales.env["sale.order"].create({
            "warehouse_id": self.wh.id, "partner_id": self.vendor.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 2})],
        })
        order.action_confirm()
        delivery = order.picking_ids
        with self.assertRaises(AccessError):
            delivery.button_validate()
        with self.assertRaises(AccessError):
            delivery.move_ids.write({"quantity": 1})
        delivery.with_user(self.warehouse).button_validate()
        self.assertEqual(delivery.state, "done")
        second = order.copy()
        second.action_confirm()
        second._action_cancel()
        self.assertEqual(second.picking_ids.state, "cancel")
        self.assertEqual(warehouse_totals(self.sales.env, self.wh.id, self.product)[self.product.id], [2, 0])
        with self.assertRaises(AccessError):
            delivery.move_ids.with_user(self.warehouse).read(["value"])
