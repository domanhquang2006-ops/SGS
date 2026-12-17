from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase, new_test_user

from ..services import transfer_service as service


class TestSgsProposal(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.a, cls.b = cls.env["stock.warehouse"].create([
            {"name": "Proposal A", "code": "TPA"},
            {"name": "Proposal B", "code": "TPB"},
        ])
        cls.product = cls.env["product.product"].create({
            "name": "Transfer QA", "type": "consu", "is_storable": True,
        })
        cls.payload = dict(product_id=cls.product.id, quantity=3,
                           source_warehouse_id=cls.a.id, destination_warehouse_id=cls.b.id)
        cls.actors = []
        for login in ("approver_test_a", "approver_test_b"):
            user = new_test_user(cls.env, login=login,
                                 groups="stock.group_stock_user,sgs.group_sgs_transfer_approver")
            user.write({"allowed_warehouse_ids": [Command.set([cls.a.id, cls.b.id])]})
            cls.actors.append(user)
        cls.api = cls.env["sgs.transfer.proposal"].with_user(cls.actors[0])
        cls.picks = cls.env["stock.picking"]

    def prepare(self, **changes):
        return service.prepare_transfer_draft(
            self.api.env, {**self.payload, **changes}, correlation_id="qa",
        )

    def propose(self):
        result = self.prepare()
        self.assertEqual(result["status"], "ok", result)
        return result["data"]["proposal_id"]

    def test_prepare_and_status_are_stock_neutral(self):
        before = self.picks.search_count([])
        pid = self.propose()
        state = self.api.sgs_get_proposal_status(pid)["data"]
        self.assertEqual(state["state"], "pending")
        self.assertTrue(state["confirmation_required"])
        proposal = self.api.browse(pid)
        self.assertAlmostEqual((proposal.expires_at - fields.Datetime.now()).total_seconds(),
                               600, delta=5)
        self.assertEqual(self.picks.search_count([]), before)
        with self.assertRaises(AccessError):
            proposal.write({"quantity": 7})

    def test_bad_inputs(self):
        for qty in (True, -1, 0, "4", float("nan"), float("inf")):
            self.assertEqual(self.prepare(quantity=qty)["error_code"], "INVALID_INPUT")
        self.assertEqual(self.prepare(destination_warehouse_id=self.a.id)["error_code"],
                         "INVALID_INPUT")
        self.assertEqual(self.prepare(picking_id=42)["error_code"], "INVALID_INPUT")
        for bad in (False, 0, "1", 2**63):
            self.assertEqual(self.api.sgs_confirm_proposal(bad)["error_code"], "INVALID_INPUT")

    def test_owner_and_missing(self):
        pid = self.propose()
        other = self.api.with_user(self.actors[1])
        for action in (other.sgs_confirm_proposal, other.sgs_cancel_proposal,
                       other.sgs_get_proposal_status):
            self.assertEqual(action(pid)["error_code"], "ACCESS_DENIED")
            self.assertEqual(action(2147483647)["error_code"], "ACCESS_DENIED")
        self.assertEqual(self.api.browse(pid).state, "pending")

    def test_company_scope(self):
        pid = self.propose()
        company = self.env["res.company"].create({"name": "QA scope"})
        self.actors[0].write({"company_ids": [Command.link(company.id)]})
        other = self.api.with_context(allowed_company_ids=[company.id])
        self.assertEqual(other.sgs_confirm_proposal(pid)["error_code"], "ACCESS_DENIED")

    def test_revoke(self):
        pid = self.propose()
        self.actors[0].write({"allowed_warehouse_ids": [Command.unlink(self.b.id)]})
        self.assertEqual(self.prepare()["error_code"], "ACCESS_DENIED")
        self.assertEqual(self.api.sgs_confirm_proposal(pid)["error_code"], "ACCESS_DENIED")
        self.assertFalse(self.api.browse(pid).picking_id)

    def test_cancel(self):
        before = self.picks.search_count([])
        pid = self.propose()
        for _ in range(2):
            self.assertEqual(self.api.sgs_cancel_proposal(pid)["data"]["state"], "cancelled")
        self.assertEqual(self.api.sgs_confirm_proposal(pid)["error_code"], "PROPOSAL_CANCELLED")
        self.assertEqual(self.picks.search_count([]), before)

    def test_expiration(self):
        pid = self.propose()
        with patch.object(fields.Datetime, "now", return_value=fields.Datetime.now() + timedelta(minutes=11)):
            self.assertEqual(self.api.sgs_get_proposal_status(pid)["data"]["state"], "expired")
            self.assertEqual(self.api.browse(pid).state, "pending")
            self.assertEqual(self.api.sgs_confirm_proposal(pid)["error_code"], "PROPOSAL_EXPIRED")
        self.assertEqual(self.api.browse(pid).state, "expired")

    def test_recheck_product(self):
        pid = self.propose()
        self.product.active = False
        self.assertEqual(self.api.sgs_confirm_proposal(pid)["error_code"], "ACCESS_DENIED")
        self.assertFalse(self.api.browse(pid).picking_id)

    def test_confirm_and_retry(self):
        pid = self.propose()
        before = self.picks.search_count([])
        result = self.api.with_context(default_quantity=7).sgs_confirm_proposal(pid)
        self.assertEqual(result["status"], "ok", result)
        picking = self.picks.browse(result["data"]["picking_id"])
        self.assertEqual(picking.state, "draft")
        self.assertEqual(picking.move_ids.state, "draft")
        self.assertEqual(picking.move_ids.product_uom_qty, 3)
        self.assertFalse(picking.move_line_ids)
        self.assertEqual(self.api.sgs_confirm_proposal(pid)["data"], result["data"])
        self.assertEqual(self.api.sgs_get_proposal_status(pid)["data"], result["data"])
        self.assertEqual(self.api.sgs_cancel_proposal(pid)["error_code"], "INVALID_PROPOSAL_STATE")
        self.assertEqual(self.picks.search_count([]), before + 1)

    def test_rollback_after_create(self):
        pid = self.propose()
        before = self.picks.search_count([])
        original = service._create_draft

        def fail_after_creation(proposal):
            original(proposal)
            raise ValidationError("Failed postcondition")

        with patch.object(service, "_create_draft", fail_after_creation):
            result = self.api.sgs_confirm_proposal(pid)
        self.assertEqual(result["error_code"], "BUSINESS_CONDITION_CHANGED")
        self.assertEqual(self.api.browse(pid).state, "failed")
        self.assertEqual(self.picks.search_count([]), before)
