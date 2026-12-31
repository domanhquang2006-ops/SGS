"""Odoo 19.0 FIFO/AVCO valuation summary and reconciliation service (SGS-29 / FR-VAL-001).

Uses Odoo 19.0 stock_account fields verified in POC-04 (stock.valuation.layer was
removed in Odoo 19.0):
- product.product: standard_price, avg_cost, total_value, qty_available, cost_method, valuation
- stock.move: value, remaining_qty, remaining_value, is_in, is_out

Runs strictly under caller `env.user` without privilege escalation.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite

from odoo.exceptions import AccessError, ValidationError

from .chat_orchestrator import _new_correlation_id, make_envelope

VALID_COST_METHODS = ("standard", "fifo", "average")


def _is_pos_int(value) -> bool:
    return type(value) is int and value > 0


def _move_unit_cost(move) -> float:
    qty = float(move.quantity or 0.0)
    if qty == 0.0:
        return 0.0
    return float(move.value or 0.0) / qty


def _serialize_in_move(move) -> dict:
    return {
        "move_id": move.id,
        "reference": move.reference or "",
        "origin": move.origin or "",
        "date": move.date.strftime("%Y-%m-%dT%H:%M:%SZ") if move.date else "",
        "quantity": float(move.quantity or 0.0),
        "value": float(move.value or 0.0),
        "remaining_qty": float(move.remaining_qty or 0.0),
        "remaining_value": float(move.remaining_value or 0.0),
        "unit_cost": _move_unit_cost(move),
    }


def _serialize_out_move(move) -> dict:
    return {
        "move_id": move.id,
        "reference": move.reference or "",
        "origin": move.origin or "",
        "date": move.date.strftime("%Y-%m-%dT%H:%M:%SZ") if move.date else "",
        "quantity": float(move.quantity or 0.0),
        "value": float(move.value or 0.0),
        "unit_cost": _move_unit_cost(move),
    }


def get_product_valuation_summary(env, product_id, *, correlation_id: str | None = None) -> dict:
    """Return Odoo 19 FIFO/AVCO valuation summary for one active storable product."""
    cid = correlation_id or _new_correlation_id()
    if not _is_pos_int(product_id):
        return make_envelope(
            "error",
            error_code="INVALID_INPUT",
            message=env._("Mã sản phẩm phải là số nguyên dương."),
            correlation_id=cid,
        )
    try:
        env["product.product"].check_access("read")
        env["stock.move"].check_access("read")
        product = env["product.product"].search(
            [
                ("id", "=", product_id),
                ("active", "=", True),
                ("company_id", "in", [False, env.company.id]),
                ("type", "=", "consu"),
                ("is_storable", "=", True),
            ],
            limit=1,
        )
        if not product:
            return make_envelope(
                "error",
                error_code="NOT_FOUND",
                message=env._("Không tìm thấy sản phẩm lưu kho phù hợp."),
                correlation_id=cid,
            )

        moves = env["stock.move"].search(
            [
                ("product_id", "=", product.id),
                ("company_id", "=", env.company.id),
                ("state", "=", "done"),
                "|",
                ("is_in", "=", True),
                ("is_out", "=", True),
            ],
            order="date, id",
        )
        in_moves = moves.filtered(lambda m: m.is_in)
        out_moves = moves.filtered(lambda m: m.is_out)

        inbound_layers = [_serialize_in_move(m) for m in in_moves]
        outbound_cogs_moves = [_serialize_out_move(m) for m in out_moves]

        total_in_qty = sum(row["quantity"] for row in inbound_layers)
        total_in_value = sum(row["value"] for row in inbound_layers)
        total_out_qty = sum(row["quantity"] for row in outbound_cogs_moves)
        total_cogs_value = sum(row["value"] for row in outbound_cogs_moves)
        remaining_qty = sum(row["remaining_qty"] for row in inbound_layers)
        remaining_value = sum(row["remaining_value"] for row in inbound_layers)

        standard_price = float(product.standard_price or 0.0)
        avg_cost = float(product.avg_cost or 0.0) if "avg_cost" in product._fields else standard_price
        total_value = float(product.total_value or 0.0) if "total_value" in product._fields else remaining_value
        qty_available = float(product.qty_available or 0.0)

        for number in (
            total_in_qty,
            total_in_value,
            total_out_qty,
            total_cogs_value,
            remaining_qty,
            remaining_value,
            standard_price,
            avg_cost,
            total_value,
            qty_available,
        ):
            if not isfinite(number):
                raise ValidationError(env._("Số liệu định giá không hợp lệ."))

        return make_envelope(
            "ok",
            data={
                "product_id": product.id,
                "code": product.default_code or "",
                "name": product.with_context(display_default_code=False).display_name,
                "category_id": product.categ_id.id,
                "category_name": product.categ_id.display_name,
                "cost_method": product.categ_id.property_cost_method or "standard",
                "valuation": product.categ_id.property_valuation or "periodic",
                "uom_id": product.uom_id.id,
                "uom_name": product.uom_id.name,
                "currency": env.company.currency_id.name,
                "qty_available": qty_available,
                "standard_price": standard_price,
                "avg_cost": avg_cost,
                "total_value": total_value,
                "total_in_qty": total_in_qty,
                "total_in_value": total_in_value,
                "total_out_qty": total_out_qty,
                "total_cogs_value": total_cogs_value,
                "remaining_qty": remaining_qty,
                "remaining_value": remaining_value,
                "inbound_layers": inbound_layers,
                "outbound_cogs_moves": outbound_cogs_moves,
                "observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            correlation_id=cid,
        )
    except AccessError:
        return make_envelope(
            "error",
            error_code="ACCESS_DENIED",
            message=env._("Bạn không có quyền xem dữ liệu định giá tồn kho."),
            correlation_id=cid,
        )
    except ValidationError:
        return make_envelope(
            "error",
            error_code="INVALID_INPUT",
            message=env._("Dữ liệu định giá không hợp lệ."),
            correlation_id=cid,
        )


def reconcile_valuation(env, product_id, *, correlation_id: str | None = None) -> dict:
    """Verify `total_in_value - total_cogs_value == remaining_value == product.total_value`."""
    res = get_product_valuation_summary(env, product_id, correlation_id=correlation_id)
    if res["status"] != "ok":
        return res
    data = res["data"]
    currency = env.company.currency_id
    expected_remaining = data["total_in_value"] - data["total_cogs_value"]
    diff_moves = expected_remaining - data["remaining_value"]
    diff_product = data["total_value"] - data["remaining_value"]
    balanced = currency.is_zero(diff_moves) and currency.is_zero(diff_product)
    data = dict(data, expected_remaining_value=expected_remaining, balanced=balanced)
    return make_envelope("ok", data=data, correlation_id=res["correlation_id"])


__all__ = ("VALID_COST_METHODS", "get_product_valuation_summary", "reconcile_valuation")
