from math import isfinite
from uuid import uuid4

from psycopg2.errors import DeadlockDetected, SerializationFailure, UniqueViolation

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError

from .inventory_service import warehouse_totals


_TRANSFER_FIELDS = frozenset({
    "product_id",
    "source_warehouse_id",
    "destination_warehouse_id",
    "quantity",
})


def _validate_transfer_input(env, payload):
    if type(payload) is not dict:
        raise ValidationError(env._("Invalid transfer input."))

    if payload.keys() != _TRANSFER_FIELDS:
        raise ValidationError(env._("Invalid transfer fields."))

    for name in (
        "product_id",
        "source_warehouse_id",
        "destination_warehouse_id",
    ):
        value = payload[name]
        if type(value) is not int or value <= 0:
            raise ValidationError(env._("Invalid transfer identifier."))

    if payload["source_warehouse_id"] == payload["destination_warehouse_id"]:
        raise ValidationError(env._("Warehouses must differ."))

    quantity = payload["quantity"]
    if type(quantity) not in (int, float) or quantity <= 0:
        raise ValidationError(env._("Invalid transfer quantity."))

    try:
        quantity = float(quantity)
    except OverflowError:
        raise ValidationError(env._("Invalid transfer quantity.")) from None

    if not isfinite(quantity):
        raise ValidationError(env._("Invalid transfer quantity."))

    return {
        "product_id": payload["product_id"],
        "source_warehouse_id": payload["source_warehouse_id"],
        "destination_warehouse_id": payload["destination_warehouse_id"],
        "quantity": quantity,
    }


def _check_transfer_product(env, *, product_id, quantity):
    product = env["product.product"].search([
        ("id", "=", product_id),
        ("active", "=", True),
        ("company_id", "in", [False, env.company.id]),
        ("type", "=", "consu"),
        ("is_storable", "=", True),
        ("tracking", "=", "none"),
    ], limit=1)

    if not product:
        raise AccessError(env._("Product unavailable."))

    unit = product.uom_id
    if not unit:
        raise ValidationError(env._("Product unit unavailable."))

    if unit.is_zero(quantity) or unit.round(quantity) != quantity:
        raise ValidationError(env._("Invalid quantity precision."))

    return product


def _check_transfer_route(
    env, *, source_warehouse_id, destination_warehouse_id
):
    source, destination = env.user._sgs_check_transfer_access(
        source_warehouse_id,
        destination_warehouse_id,
    )

    if source == destination:
        raise ValidationError(env._("Warehouses must differ."))

    source_location = source.lot_stock_id
    destination_location = destination.lot_stock_id
    picking_type = source.int_type_id

    if not source_location or not destination_location:
        raise ValidationError(env._("Warehouse location unavailable."))

    if source_location == destination_location:
        raise ValidationError(env._("Transfer locations must differ."))

    for location in (source_location, destination_location):
        location.check_access("read")
        if (
            not location.active
            or location.usage != "internal"
            or location.company_id != env.company
        ):
            raise ValidationError(env._("Invalid warehouse location."))

    if not picking_type:
        raise ValidationError(env._("Internal operation unavailable."))

    picking_type.check_access("read")
    if (
        not picking_type.active
        or picking_type.code != "internal"
        or picking_type.company_id != env.company
        or picking_type.warehouse_id != source
    ):
        raise ValidationError(env._("Invalid internal operation."))

    return source_location, destination_location, picking_type


def _source_stock(env, warehouse_id, product, quantity):
    on_hand, held = warehouse_totals(env, warehouse_id, product).get(product.id, (0, 0))
    shortage = product.uom_id.round(max(0.0, quantity - (on_hand - held)))
    return {"on_hand": on_hand, "reserved": held, "shortage": shortage}


def _prepare_transfer_proposal(env, payload):
    values = _validate_transfer_input(env, payload)
    _check_transfer_route(
        env,
        source_warehouse_id=values["source_warehouse_id"],
        destination_warehouse_id=values["destination_warehouse_id"],
    )
    product = _check_transfer_product(
        env,
        product_id=values["product_id"],
        quantity=values["quantity"],
    )
    stock = _source_stock(env, values["source_warehouse_id"], product, values["quantity"])
    proposal = env["sgs.transfer.proposal"]._sgs_create_proposal(
        **values, shortage=stock["shortage"],
    )
    return _build_confirmation_data(proposal, stock)


def _build_confirmation_data(proposal, stock=None):
    proposal.ensure_one()
    product = proposal.product_id
    unit = proposal.product_uom_id
    source = proposal.source_warehouse_id
    destination = proposal.destination_warehouse_id
    data = {
        "source_stock": stock or _source_stock(proposal.env, source.id, product, proposal.quantity),
        "proposal_id": proposal.id,
        "product_id": product.id,
        "product_name": product.display_name,
        "product_uom_id": unit.id,
        "product_uom_name": unit.display_name,
        "source_warehouse_id": source.id,
        "source_warehouse_name": source.display_name,
        "destination_warehouse_id": destination.id,
        "destination_warehouse_name": destination.display_name,
        "quantity": proposal.quantity,
        "action": "create_draft_transfer",
        "expires_at": proposal.expires_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "confirmation_required": True,
    }
    previous = proposal.previous_picking_id
    if previous:
        previous.check_access("read")
        if previous.state != "cancel":
            data["previous"] = {
                "picking_id": previous.id, "picking_name": previous.name,
                "picking_state": previous.state,
            }
    return data


