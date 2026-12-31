from datetime import timedelta

from lxml import etree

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

    def _confirmed_po(self, qty=5):
        po = self.purchase.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_qty": qty})],
        })
        po.button_confirm()
        return po

    def test_confirmed_po_quantity(self):
        """QA #78: changing a confirmed order must reuse the outstanding receipt."""
        po = self._confirmed_po()
        receipt = po.picking_ids
        receipt.ensure_one()
        for qty in (8, 8, 3, 8):
            po.write({"order_line": [Command.update(po.order_line.id, {"product_qty": qty})]})
            self.assertEqual(po.picking_ids, receipt)
            moves = receipt.move_ids.filtered(lambda m: m.state not in ("cancel", "done"))
            self.assertEqual(sum(moves.mapped("product_uom_qty")), qty)
            self.assertEqual(po.order_line.qty_received, 0)
        with self.assertRaises(AccessError):
            receipt.move_ids.with_context(sgs_from_order=True).write({"quantity": 1})
        with self.assertRaises(AccessError):
            receipt.button_validate()
        receipt.with_user(self.warehouse).button_validate()
        self.assertEqual(po.order_line.qty_received, 8)
        self.assertEqual(warehouse_totals(self.warehouse.env, self.wh.id, self.product)[self.product.id], [8, 0])

    def test_confirmed_po_line_sync(self):
        """A buyer can reschedule, reprice, add a line and cancel through the PO."""
        po = self._confirmed_po()
        line = po.order_line
        planned = line.date_planned + timedelta(days=2)
        line.write({"date_planned": planned})
        self.assertEqual(line.move_ids.date_deadline, planned)
        line.write({"price_unit": 200, "discount": 10})
        self.assertEqual(line.move_ids.price_unit, line._get_stock_move_price_unit())
        po.write({"order_line": [Command.create({"product_id": self.product.id, "product_qty": 2})]})
        self.assertEqual(len(po.picking_ids), 1)
        self.assertEqual(sum(po.picking_ids.move_ids.mapped("product_uom_qty")), 7)
        po.button_cancel()
        self.assertEqual(po.picking_ids.state, "cancel")

    def test_po_web_save_reprices_at_vendor_quantity_break(self):
        """A confirmed line save carries the price and its technical fields together."""
        seller = self.seller.copy({"min_qty": 5, "price": 80000})
        self.seller.price = 100000
        po = self._confirmed_po(4)
        line = po.order_line
        receipt = po.picking_ids
        self.assertEqual(line.price_unit, 100000)
        po.web_save({"order_line": [Command.update(line.id, {
            "product_qty": 5,
            "price_unit": 80000,
            "technical_price_unit": 80000,
            "selected_seller_id": seller.id,
        })]}, {"order_line": {"fields": {"product_qty": {}, "price_unit": {}}}})
        self.assertEqual(po.picking_ids, receipt)
        self.assertEqual(line.product_qty, 5)
        self.assertEqual(line.price_unit, 80000)
        self.assertEqual(line.selected_seller_id.id, seller.id)
        self.assertEqual(receipt.move_ids.product_uom_qty, 5)
        self.assertEqual(receipt.move_ids.price_unit, line._get_stock_move_price_unit())

    def test_po_web_save_after_partial_receipt(self):
        """Increasing demand on a partially received PO updates its existing backorder."""
        po = self._confirmed_po(4)
        line = po.order_line
        receipt = po.picking_ids.with_user(self.warehouse)
        receipt.move_ids.quantity = 2
        receipt.move_ids.picked = True
        action = receipt.button_validate()
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")
        receipt.env[action["res_model"]].with_context(action["context"]).create({}).process()
        backorder = po.picking_ids - receipt.with_user(self.purchase)
        self.assertEqual(receipt.state, "done")
        self.assertEqual(line.qty_received, 2)
        self.assertEqual(backorder.move_ids.product_uom_qty, 2)
        received_move = receipt.move_ids.with_user(self.purchase)
        before = received_move.value
        for qty in (6, 6):
            po.web_save({"order_line": [Command.update(line.id, {"product_qty": qty})]}, {})
            self.assertEqual(len(po.picking_ids), 2)
            self.assertEqual(line.product_qty, 6)
            self.assertEqual(line.qty_received, 2)
            self.assertEqual(receipt.move_ids, received_move)
            self.assertEqual(received_move.quantity, 2)
            self.assertEqual(received_move.value, before)
            self.assertEqual(sum(backorder.move_ids.mapped("product_uom_qty")), 4)
            self.assertEqual(warehouse_totals(self.warehouse.env, self.wh.id, self.product)[self.product.id], [2, 0])
        backorder.with_user(self.warehouse).button_validate()
        self.assertEqual(line.qty_received, 6)
        self.assertEqual(warehouse_totals(self.warehouse.env, self.wh.id, self.product)[self.product.id], [6, 0])

    def test_po_cannot_edit_stock_directly(self):
        """Nested move commands must never inherit the private order scope."""
        line = self._confirmed_po().order_line
        move = line.move_ids
        for vals in ({"quantity": 1}, {"price_unit": 99}, {"value": 99}):
            with self.subTest(vals=vals):
                with self.assertRaises(AccessError), self.env.cr.savepoint():
                    line.write({"product_qty": 8, "price_unit": 120,
                                "move_ids": [Command.update(move.id, vals)]})
                self.assertEqual(line.product_qty, 5)
        with self.assertRaises(AccessError):
            move.write({"price_unit": 100})

    def test_picking_form_lot_access(self):
        """Opening a receipt or delivery must not request inaccessible serials."""
        for role in (self.purchase, self.sales, self.warehouse):
            role.with_env(self.env).write({
                "group_ids": [Command.link(self.env.ref("stock.group_production_lot").id)],
            })
        receipt = self._confirmed_po().picking_ids
        so = self.sales.env["sale.order"].create({
            "warehouse_id": self.wh.id, "partner_id": self.vendor.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 2})],
        })
        so.action_confirm()
        for picking in (receipt, so.picking_ids):
            with self.subTest(model=picking.picking_type_code):
                form = etree.fromstring(picking.get_view(view_type="form")["arch"])
                columns = form.xpath("//field[@name='move_ids']/list/field/@name")
                self.assertIn("product_id", columns)
                self.assertNotIn("lot_ids", columns)
                self.assertFalse(picking.env["stock.lot"].has_access("read"))
                spec = {name: {} for name in form.xpath("//field[not(ancestor::field)]/@name")}
                spec["move_ids"] = {"fields": {name: {} for name in columns}}
                data = picking.web_read(spec)
                self.assertEqual(data[0]["move_ids"][0]["product_id"], self.product.id)
                self.assertFalse(picking.has_access("write"))
                with self.assertRaises(AccessError):
                    picking.button_validate()
                operational = picking.with_user(self.warehouse)
                self.assertIn('name="lot_ids"', operational.get_view(view_type="form")["arch"])
                self.assertEqual(operational.move_ids.read(["lot_ids"])[0]["lot_ids"], [])

    def test_tracked_receipt(self):
        """Receiving staff can still record a lot after the buyer changes demand."""
        self.product.tracking = "lot"
        po = self._confirmed_po()
        po.order_line.product_qty = 8
        receipt = po.picking_ids.with_user(self.warehouse)
        receipt.move_ids.move_line_ids.lot_name = "LOT-QA78"
        receipt.button_validate()
        self.assertEqual(receipt.state, "done")
        self.assertEqual(receipt.move_ids.lot_ids.name, "LOT-QA78")
        self.assertEqual(po.order_line.qty_received, 8)
        with self.assertRaises(AccessError):
            po.picking_ids.move_ids.read(["lot_ids"])

    def test_purchase_receipt_and_delivery(self):
        """Purchase confirms, warehouse receives and ships without viewing cost."""
        po = self._confirmed_po(4)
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
