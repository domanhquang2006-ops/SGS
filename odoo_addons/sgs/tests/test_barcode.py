from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase, tagged

from ..controllers.barcode import SgsBarcode
from ..services.barcode_service import open_document, scan_barcode


@tagged("post_install", "-at_install", "sgs_barcode")
class TestBarcode(TransactionCase):
    """TC-BAR-01..04: scans change native lines and never bypass stock rules."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.central = cls.env.ref("sgs.warehouse_wh_central")
        cls.hn = cls.env.ref("sgs.warehouse_wh_hn")
        cls.hcm = cls.env.ref("sgs.warehouse_wh_hcm")
        cls.unit = cls.env.ref("uom.product_uom_unit")
        cls.product = cls._product("SGS Scan", "00123")
        cls.other = cls._product("SGS Other", "00456")
        cls._stock(cls.product, 10)
        cls.staff = cls._user("warehouse", cls.hn)
        cls.other_staff = cls._user("warehouse", cls.hcm)
        cls.sales = cls._user("sales", cls.hn)
        cls.purchase = cls._user("purchase", cls.hn)
        cls.manager = cls._user("scm_manager", cls.central | cls.hn | cls.hcm)
        cls.limited = cls._user("scm_manager", cls.hcm)

    @classmethod
    def _product(cls, name, barcode, **values):
        return cls.env["product.product"].create({
            "name": name, "default_code": name.upper().replace(" ", "-"), "barcode": barcode,
            "type": "consu", "is_storable": True, "uom_id": cls.unit.id, **values,
        })

    @classmethod
    def _user(cls, role, warehouses):
        user = cls.env["res.users"].create({
            "login": f"sgs_scan_{role}_{warehouses[0].code}", "name": role,
            "group_ids": [Command.set(cls.env.ref("sgs.group_sgs_" + role).ids)],
            "allowed_warehouse_ids": [Command.set(warehouses.ids)],
        })
        return user.with_user(user)

    @classmethod
    def _stock(cls, product, qty, location=None):
        cls.env["stock.quant"].with_context(inventory_mode=True).create({
            "product_id": product.id, "location_id": (location or cls.hn.lot_stock_id).id,
            "inventory_quantity": qty,
        }).action_apply_inventory()

    def _picking(self, kind, qty, products=None, uom=None, confirm=True, **values):
        stock = self.hn.lot_stock_id
        source, destination = {
            "in": (self.env.ref("stock.stock_location_suppliers"), stock),
            "out": (stock, self.env.ref("stock.stock_location_customers")),
            "int": (stock, self.hcm.lot_stock_id),
        }[kind]
        place = {"location_id": source.id, "location_dest_id": destination.id}
        picking = self.env["stock.picking"].create({
            **place, **values, "picking_type_id": self.hn[kind + "_type_id"].id,
            "move_ids": [Command.create({
                **place, "product_id": product.id, "product_uom_qty": qty,
                "product_uom": (uom or product.uom_id).id,
            }) for product in products or self.product],
        })
        if confirm:
            picking.action_confirm()
            picking.action_assign()
        return picking

    def _call(self, action, *args, user=None, extra=None):
        return SgsBarcode()._response((user or self.staff).env, extra or {}, action, *args)

    def _open(self, reference, scope="picking", user=None):
        return self._call(open_document, scope, reference, user=user)

    def _scan(self, record, barcode="00123", scope="picking", user=None):
        return self._call(scan_barcode, scope, record.id, barcode, user=user)

    def _done(self, result):
        self.assertEqual(result["status"], "ok", result)
        return [line["done"] for line in result["data"]["lines"]]

    def _reserved(self, product=None):
        quants = self.env["stock.quant"].search([
            ("product_id", "=", (product or self.product).id),
            ("location_id", "child_of", self.hn.lot_stock_id.id),
        ])
        return sum(quants.mapped("reserved_quantity"))

    def test_outgoing_scan_to_demand(self):
        """TC-BAR-01/03: reserved goods start at zero and stop at demand."""
        picking = self._picking("out", 5)
        result = self._open(picking.name)
        self.assertEqual(result["data"], {
            "id": picking.id, "reference": picking.name, "warehouse": self.hn.name,
            "operation": "outgoing", "lines": [{
                "id": picking.move_ids.id, "sku": "SGS-SCAN", "name": "SGS Scan",
                "uom": self.unit.name, "done": 0, "demand": 5,
            }],
        })
        for count in range(1, 6):
            result = self._scan(picking)
            self.assertEqual(self._done(result), [count])
            self.assertEqual(result["data"]["line_id"], picking.move_ids.id)
            self.assertEqual(self._reserved(), 5)
            self.assertEqual(picking.state, "assigned")
        self.assertEqual(self._scan(picking)["error_code"], "EXCEEDS_DEMAND")
        self.assertEqual(self._done(self._open(picking.name)), [5])
        picking.with_user(self.staff).button_validate()
        self.assertEqual(picking.state, "done")

    def test_incoming_partial_receipt(self):
        """A supplier line keeps its state although it reserves no stock."""
        picking = self._picking("in", 3)
        self.assertEqual(self._done(self._scan(picking)), [1])
        self.assertEqual(self._done(self._scan(picking)), [2])
        self.assertEqual(picking.state, "assigned")
        action = picking.with_user(self.staff).button_validate()
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")

    def test_two_stage_transfer(self):
        """TC-SGS-022: scan both pickings through Transit."""
        self._stock(self.other, 4, self.central.lot_stock_id)
        route = self.hn.resupply_route_ids.filtered(lambda r: r.supplier_wh_id == self.central)
        self.env["product.replenish"].with_context(default_product_id=self.other.id).create({
            "warehouse_id": self.hn.id, "route_id": route.id, "quantity": 2,
        }).launch_replenishment()
        moves = self.env["stock.move"].search([("product_id", "=", self.other.id), ("state", "!=", "done")])
        first = moves.filtered(lambda m: m.location_id == self.central.lot_stock_id).picking_id
        second = moves.picking_id - first
        for picking in (first, second):
            picking.action_assign()
            for count in (1, 2):
                result = self._scan(picking, "00456", user=self.manager)
                self.assertEqual(self._done(result), [count])
            picking.with_user(self.manager).button_validate()
            self.assertEqual(picking.state, "done")

    def test_rejected_scans_keep_progress(self):
        """TC-BAR-02: every rejection leaves the recorded quantity unchanged."""
        lot = self._product("SGS Lot", "00789", tracking="lot")
        picking = self._picking("out", 2, self.product | lot)
        self._scan(picking)
        for barcode, code in (
            ("123", "BARCODE_NOT_FOUND"), ("00456", "WRONG_SKU"), ("00789", "UNSUPPORTED_SCOPE"),
            ("", "INVALID_INPUT"), ("x" * 129, "INVALID_INPUT"), (123, "INVALID_INPUT"),
            (None, "INVALID_INPUT"),
        ):
            with self.subTest(barcode=barcode):
                result = self._scan(picking, barcode)
                self.assertEqual((result["error_code"], result["data"]), (code, None))
        self.assertEqual(self._done(self._open(picking.name)), [1, 0])
        for args in (("other", picking.name), ("picking", None), ("picking", 5)):
            self.assertEqual(self._call(open_document, *args)["error_code"], "INVALID_INPUT")
        for bad in (True, "1", 0, 2147483648):
            self.assertEqual(
                self._call(scan_barcode, "picking", bad, "00123")["error_code"], "INVALID_INPUT")
        result = self._call(open_document, "picking", picking.name, extra={"limit": 1})
        self.assertEqual(result["error_code"], "INVALID_INPUT")
        self.assertRegex(result["correlation_id"], r"^[0-9a-f]{32}$")
        self.assertEqual(self._open("SGS/NONE")["error_code"], "NOT_FOUND")

    def test_closed_or_short_picking(self):
        """BR-03: scanning never takes goods beyond the reservation."""
        draft = self._picking("out", 1, confirm=False)
        self.assertEqual(self._scan(draft)["error_code"], "BUSINESS_CONDITION_CHANGED")
        draft.action_cancel()
        self.assertEqual(self._open(draft.name)["error_code"], "BUSINESS_CONDITION_CHANGED")
        self._stock(self.other, 1)
        picking = self._picking("out", 3, self.other)
        self.assertEqual(self._done(self._scan(picking, "00456")), [1])
        self.assertEqual(self._scan(picking, "00456")["error_code"], "BUSINESS_CONDITION_CHANGED")
        self.assertEqual(self._reserved(self.other), 1)

    def test_other_unit(self):
        """One scan is one base unit, even when the picking uses dozens."""
        self._stock(self.other, 12)
        picking = self._picking("out", 1, self.other, uom=self.env.ref("uom.product_uom_dozen"))
        line = self._open(picking.name)["data"]["lines"][0]
        self.assertEqual((line["uom"], line["done"], line["demand"]), (self.unit.name, 0, 12))
        for count in range(1, 13):
            self.assertEqual(self._done(self._scan(picking, "00456")), [count])
        self.assertEqual(self._scan(picking, "00456")["error_code"], "EXCEEDS_DEMAND")
        self.assertEqual(picking.move_ids.quantity, 1)
        self.assertEqual(self._reserved(self.other), 12)

    def test_partial_sale_creates_backorder(self):
        """TC-SGS-006: deliver the scanned units and keep the rest."""
        order = self.env["sale.order"].create({
            "partner_id": self.env["res.partner"].create({"name": "SGS Scan Customer"}).id,
            "warehouse_id": self.hn.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 5})],
        })
        order.action_confirm()
        picking = order.picking_ids
        for _count in range(3):
            self._scan(picking)
        action = picking.with_user(self.staff).button_validate()
        self.assertEqual(action["res_model"], "stock.backorder.confirmation")
        self.env[action["res_model"]].with_user(self.staff).with_context(**action["context"]).create({}).process()
        self.assertEqual(order.order_line.qty_delivered, 3)
        self.assertEqual((order.picking_ids - picking).move_ids.product_uom_qty, 2)

    def test_sgs_transfer_needs_every_unit(self):
        """SGS transfers stay all-or-nothing, but still work without a scanner."""
        self._stock(self.other, 5)
        picking = self._picking("int", 5, self.product | self.other, move_type="one", sgs_wait_full=True)
        transfer = picking.with_user(self.manager)
        for barcode, count in (("00123", 3), ("00123", 2), ("00456", 4)):
            for _count in range(count):
                self._done(self._scan(picking, barcode, user=self.manager))
            with self.assertRaises(UserError), self.env.cr.savepoint():
                transfer.button_validate()
        self._done(self._scan(picking, "00456", user=self.manager))
        transfer.button_validate()
        self.assertEqual(picking.state, "done")
        unscanned = self._picking("int", 5, move_type="one", sgs_wait_full=True)
        unscanned.with_user(self.manager).button_validate()
        self.assertEqual(unscanned.state, "done")

    def test_inventory_count_needs_approval(self):
        """TC-BAR-04 / BR-05: staff count goods, the SCM manager applies them."""
        shelf = self.env["stock.location"].create({
            "name": "SGS Shelf", "usage": "internal", "location_id": self.hn.lot_stock_id.id,
            "barcode": "SGS-SHELF-1",
        })
        self._stock(self.product, 2, shelf)
        result = self._open("SGS-SHELF-1", "inventory")
        self.assertEqual(self._done(result), [0])
        self.assertEqual((result["data"]["reference"], result["data"]["operation"]), ("SGS-SHELF-1", "inventory"))
        self.assertIsNone(result["data"]["lines"][0]["demand"])
        self.assertEqual(self._done(self._scan(shelf, scope="inventory")), [1])
        result = self._scan(shelf, "00456", "inventory")
        self.assertEqual(self._done(result), [1, 1])
        self.assertEqual(result["data"]["line_id"], result["data"]["lines"][1]["id"])

        quants = self.env["stock.quant"].search([("location_id", "=", shelf.id)], order="id")
        self.assertEqual(quants.mapped("quantity"), [2, 0])
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            quants.with_user(self.staff).action_apply_inventory()
        quants.sgs_adjustment_reason = "Kiểm kê bằng máy quét"
        quants.with_user(self.manager).action_apply_inventory()
        self.assertEqual(quants.mapped("quantity"), [1, 1])
        self.assertEqual(self._done(self._open("SGS-SHELF-1", "inventory")), [0, 0])

        shelf.barcode = False
        self.assertEqual(self._done(self._open(shelf.complete_name, "inventory")), [0, 0])

    def test_role_and_warehouse_scope(self):
        """NFR-03: direct calls follow the same scope as the menu."""
        picking = self._picking("out", 1)
        location = self.hn.lot_stock_id
        for user, codes in (
            (self.sales, {"ACCESS_DENIED"}), (self.purchase, {"ACCESS_DENIED"}),
            (self.limited, {"ACCESS_DENIED"}), (self.other_staff, {"ACCESS_DENIED", "NOT_FOUND"}),
        ):
            with self.subTest(user=user.login):
                for result in (
                    self._open(picking.name, user=user), self._scan(picking, user=user),
                    self._open(location.barcode or location.complete_name, "inventory", user),
                    self._scan(location, scope="inventory", user=user),
                ):
                    self.assertIn(result["error_code"], codes)
                    self.assertIsNone(result["data"])
        self.assertEqual(self._done(self._open(picking.name)), [0])
