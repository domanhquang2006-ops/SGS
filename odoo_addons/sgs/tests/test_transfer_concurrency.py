"""POC-02. Run run_poc(env) from Odoo shell on a disposable sgs_poc02_* DB only."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase

from psycopg2.errors import SerializationFailure

from odoo import Command, api
from odoo.tests.common import new_test_user

from ..services.transfer_service import prepare_transfer_draft
from .test_barcode_concurrency import run_scan_race


def run_poc(env):
    """Exercise independent Odoo transactions on a disposable database."""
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

    # Two requests in separate transactions can see the same predecessor.
    gate = Barrier(2, timeout=20)

    def prepare_same_request():
        with registry.cursor() as cr:
            session = api.Environment(cr, uid, {})
            session["sgs.transfer.proposal"].search_count([])
            gate.wait()
            result = prepare_transfer_draft(session, payload, correlation_id="parallel")
            cr.commit()
            return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = [pool.submit(prepare_same_request) for _ in range(2)]
        results = [future.result() for future in attempts]
    check.assertEqual(sum(result["status"] == "ok" for result in results), 1, results)
    check.assertIn("OPERATION_FAILED", [result["error_code"] for result in results])

    with registry.cursor() as cr:
        setup = api.Environment(cr, env.uid, {})
        source = setup["stock.warehouse"].browse(payload["source_warehouse_id"])
        source.int_type_id.reservation_method = "at_confirm"
        setup["stock.quant"].with_context(inventory_mode=True).create({
            "product_id": payload["product_id"], "location_id": source.lot_stock_id.id,
            "inventory_quantity": 1,
        }).action_apply_inventory()
        other = new_test_user(setup, login="sgs_poc02_other",
                              groups="stock.group_stock_user,sgs.group_sgs_transfer_approver")
        other.write({"allowed_warehouse_ids": [Command.set([
            payload["source_warehouse_id"], payload["destination_warehouse_id"],
        ])]})
        actors = [uid, other.id]
        cr.commit()

    def make_draft(user_id):
        with registry.cursor() as cr:
            session = api.Environment(cr, user_id, {})
            pid = prepare_transfer_draft(session, payload, correlation_id="last")["data"]["proposal_id"]
            result = session["sgs.transfer.proposal"].sgs_confirm_proposal(pid)
            check.assertEqual(result["status"], "ok", result)
            cr.commit()
            return result["data"]["picking_id"]

    def reserve(user_id, picking_id):
        for attempt in range(2):
            try:
                with registry.cursor() as cr:
                    session = api.Environment(cr, user_id, {})
                    picking = session["stock.picking"].browse(picking_id)
                    check.assertEqual(picking.state, "draft")
                    if attempt == 0:
                        gate.wait()
                    picking.action_confirm()
                    cr.commit()
                    return
            except SerializationFailure:
                if attempt:
                    raise

    for iteration in range(5):
        ids = [make_draft(user_id) for user_id in actors]
        check.assertNotEqual(*ids)
        gate = Barrier(2, timeout=20)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(reserve, actors, ids))
        with registry.cursor() as cr:
            session = api.Environment(cr, uid, {})
            transfers = session["stock.picking"].browse(ids)
            check.assertCountEqual(transfers.mapped("state"), ["assigned", "confirmed"])
            check.assertEqual(sum(transfers.move_ids.mapped("quantity")), 1)
            check.assertEqual(sum(held for _, _, held in snapshot(session)), 1)
            transfers.action_cancel()
            check.assertEqual(sum(held for _, _, held in snapshot(session)), 0)
            cr.commit()
        print(f"SGS-Stock {iteration + 1}/5: two managers, one Ready and one Waiting")
    run_scan_race(env)
