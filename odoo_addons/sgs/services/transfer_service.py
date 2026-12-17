from math import isfinite

from odoo.exceptions import AccessError, ValidationError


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


def _prepare_transfer_proposal(env, payload):
    values = _validate_transfer_input(env, payload)
    _check_transfer_route(
        env,
        source_warehouse_id=values["source_warehouse_id"],
        destination_warehouse_id=values["destination_warehouse_id"],
    )
    _check_transfer_product(
        env,
        product_id=values["product_id"],
        quantity=values["quantity"],
    )
    return env["sgs.transfer.proposal"]._sgs_create_proposal(**values)


def _build_confirmation_data(proposal):
    proposal.ensure_one()
    product = proposal.product_id
    unit = proposal.product_uom_id
    source = proposal.source_warehouse_id
    destination = proposal.destination_warehouse_id
    return {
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
            proposal = _prepare_transfer_proposal(env, payload)
            data = _build_confirmation_data(proposal)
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
