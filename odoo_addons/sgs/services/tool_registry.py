"""The only three operations exposed to the chat tool dispatcher."""
from datetime import datetime, timezone

from odoo.exceptions import AccessError, ValidationError

from .chat_orchestrator import (
    MAX_FIND_LIMIT, SgsContractError, _new_correlation_id, _validate_tool_arguments, make_envelope,
)
from .inventory_service import product_domain, warehouse_totals
from .transfer_service import prepare_transfer_draft


def _find(env, args, cid):
    limit = args.get("limit", MAX_FIND_LIMIT)
    term = args["query"].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    products = env["product.product"].search(product_domain(env) + [
        "|", "|", ("default_code", "ilike", term), ("name", "ilike", term),
        ("barcode", "=", args["query"]),
    ], order="default_code, id", limit=limit + 1)
    if not products:
        return make_envelope("needs_input", message=env._("No matching product. Try another code."), correlation_id=cid)
    if len(products) > limit:
        return make_envelope("needs_input", message=env._("Please narrow your product search."), correlation_id=cid)
    rows = [
        {"product_id": p.id, "code": p.default_code or "",
         "name": p.with_context(display_default_code=False).display_name}
        for p in products
    ]
    if len(rows) > 1:
        # OWL choices accept only product_id, code and name.
        if any(len(r["code"]) > 128 or len(r["name"]) > 256 for r in rows):
            return make_envelope("needs_input", message=env._("Please enter a barcode."), correlation_id=cid)
        return make_envelope("needs_input", data=rows, message=env._("Select a product."), correlation_id=cid)
    rows[0].update(uom_id=products.uom_id.id, uom_name=products.uom_id.name)
    return make_envelope("ok", data=rows, correlation_id=cid)


def _summary(env, args, cid):
    wid = args["warehouse_id"]
    product = env["product.product"].search(product_domain(env) + [("id", "=", args["product_id"])], limit=1)
    if not product:
        raise AccessError(env._("Product unavailable."))
    qty, reserved = warehouse_totals(env, wid, product).get(product.id, (0, 0))
    return make_envelope("ok", data={
        "product_id": product.id, "warehouse_id": wid,
        "uom_id": product.uom_id.id, "uom_name": product.uom_id.name,
        "on_hand_qty": qty, "reserved_qty": reserved, "unreserved_qty": qty - reserved,
        "scope_description": env._("Stock and active internal sublocations, excluding consignment."),
        "observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }, correlation_id=cid)


def execute_tool(env, tool_name, clean_args, *, correlation_id):
    """Validate even if the caller did not go through ChatOrchestrator."""
    try:
        with env.cr.savepoint():
            env.user._sgs_check_chat_access()
            if not isinstance(tool_name, str) or tool_name not in (
                "find_products", "get_stock_summary", "prepare_transfer_draft",
            ):
                raise SgsContractError("UNSUPPORTED_SCOPE", env._("Unsupported operation."))
            args = _validate_tool_arguments(tool_name, clean_args)
            if any(v > 2147483647 for k, v in args.items() if k.endswith("_id")):
                raise SgsContractError("INVALID_INPUT", env._("Invalid identifier."))
            if tool_name == "find_products":
                return _find(env, args, correlation_id)
            if tool_name == "get_stock_summary":
                return _summary(env, args, correlation_id)
            env.user._sgs_check_transfer_access(args["source_warehouse_id"], args["destination_warehouse_id"])
            return prepare_transfer_draft(env, args, correlation_id=correlation_id)
    except SgsContractError as exc:
        return make_envelope("error", error_code=exc.error_code, message=exc.user_message, correlation_id=correlation_id)
    except AccessError:
        code = "ACCESS_DENIED"
    except (OverflowError, ValidationError):
        code = "INVALID_INPUT"
    return make_envelope("error", error_code=code, message=env._("Tool request rejected."), correlation_id=correlation_id)


def find_products(env, query, limit=None, *, correlation_id=None):
    """Public SGS-19 entrypoint for finding active storable products in env.user scope."""
    args = {"query": query}
    if limit is not None:
        args["limit"] = limit
    return execute_tool(env, "find_products", args, correlation_id=correlation_id or _new_correlation_id())


def get_stock_summary(env, product_id, warehouse_id, *, correlation_id=None):
    """Public SGS-19 entrypoint for reading warehouse stock totals in env.user scope."""
    return execute_tool(
        env,
        "get_stock_summary",
        {"product_id": product_id, "warehouse_id": warehouse_id},
        correlation_id=correlation_id or _new_correlation_id(),
    )


__all__ = ("execute_tool", "find_products", "get_stock_summary")
