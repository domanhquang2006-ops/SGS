"""POC-02. Run run_poc(env) from Odoo shell on a disposable sgs_poc02_* DB only."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase

from odoo import Command, api
from odoo.tests.common import new_test_user

from ..services.transfer_service import prepare_transfer_draft


def run_poc(env):
    if not env.cr.dbname.startswith("sgs_poc02_"):
        raise RuntimeError("POC-02 needs a disposable database")
    check = TestCase()
    registry = env.registry
    with registry.cursor() as cr:
        setup = api.Environment(cr, env.uid, {})
        a, b = setup["stock.warehouse"].create([
            {"name": "Concurrency A", "code": "P02A"},
            {"name": "Concurrency B", "code": "P02B"},
        ])
        product = setup["product.product"].create({
            "name": "Concurrency QA", "type": "consu", "is_storable": True,
        })
        actor = new_test_user(setup, login="sgs_poc02_manager",
                              groups="stock.group_stock_user,sgs.group_sgs_transfer_approver")
        actor.write({"allowed_warehouse_ids": [Command.set([a.id, b.id])]})
        uid = actor.id
        payload = dict(product_id=product.id, quantity=1,
                       source_warehouse_id=a.id, destination_warehouse_id=b.id)
        cr.commit()

    def snapshot(session):
        quants = session["stock.quant"].search([("product_id", "=", payload["product_id"])])
        return [(q.id, q.quantity, q.reserved_quantity) for q in quants]

    for first, second in (("confirm", "confirm"), ("confirm", "cancel"), ("cancel", "confirm")):
        with registry.cursor() as cr:
            session = api.Environment(cr, uid, {})
            pid = prepare_transfer_draft(session, payload, correlation_id="poc02")["data"]["proposal_id"]
            before = snapshot(session)
            cr.commit()

        gate = Barrier(2, timeout=20)

        def request(action, leader):
            with registry.cursor() as cr:
                session = api.Environment(cr, uid, {})
                model = session["sgs.transfer.proposal"]
                if leader:
                    model.browse(pid).lock_for_update()
                gate.wait()
                method = model.sgs_confirm_proposal if action == "confirm" else model.sgs_cancel_proposal
                result = method(pid)
                gate.wait()  # Hold both transactions open through the competing requests.
                cr.commit()
                return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            winner = pool.submit(request, first, True)
            contender = pool.submit(request, second, False)
            result = winner.result()
            check.assertEqual(result["status"], "ok", result)
            check.assertEqual(contender.result()["error_code"], "OPERATION_FAILED")

        with registry.cursor() as cr:
            session = api.Environment(cr, uid, {})
            model = session["sgs.transfer.proposal"]
            check.assertEqual(model.sgs_get_proposal_status(pid)["data"], result["data"])
            replay = model.sgs_confirm_proposal(pid)
            if first == "confirm":
                check.assertEqual(replay["data"], result["data"])
            else:
                check.assertEqual(replay["error_code"], "PROPOSAL_CANCELLED")
            transfers = session["stock.picking"].search([("origin", "=", f"SGS/{pid}")])
            check.assertEqual(len(transfers), int(first == "confirm"))
            if transfers:
                check.assertEqual(transfers.id, result["data"]["picking_id"])
                check.assertEqual(transfers.state, "draft")
                check.assertEqual(transfers.move_ids.state, "draft")
                check.assertFalse(transfers.move_line_ids)
            check.assertEqual(before, snapshot(session))
            print(f"POC-02 {first}/{second}: {len(transfers)} draft(s), stock unchanged")
