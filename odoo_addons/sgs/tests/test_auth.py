from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import new_test_user, tagged

from ..controllers.dashboard import SgsDashboard
from ..services import transfer_service
from .common import SgsMvpCommon


@tagged("post_install", "-at_install", "sgs")
class TestSgsAuth(SgsMvpCommon):
    """Authentication, warehouse isolation, and MVP smoke tests (SGS-14 / SGS-17)."""

    def test_module_loaded(self):
        self.assertIn("allowed_warehouse_ids", self.env["res.users"]._fields)
        self.assertTrue(self.env.ref("sgs.view_users_form_sgs").active)

    def test_staff_scope(self):
        for user, own, denied in (
            (self.staff_a, self.a, self.b),
            (self.staff_b, self.b, self.a),
        ):
            self.assertEqual(user._sgs_check_warehouse_access(own.id).id, own.id)
            with self.assertRaises(AccessError):
                user._sgs_check_warehouse_access(denied.id)

    def test_transfer(self):
        pair = self.manager._sgs_check_transfer_access(self.a.id, self.b.id)
        self.assertEqual([wh.id for wh in pair], [self.a.id, self.b.id])

    def test_missing_approval_group(self):
        with self.assertRaises(AccessError):
            self.reader._sgs_check_transfer_access(self.a.id, self.b.id)

    def test_missing_destination(self):
        with self.assertRaises(AccessError):
            self.limited._sgs_check_transfer_access(self.a.id, self.b.id)

    def test_empty_scope(self):
        self.env["res.users"].browse(self.staff_a.id).write({
            "allowed_warehouse_ids": [Command.clear()],
        })
        with self.assertRaises(AccessError):
            self.staff_a._sgs_check_warehouse_access(self.a.id)

    def test_other_company(self):
        with self.assertRaises(AccessError):
            self.multi._sgs_check_warehouse_access(self.other_wh.id)
        switched = self.multi.with_context(allowed_company_ids=[self.other_wh.company_id.id])
        self.assertEqual(
            switched._sgs_check_warehouse_access(self.other_wh.id).id,
            self.other_wh.id,
        )

    def test_self_grant(self):
        with self.assertRaises(AccessError):
            self.staff_a.write({"allowed_warehouse_ids": [Command.link(self.b.id)]})
        self.assertEqual(self.staff_a.allowed_warehouse_ids.ids, [self.a.id])

    def test_web_client_warehouse_commands(self):
        """The web client sends link and unlink commands without the trailing zero."""
        staff = self.env["res.users"].browse(self.staff_a.id)
        staff.write({"allowed_warehouse_ids": [[Command.LINK, self.b.id]]})
        self.assertEqual(set(staff.allowed_warehouse_ids.ids), {self.a.id, self.b.id})
        staff.write({"allowed_warehouse_ids": [[Command.UNLINK, self.a.id]]})
        self.assertEqual(staff.allowed_warehouse_ids.ids, [self.b.id])
        for command in ([Command.LINK], [Command.LINK, True], [Command.LINK, self.b.id, 7]):
            with self.subTest(command=command), self.assertRaises(ValidationError):
                staff.write({"allowed_warehouse_ids": [command]})

    def test_revocation(self):
        self.manager._sgs_check_transfer_access(self.a.id, self.b.id)
        self.env["res.users"].browse(self.manager.id).write({
            "allowed_warehouse_ids": [Command.unlink(self.b.id)],
        })
        with self.assertRaises(AccessError):
            self.manager._sgs_check_transfer_access(self.a.id, self.b.id)

    def test_tc_sgs_001_module_install_and_chat_smoke(self):
        """TC-SGS-001: Verify clean module install, SGS security groups, menu, and dashboard controller smoke."""
        module = self.env["ir.module.module"].search([("name", "=", "sgs")], limit=1)
        self.assertEqual(module.state, "installed")

        chat_group = self.env.ref("sgs.group_sgs_chat_user")
        approver_group = self.env.ref("sgs.group_sgs_transfer_approver")
        self.assertIn(chat_group, approver_group.implied_ids)

        action = self.env.ref("sgs.action_dashboard")
        menu = self.env.ref("sgs.menu_dashboard")
        self.assertEqual(action.tag, "sgs.dashboard")
        self.assertEqual(menu.action, action)
        self.assertIn(chat_group, menu.group_ids)

        dashboard = SgsDashboard()
        ok_resp = dashboard._response(self.staff_a.env, {})
        self.assertEqual(ok_resp["status"], "ok")
        self.assertEqual([wh["id"] for wh in ok_resp["data"]["warehouses"]], [self.wh_a.id])

        plain_stock_user = new_test_user(
            self.env,
            login="sgs_qa_plain_stock",
            groups="stock.group_stock_user",
        )
        with self.assertRaises(AccessError):
            plain_stock_user.with_user(plain_stock_user)._sgs_check_chat_access()
        denied_resp = dashboard._response(plain_stock_user.with_user(plain_stock_user).env, {})
        self.assertEqual(denied_resp["error_code"], "ACCESS_DENIED")

    def test_tc_sgs_006_cross_warehouse_and_proposal_isolation(self):
        """TC-SGS-006: Enforce server-side cross-warehouse denial for sgs_qa_staff_a across ORM and controller."""
        # Authorized WH-A read works under staff_a env.user (no sudo).
        self.assertEqual(
            self.aggregate_stock(self.staff_a.env, self.sku_std_01, self.wh_a),
            (20.0, 5.0, 15.0),
        )

        # Cross-warehouse WH-B query must be denied at server side.
        with self.assertRaises(AccessError):
            self.aggregate_stock(self.staff_a.env, self.sku_std_01, self.wh_b)

        # Dashboard controller never leaks WH-B warehouse or stock figures to staff_a.
        resp = SgsDashboard()._response(self.staff_a.env, {})
        self.assertEqual(resp["status"], "ok")
        wh_ids = [w["id"] for w in resp["data"]["warehouses"]]
        self.assertEqual(wh_ids, [self.wh_a.id])
        self.assertNotIn(self.wh_b.id, wh_ids)
        products_by_id = {p["id"]: p for p in resp["data"]["products"]}
        self.assertEqual(products_by_id[self.sku_std_01.id]["stock"], {str(self.wh_a.id): [20.0, 5.0]})

        # staff_a lacks approver group & WH-B scope -> prepare_transfer_draft must fail cleanly.
        before_pickings = self.env["stock.picking"].search_count([])
        transfer_res = transfer_service.prepare_transfer_draft(
            self.staff_a.env,
            {
                "product_id": self.sku_std_01.id,
                "source_warehouse_id": self.wh_a.id,
                "destination_warehouse_id": self.wh_b.id,
                "quantity": 1,
            },
            correlation_id="qa-tc-006",
        )
        self.assertEqual(transfer_res["status"], "error")
        self.assertEqual(transfer_res["error_code"], "ACCESS_DENIED")
        self.assertEqual(self.env["stock.picking"].search_count([]), before_pickings)

        # Cross-user proposal isolation: another approver/user cannot inspect or confirm manager_a's proposal.
        created = transfer_service.prepare_transfer_draft(
            self.manager_a.env,
            {
                "product_id": self.sku_std_01.id,
                "source_warehouse_id": self.wh_a.id,
                "destination_warehouse_id": self.wh_b.id,
                "quantity": 1,
            },
            correlation_id="qa-tc-006-mgr",
        )
        self.assertEqual(created["status"], "ok")
        pid = created["data"]["proposal_id"]
        for actor in (self.staff_a, self.limited):
            proxy = self.env["sgs.transfer.proposal"].with_user(actor)
            self.assertEqual(proxy.sgs_get_proposal_status(pid)["error_code"], "ACCESS_DENIED")
            self.assertEqual(proxy.sgs_confirm_proposal(pid)["error_code"], "ACCESS_DENIED")
