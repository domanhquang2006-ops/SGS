from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install", "sgs_sales")
class TestSalesStock(TransactionCase):
    """TC-SAL-01..03: reservations and physical deliveries on a real SO."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hn = cls.env.ref("sgs.warehouse_wh_hn")
        cls.hcm = cls.env.ref("sgs.warehouse_wh_hcm")
        cls.customer = cls.env["res.partner"].create({"name": "SGS Retail"})
        cls.product = cls.env["product.product"].create({
            "name": "SGS Sales", "type": "consu", "is_storable": True,
        })
        cls._receive(cls.hn, 10)
        cls._receive(cls.hcm, 3)

    @classmethod
    def _receive(cls, wh, qty):
        origin = cls.env.ref("stock.stock_location_suppliers")
        values = {"location_id": origin.id, "location_dest_id": wh.lot_stock_id.id}
        receipt = cls.env["stock.picking"].create({
            **values, "picking_type_id": wh.in_type_id.id,
            "move_ids": [Command.create({
                **values, "product_id": cls.product.id, "product_uom_qty": qty,
                "product_uom": cls.product.uom_id.id,
            })],
        })
        receipt.action_confirm()
        receipt.move_ids.write({"quantity": qty, "picked": True})
        receipt.button_validate()

    def _order(self, qty, wh=None):
        return self.env["sale.order"].create({
            "partner_id": self.customer.id, "warehouse_id": (wh or self.hn).id,
            "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": qty})],
        })

    def _assert_totals(self, order, actual, reserved):
        line = order.order_line
        self.assertEqual((line.sgs_on_hand, line.sgs_reserved, line.sgs_available),
                         (actual, reserved, actual - reserved))

    def test_select_reserve_and_cancel(self):
        """TC-SAL-01/03: warehouse switch, reservation and release."""
        order = self._order(3)
        self._assert_totals(order, 10, 0)
        order.warehouse_id = self.hcm
        self._assert_totals(order, 3, 0)
        order.action_confirm()
        self.assertEqual(order.picking_ids.location_id, self.hcm.lot_stock_id)
        self.assertEqual(order.picking_ids.state, "assigned")
        self._assert_totals(order, 3, 3)
        self._assert_totals(self._order(1), 10, 0)
        order._action_cancel()
        self._assert_totals(order, 3, 0)

    def test_partial_backorder_then_receipt(self):
        """TC-SAL-02: deliver 10 now, receive and deliver the remaining 5."""
        order = self._order(15)
        order.action_confirm()
        picking = order.picking_ids
        self.assertEqual(picking.move_ids.quantity, 10)
        self._assert_totals(order, 10, 10)
        picking.move_ids.picked = True
        action = picking.button_validate()
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")
        self.env[action["res_model"]].with_context(**action["context"]).create({}).process()
        remainder = order.picking_ids - picking
        self.assertEqual(remainder.backorder_id, picking)
        self.assertEqual(remainder.move_ids.product_uom_qty, 5)
        self.assertEqual(remainder.move_ids.quantity, 0)
        self._assert_totals(order, 0, 0)
        self._receive(self.hn, 5)
        remainder.action_assign()
        self.assertEqual(remainder.state, "assigned")
        remainder.button_validate()
        self.assertEqual(remainder.state, "done")
        self.assertEqual(order.order_line.qty_delivered, 15)
        self._assert_totals(order, 0, 0)

    def test_overdraw_and_other_reservations(self):
        """Do not borrow stock held by another order, even on forced validation."""
        first = self._order(7)
        first.action_confirm()
        second = self._order(6)
        second.action_confirm()
        self.assertEqual(second.picking_ids.move_ids.quantity, 3)
        with self.assertRaisesRegex(UserError, "chưa đủ hàng"), self.env.cr.savepoint():
            second.picking_ids.move_ids.write({"quantity": 6, "picked": True})
            second.picking_ids.with_context(skip_backorder=True).button_validate()
        self._assert_totals(first, 10, 10)
        first.picking_ids.button_validate()
        self._assert_totals(second, 3, 3)
        self.assertEqual(first.picking_ids.state, "done")

    def test_zero_stock_and_invalid_input(self):
        """Invalid demand must not create delivery. No stock waits for receipt."""
        for qty in (0, -1):
            with self.assertRaises(ValidationError), self.env.cr.savepoint():
                self._order(qty).action_confirm()
        first = self._order(10)
        first.action_confirm()
        second = self._order(1)
        second.action_confirm()
        self.assertEqual(second.picking_ids.state, "confirmed")
        with self.assertRaises(UserError), self.env.cr.savepoint():
            second.picking_ids.button_validate()
        first._action_cancel()
        second.picking_ids.action_assign()
        second.picking_ids.button_validate()
        self._assert_totals(second, 9, 0)

    def test_sale_view(self):
        """Expose on-hand, reserved and available in the quotation form."""
        arch = self.env["sale.order"].get_view(view_type="form")["arch"]
        for name in ("warehouse_id", "sgs_on_hand", "sgs_reserved", "sgs_available"):
            self.assertIn(f'name="{name}"', arch)