def prepare_transfer_draft(env, payload, *, correlation_id):
    def reply(status, message, *, data=None, error_code=None):
        return {
            "status": status,
            "data": data,
            "error_code": error_code,
            "message": message,
            "correlation_id": correlation_id,
        }

    if type(payload) is dict and payload.keys() < _TRANSFER_FIELDS:
        return reply(
            "needs_input", env._("Please complete the transfer details."),
            error_code="INVALID_INPUT",
        )

    try:
        with env.cr.savepoint():
            data = _prepare_transfer_proposal(env, payload)
    except UniqueViolation as exc:
        if exc.diag.constraint_name != "sgs_transfer_proposal_unique_request":
            raise
        return reply("error", env._("Đề xuất đang được tạo. Hãy kiểm tra lại."),
                     error_code="OPERATION_FAILED")
    except AccessError:
        return reply(
            "error", env._("Transfer access denied."),
            error_code="ACCESS_DENIED",
        )
    except ValidationError:
        return reply(
            "error", env._("Invalid transfer details or configuration."),
            error_code="INVALID_INPUT",
        )

    return reply("ok", env._("Transfer awaiting confirmation."), data=data)


def _create_draft(proposal):
    env = proposal.env
    product = _check_transfer_product(
        env, product_id=proposal.product_id.id, quantity=proposal.quantity,
    )
    if product.uom_id != proposal.product_uom_id:
        raise ValidationError(env._("The product unit has changed."))
    source, destination, operation = _check_transfer_route(
        env, source_warehouse_id=proposal.source_warehouse_id.id,
        destination_warehouse_id=proposal.destination_warehouse_id.id,
    )
    locations = {
        "location_id": source.id,
        "location_dest_id": destination.id,
        "company_id": env.company.id,
    }
    return env["stock.picking"].create({
        **locations,
        "picking_type_id": operation.id,
        "move_type": "one",
        "sgs_wait_full": True,
        "origin": f"SGS/{proposal.id}",
        "move_ids": [Command.create({
            **locations,
            "product_id": product.id,
            "product_uom": proposal.product_uom_id.id,
            "product_uom_qty": proposal.quantity,
        })],
    })


def _proposal_result(proposal):
    data = {"proposal_id": proposal.id, "state": proposal.state}
    if proposal.state == "pending":
        if proposal._is_expired():
            data["state"] = "expired"
        else:
            data.update(_build_confirmation_data(proposal))
    elif proposal.state == "succeeded":
        picking = proposal.picking_id
        picking.check_access("read")
        data.update(
            picking_id=picking.id, picking_name=picking.name,
            picking_state=picking.state,
            action={"type": "ir.actions.act_window", "res_model": "stock.picking",
                    "res_id": picking.id, "views": [[False, "form"]]},
        )
    elif proposal.state == "failed":
        data["failure_code"] = proposal.failure_code
    return data


def _perform_action(proposal, event):
    if event == "status":
        return None
    if not proposal.try_lock_for_update():
        return "OPERATION_FAILED"
    proposal.invalidate_recordset()
    proposal._sgs_check_proposal_access("write")
    if event == "cancel":
        outcome = proposal._sgs_cancel_proposal()
        return {"expired": "PROPOSAL_EXPIRED",
                "invalid_state": "INVALID_PROPOSAL_STATE"}.get(outcome)

    plan = proposal._sgs_plan_transition("confirm")
    if plan == "reuse_result":
        return None
    if plan == "expire":
        proposal._sgs_expire_if_needed()
        return "PROPOSAL_EXPIRED"
    if plan != "confirm":
        return {"expired": "PROPOSAL_EXPIRED", "cancelled": "PROPOSAL_CANCELLED"}.get(
            plan, "INVALID_PROPOSAL_STATE",
        )

    stock = _source_stock(proposal.env, proposal.source_warehouse_id.id,
                          proposal.product_id, proposal.quantity)
    if proposal._sgs_review_shortage(stock["shortage"]):
        return "REVIEW_STOCK"
    proposal._sgs_transition("processing")
    try:
        with proposal.env.cr.savepoint():
            transfer = _create_draft(proposal)
            proposal._sgs_transition("succeeded", picking=transfer)
    except AccessError:
        raise
    except UserError:
        proposal._sgs_mark_failed(failure_code="BUSINESS_CONDITION_CHANGED")
        return "BUSINESS_CONDITION_CHANGED"
    return None


def execute_proposal(env, event, proposal_id):
    """Only the authenticated UI may request an action. Never register as an AI tool."""
    cid = uuid4().hex

    def error(code):
        return {"status": "error", "data": None, "error_code": code,
                "message": env._("Cannot complete the request. Check proposal status."),
                "correlation_id": cid}

    if (event not in ("confirm", "cancel", "status")
            or type(proposal_id) is not int or not 0 < proposal_id <= 2147483647):
        return error("INVALID_INPUT")
    try:
        with env.cr.savepoint():
            proposal = env["sgs.transfer.proposal"].search([("id", "=", proposal_id)], limit=1)
            if not proposal:
                return error("ACCESS_DENIED")
            proposal._sgs_check_proposal_access("read")
            env.user._sgs_check_transfer_access(
                proposal.source_warehouse_id.id, proposal.destination_warehouse_id.id,
            )
            failure = _perform_action(proposal, event)
            if failure == "REVIEW_STOCK":
                data = _proposal_result(proposal)
                data["review_stock"] = True
                return {"status": "ok", "data": data, "error_code": None,
                        "message": env._("Tồn kho đã thay đổi."), "correlation_id": cid}
            if failure:
                return error(failure)
            data = _proposal_result(proposal)
    except AccessError:
        return error("ACCESS_DENIED")
    except UserError:
        return error("BUSINESS_CONDITION_CHANGED")
    except (SerializationFailure, DeadlockDetected):
        return error("OPERATION_FAILED")
    return {"status": "ok", "data": data, "error_code": None,
            "message": env._("Proposal status retrieved."), "correlation_id": cid}
