from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase, new_test_user


class TestSgsAuth(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env.company
        other = cls.env["res.company"].create({"name": "SGS QA Other"})
        cls.a, cls.b = cls.env["stock.warehouse"].create([
            {"name": "SGS QA A", "code": "SGQA", "company_id": company.id},
            {"name": "SGS QA B", "code": "SGQB", "company_id": company.id},
        ])
        cls.other_wh = cls.env["stock.warehouse"].with_company(other).create({
            "name": "SGS QA C", "code": "SGQC", "company_id": other.id,
        })

        def actor(login, role, warehouses, companies=company):
            user = new_test_user(
                cls.env, login=login, groups="stock.group_stock_user," + role,
                company_id=company.id, company_ids=[Command.set(companies.ids)],
            )
            user.write({"allowed_warehouse_ids": [Command.set(warehouses.ids)]})
            return user.with_user(user).with_context(allowed_company_ids=[company.id])

        chat = "sgs.group_sgs_chat_user"
        approve = "sgs.group_sgs_transfer_approver"
        cls.staff_a = actor("sgs_qa_staff_a", chat, cls.a)
        cls.staff_b = actor("sgs_qa_staff_b", chat, cls.b)
        cls.manager = actor("sgs_qa_manager", approve, cls.a | cls.b)
        cls.limited = actor("sgs_qa_limited", approve, cls.a)
        cls.reader = actor("sgs_qa_reader", chat, cls.a | cls.b)
        cls.multi = actor("sgs_qa_multi", chat, cls.other_wh, company | other)

    def test_module_loaded(self):
        self.assertIn("allowed_warehouse_ids", self.env["res.users"]._fields)
        self.assertTrue(self.env.ref("sgs.view_users_form_sgs").active)

    def test_staff_scope(self):
        for user, own, denied in (
            (self.staff_a, self.a, self.b), (self.staff_b, self.b, self.a),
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
        self.assertEqual(switched._sgs_check_warehouse_access(self.other_wh.id).id,
                         self.other_wh.id)

    def test_self_grant(self):
        with self.assertRaises(AccessError):
            self.staff_a.write({"allowed_warehouse_ids": [Command.link(self.b.id)]})
        self.assertEqual(self.staff_a.allowed_warehouse_ids.ids, [self.a.id])

    def test_revocation(self):
        self.manager._sgs_check_transfer_access(self.a.id, self.b.id)
        self.env["res.users"].browse(self.manager.id).write({
            "allowed_warehouse_ids": [Command.unlink(self.b.id)],
        })
        with self.assertRaises(AccessError):
            self.manager._sgs_check_transfer_access(self.a.id, self.b.id)
