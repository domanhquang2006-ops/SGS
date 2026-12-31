from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase, tagged

from ..services.valuation_service import reconcile_valuation


@tagged("post_install", "-at_install", "sgs", "sgs_inventory_adj")
class TestSgsInventoryAdjustment(TransactionCase):
    """Tests for SGS-30 (FR-VAL-002 / BR-05): SCM Manager-only Apply, mandatory reason & FIFO/AVCO reconciliation."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref("base.main_company")
        cls.wh_central = cls.env.ref("sgs.warehouse_wh_central")
        cls.cat_fifo = cls.env.ref("sgs.product_category_sgs_fifo")
        cls.cat_avco = cls.env.ref("sgs.product_category_sgs_avco")
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.vendor = cls.env["res.partner"].create({
            "name": "SGS-30 Adjustment Vendor",
            "supplier_rank": 1,
        })

        for role in ("warehouse", "sales", "purchase", "scm_manager", "admin"):
            user = cls.env["res.users"].create({
                "name": f"SGS30 {role}",
                "login": f"sgs30_{role}",
                "company_id": cls.company.id,
                "company_ids": [Command.set([cls.company.id])],
                "group_ids": [Command.set([cls.env.ref(f"sgs.group_sgs_{role}").id])],
                "allowed_warehouse_ids": [Command.set([cls.wh_central.id])],
            })
            setattr(cls, role, user.with_user(user))

        cls.legacy_stock_user = cls.env["res.users"].create({
            "name": "SGS30 legacy stock user",
            "login": "sgs30_legacy_stock",
            "company_id": cls.company.id,
            "company_ids": [Command.set([cls.company.id])],
            "group_ids": [Command.set([
                cls.env.ref("base.group_user").id,
                cls.env.ref("stock.group_stock_user").id,
                cls.env.ref("sgs.group_sgs_chat_user").id,
            ])],
            "allowed_warehouse_ids": [Command.set([cls.wh_central.id])],
        })

    def _make_product_with_two_lots(self, code, name, category):
        prod = self.env["product.product"].create({
            "name": name,
            "default_code": code,
            "type": "consu",
            "is_storable": True,
            "uom_id": self.uom_unit.id,
            "categ_id": category.id,
            "company_id": self.company.id,
        })
        for qty, price in ((10.0, 100000.0), (10.0, 120000.0)):
            po = self.env["purchase.order"].create({
                "partner_id": self.vendor.id,
                "company_id": self.company.id,
                "picking_type_id": self.wh_central.in_type_id.id,
                "order_line": [Command.create({
                    "product_id": prod.id,
                    "product_qty": qty,
                    "product_uom_id": self.uom_unit.id,
                    "price_unit": price,
                })],
            })
            po.button_confirm()
            picking = po.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))[:1]
            picking.move_ids.write({"quantity": qty, "picked": True})
            picking.button_validate()
            self.assertEqual(picking.state, "done")
        quant = self.env["stock.quant"].search([
            ("product_id", "=", prod.id),
            ("location_id", "=", self.wh_central.lot_stock_id.id),
            ("owner_id", "=", False),
        ], limit=1)
        self.assertTrue(quant)
        return prod, quant

    def test_warehouse_staff_can_count_but_cannot_apply_and_ui_hides_apply(self):
        """FR-VAL-002 / BR-05: Warehouse staff enters count & reason, but all Apply entrypoints & UI buttons are blocked."""
        _prod, quant = self._make_product_with_two_lots("SKU-ADJ-WH", "SGS-30 WH Probe", self.cat_fifo)
        wh_quant = quant.with_user(self.warehouse).with_context(inventory_mode=True)

        wh_quant.write({
            "inventory_quantity": 18.0,
            "sgs_adjustment_reason": "Vỡ 2 thùng khi kiểm đếm",
        })
        self.assertEqual(wh_quant.inventory_quantity, 18.0)
        self.assertEqual(wh_quant.sgs_adjustment_reason, "Vỡ 2 thùng khi kiểm đếm")

        with self.assertRaises(AccessError):
            wh_quant.action_apply_inventory()
        with self.assertRaises(AccessError):
            wh_quant.with_context(active_domain=[("id", "=", quant.id)]).action_apply_all()
        with self.assertRaises(AccessError):
            wh_quant.write({"inventory_quantity_auto_apply": 18.0})
        wizard = self.warehouse.env["stock.inventory.adjustment.name"].create({
            "quant_ids": [Command.set([quant.id])],
            "inventory_adjustment_name": "Nhân viên tự duyệt",
        })
        with self.assertRaises(AccessError):
            wizard.action_apply()

        quant.invalidate_recordset(["quantity"])
        self.assertEqual(quant.quantity, 20.0)

        view_id = self.env.ref("stock.view_stock_quant_tree_inventory_editable").id
        wh_arch = self.warehouse.env["stock.quant"].get_view(view_id=view_id, view_type="list")["arch"]
        self.assertIn('name="sgs_adjustment_reason"', wh_arch)
        self.assertNotIn('name="action_apply_inventory"', wh_arch)
        self.assertNotIn('name="action_apply_all"', wh_arch)
        self.assertNotIn('name="stock.action_stock_inventory_adjustement_name"', wh_arch)

    def test_non_scm_roles_blocked_from_applying_inventory(self):
        """BR-05: Sales, Purchase, Admin (without SCM Manager), and legacy stock user cannot approve Apply."""
        _prod, quant = self._make_product_with_two_lots("SKU-ADJ-ROLE", "SGS-30 Role Probe", self.cat_avco)
        quant.with_context(inventory_mode=True).write({
            "inventory_quantity": 19.0,
            "sgs_adjustment_reason": "Thiếu 1 đơn vị",
        })

        for user in (self.sales, self.purchase, self.admin, self.legacy_stock_user):
            with self.subTest(user=user.login):
                q_user = quant.with_user(user)
                with self.assertRaises(AccessError):
                    q_user.action_apply_inventory()
                with self.assertRaises(AccessError):
                    q_user.with_context(active_domain=[("id", "=", quant.id)]).action_apply_all()
                with self.assertRaises(AccessError):
                    wiz = self.env(user=user)["stock.inventory.adjustment.name"].create({
                        "quant_ids": [Command.set([quant.id])],
                        "inventory_adjustment_name": "Không đủ quyền",
                    })
                    wiz.action_apply()

        quant.invalidate_recordset(["quantity"])
        self.assertEqual(quant.quantity, 20.0)

    def test_scm_manager_requires_reason_on_discrepancy_and_wizard_has_no_generic_default(self):
        """FR-VAL-002: SCM Manager sees Apply controls, wizard has blank default, and empty/whitespace reasons fail."""
        _prod, quant = self._make_product_with_two_lots("SKU-ADJ-RSN", "SGS-30 Reason Probe", self.cat_fifo)
        scm_quant = quant.with_user(self.scm_manager).with_context(inventory_mode=True)

        view_id = self.env.ref("stock.view_stock_quant_tree_inventory_editable").id
        scm_arch = self.scm_manager.env["stock.quant"].get_view(view_id=view_id, view_type="list")["arch"]
        self.assertIn('name="sgs_adjustment_reason"', scm_arch)
        self.assertIn('name="action_apply_inventory"', scm_arch)
        self.assertIn('name="action_apply_all"', scm_arch)

        empty_wizard = self.scm_manager.env["stock.inventory.adjustment.name"].new({})
        self.assertFalse(empty_wizard.inventory_adjustment_name)

        # Zero discrepancy (counted == on-hand) does not require a discrepancy reason.
        scm_quant.write({"inventory_quantity": 20.0, "sgs_adjustment_reason": False})
        scm_quant.action_apply_inventory()
        self.assertEqual(quant.quantity, 20.0)

        # Discrepancy without reason or whitespace-only reason must be rejected.
        for bad_reason in (False, "", "   \t\n "):
            with self.subTest(reason=repr(bad_reason)):
                scm_quant.write({"inventory_quantity": 17.0, "sgs_adjustment_reason": bad_reason})
                with self.assertRaises(ValidationError):
                    scm_quant.action_apply_inventory()
                with self.assertRaises(ValidationError):
                    scm_quant.write({"inventory_quantity_auto_apply": 17.0})
                wiz = self.scm_manager.env["stock.inventory.adjustment.name"].create({
                    "quant_ids": [Command.set([quant.id])],
                    "inventory_adjustment_name": bad_reason,
                })
                with self.assertRaises(ValidationError):
                    wiz.action_apply()

        quant.invalidate_recordset(["quantity"])
        self.assertEqual(quant.quantity, 20.0)

    def test_scm_manager_row_apply_and_apply_all_store_audit_reason_and_clear_temp_field(self):
        """FR-VAL-002: Approved adjustments persist reason on stock.move.inventory_name and clear temporary quant field."""
        prod, quant = self._make_product_with_two_lots("SKU-ADJ-AUD", "SGS-30 Audit Probe", self.cat_avco)

        # Row-level Apply using quant.sgs_adjustment_reason entered by warehouse staff
        quant.with_user(self.warehouse).with_context(inventory_mode=True).write({
            "inventory_quantity": 17.0,
            "sgs_adjustment_reason": "Hư hỏng 3 đơn vị khi xếp kệ",
        })
        quant.with_user(self.scm_manager).action_apply_inventory()

        quant.invalidate_recordset(["quantity", "sgs_adjustment_reason", "inventory_quantity_set"])
        self.assertEqual(quant.quantity, 17.0)
        self.assertFalse(quant.sgs_adjustment_reason)
        self.assertFalse(quant.inventory_quantity_set)
        move_1 = self.env["stock.move"].search(
            [("product_id", "=", prod.id), ("is_inventory", "=", True)],
            order="id desc",
            limit=1,
        )
        self.assertEqual(move_1.inventory_name, "Hư hỏng 3 đơn vị khi xếp kệ")

        # Bulk Apply All via wizard using wizard inventory_adjustment_name
        quant.with_user(self.warehouse).with_context(inventory_mode=True).write({
            "inventory_quantity": 19.0,
        })
        action = quant.with_user(self.scm_manager).with_context(
            active_domain=[("id", "=", quant.id)]
        ).action_apply_all()
        self.assertEqual(action["res_model"], "stock.inventory.adjustment.name")
        wiz = (
            self.scm_manager.env[action["res_model"]]
            .with_context(**action["context"])
            .create({"inventory_adjustment_name": "Kiểm kê cuối tháng phát hiện thừa 2"})
        )
        wiz.action_apply()

        quant.invalidate_recordset(["quantity", "sgs_adjustment_reason"])
        self.assertEqual(quant.quantity, 19.0)
        self.assertFalse(quant.sgs_adjustment_reason)
        move_2 = self.env["stock.move"].search(
            [("product_id", "=", prod.id), ("is_inventory", "=", True)],
            order="id desc",
            limit=1,
        )
        self.assertNotEqual(move_2.id, move_1.id)
        self.assertEqual(move_2.inventory_name, "Kiểm kê cuối tháng phát hiện thừa 2")

    def test_fifo_and_avco_reconciliation_after_approved_shortage_and_surplus(self):
        """TC-VAL-01..04 / FR-VAL-002: FIFO & AVCO valuation stays balanced after approved shortage & surplus."""
        cases = (
            ("FIFO", self.cat_fifo, 500000.0, 1700000.0, 2040000.0),
            ("AVCO", self.cat_avco, 550000.0, 1650000.0, 1980000.0),
        )
        for label, category, expected_loss_val, expected_after_loss, expected_after_gain in cases:
            with self.subTest(method=label):
                prod, quant = self._make_product_with_two_lots(
                    f"SKU-ADJ-{label}", f"SGS-30 {label} Item", category
                )
                # 1) Warehouse staff counts shortage (-5), SCM Manager approves with reason
                quant.with_user(self.warehouse).with_context(inventory_mode=True).write({
                    "inventory_quantity": 15.0,
                    "sgs_adjustment_reason": f"Hao hụt kiểm kê {label}",
                })
                quant.with_user(self.scm_manager).action_apply_inventory()
                prod.invalidate_recordset()

                loss_move = self.env["stock.move"].search(
                    [("product_id", "=", prod.id), ("is_inventory", "=", True)],
                    order="id desc",
                    limit=1,
                )
                self.assertEqual(loss_move.inventory_name, f"Hao hụt kiểm kê {label}")
                self.assertAlmostEqual(loss_move.value, expected_loss_val, places=2)

                res_loss = reconcile_valuation(self.scm_manager.env, prod.id, correlation_id=f"adj-{label}-loss")
                self.assertEqual(res_loss["status"], "ok", res_loss)
                self.assertTrue(res_loss["data"]["balanced"])
                self.assertAlmostEqual(res_loss["data"]["total_value"], expected_after_loss, places=2)
                self.assertAlmostEqual(res_loss["data"]["remaining_value"], expected_after_loss, places=2)

                # Warehouse staff must still be denied valuation reconciliation (BR-05 / SGS-28)
                wh_val = reconcile_valuation(self.warehouse.env, prod.id, correlation_id=f"adj-{label}-wh")
                self.assertEqual(wh_val["status"], "error")
                self.assertEqual(wh_val["error_code"], "ACCESS_DENIED")

                # 2) SCM Manager approves surplus (+3) with reason
                quant.with_user(self.scm_manager).with_context(inventory_mode=True).write({
                    "inventory_quantity": 18.0,
                    "sgs_adjustment_reason": f"Thừa kiểm kê {label}",
                })
                quant.with_user(self.scm_manager).action_apply_inventory()
                prod.invalidate_recordset()

                res_gain = reconcile_valuation(self.scm_manager.env, prod.id, correlation_id=f"adj-{label}-gain")
                self.assertEqual(res_gain["status"], "ok", res_gain)
                self.assertTrue(res_gain["data"]["balanced"])
                self.assertAlmostEqual(res_gain["data"]["total_value"], expected_after_gain, places=2)
                self.assertAlmostEqual(res_gain["data"]["remaining_value"], expected_after_gain, places=2)

    def test_inventory_sidebar_menu_visibility(self):
        """Verify Kiểm kê tồn kho sidebar shortcut follows stock.group_stock_user visibility."""
        menu_inv = self.env.ref("sgs.menu_inventory_adjustments")
        for allowed_user in (self.warehouse, self.scm_manager):
            visible = allowed_user.env["ir.ui.menu"]._visible_menu_ids()
            self.assertIn(menu_inv.id, visible)
        for denied_user in (self.sales, self.purchase):
            visible = denied_user.env["ir.ui.menu"]._visible_menu_ids()
            self.assertNotIn(menu_inv.id, visible)
